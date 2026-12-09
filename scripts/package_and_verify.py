#!/usr/bin/env python3
"""Preflight verifier and EPS-ZIP packager for VectorCraft microstock exports.

Validates:
  - <slug>.eps : EPSF-3.0, PostScript LanguageLevel 2 (EPS 8/9/10 legacy safe),
                 no embedded preview bloat, no raster operators, BoundingBox MP,
                 and vectorcraft-cli info checks (no fonts, no raster images, RGB).
  - <slug>.jpg : Valid RGB JPEG, >= 1000px & >= 4 MP, <= 25 MB.
  - <slug>.ai  : Valid PDF-compatible .ai (%PDF-), <= 45 MB.
  - <slug>.zip : Created cleanly containing ONLY <slug>.eps at archive root.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from typing import Any

DEFAULT_CLI = r"C:\Program Files\ArtCraft\VectorCraft\vectorcraft-cli.exe"
RASTER_PS_RE = re.compile(r"(?<![/\w-])(colorimage|imagemask|image)(?![\w-])")
BBOX_RE = re.compile(
    rb"^%%BoundingBox:\s*(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$", re.MULTILINE
)


def parse_jpeg_info(path: pathlib.Path) -> dict[str, Any]:
    """Read JPEG dimensions and color component count directly from SOF marker."""
    data = path.read_bytes()
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("Not a valid JPEG (missing SOI 0xFFD8)")
    if data[-2:] != b"\xff\xd9":
        # Some encoders leave trailing padding; check near end
        if b"\xff\xd9" not in data[-16:]:
            raise ValueError("JPEG missing EOI (0xFFD9)")

    pos = 2
    n = len(data)
    while pos + 1 < n:
        if data[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1
        if marker == 0x00 or (0xD0 <= marker <= 0xD9) or marker == 0x01:
            if marker == 0xDA:  # SOS
                break
            continue
        if marker == 0xDA:  # Start of Scan
            break
        if pos + 2 > n:
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > n:
            raise ValueError(f"Malformed JPEG marker 0x{marker:02X} length {seg_len}")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB):
            if seg_len < 8:
                raise ValueError("Truncated JPEG SOF segment")
            precision, height, width, components = struct.unpack(
                ">BHHB", data[pos + 2 : pos + 8]
            )
            return {
                "width": width,
                "height": height,
                "megapixels": round((width * height) / 1_000_000, 3),
                "components": components,
                "precision": precision,
            }
        pos += seg_len
    raise ValueError("Could not locate JPEG SOF frame header")


def verify_eps(
    eps_path: pathlib.Path,
    cli_path: pathlib.Path | None,
    min_adobe_mp: float = 15.0,
    allow_any_size: bool = False,
) -> dict[str, Any]:
    """Validate EPS 9 / PostScript Level 2 microstock requirements."""
    errors: list[str] = []
    warnings: list[str] = []

    if not eps_path.exists():
        return {"ok": False, "errors": [f"Missing EPS file: {eps_path}"], "warnings": []}

    size_bytes = eps_path.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    if size_bytes == 0:
        errors.append("EPS file is empty (0 bytes).")
    if size_mb > 45.0:
        errors.append(f"EPS size {size_mb:.2f} MB exceeds Adobe Stock 45 MB limit.")

    raw = eps_path.read_bytes()
    header_slice = raw[:4096].decode("latin1", errors="replace")
    if not header_slice.startswith("%!PS-Adobe-3.0 EPSF-3.0"):
        errors.append("EPS header does not start with '%!PS-Adobe-3.0 EPSF-3.0'.")
    if "%%LanguageLevel: 2" not in header_slice:
        errors.append(
            "EPS is not PostScript LanguageLevel 2 (expected '%%LanguageLevel: 2' for EPS 9 compatibility)."
        )
    if b"%%BeginPreview:" in raw[:8192]:
        warnings.append(
            "EPS contains an embedded preview (%%BeginPreview); VectorStock recommends previewFormat='none'."
        )

    bbox_match = BBOX_RE.search(raw[:8192])
    bbox_info: dict[str, Any] = {}
    if not bbox_match:
        errors.append("Missing %%BoundingBox comment in EPS header.")
    else:
        llx, lly, urx, ury = (int(g) for g in bbox_match.groups())
        w_pt = urx - llx
        h_pt = ury - lly
        mp = (w_pt * h_pt) / 1_000_000.0
        bbox_info = {
            "llx": llx,
            "lly": lly,
            "urx": urx,
            "ury": ury,
            "width_pt": w_pt,
            "height_pt": h_pt,
            "aspect_ratio": round(w_pt / h_pt, 4) if h_pt > 0 else None,
            "megapixels": round(mp, 3),
        }
        if w_pt <= 0 or h_pt <= 0:
            errors.append(f"Invalid EPS BoundingBox dimensions: {w_pt}x{h_pt} pt.")
        elif mp < 4.0:
            msg = (
                f"EPS BoundingBox {w_pt}x{h_pt} pt ({mp:.2f} MP) is under Shutterstock/Vecteezy 4.0 MP minimum. "
                f"Run fit_canvas_to_design.py --target-mp 16 to scale proportionally without changing aspect ratio."
            )
            (warnings if allow_any_size else errors).append(msg)
        elif mp > 25.0:
            msg = (
                f"EPS BoundingBox {w_pt}x{h_pt} pt ({mp:.2f} MP) exceeds Shutterstock/Vecteezy 25.0 MP maximum. "
                f"Run fit_canvas_to_design.py --target-mp 16 to scale proportionally."
            )
            (warnings if allow_any_size else errors).append(msg)
        elif mp < min_adobe_mp:
            warnings.append(
                f"EPS BoundingBox is {mp:.2f} MP (< {min_adobe_mp:.1f} MP Adobe Stock artboard target)."
            )

    # Check PostScript rendering stream (before embedded VectorCraft native comments) for raster image operators
    ps_body = raw.split(b"%VectorCraft_BeginData", 1)[0].decode("latin1", errors="replace")
    ps_no_comments = "\n".join(
        ln for ln in ps_body.splitlines() if not ln.lstrip().startswith("%")
    )
    if RASTER_PS_RE.search(ps_no_comments):
        errors.append(
            "EPS PostScript stream appears to contain raster image operators (image/colorimage/imagemask). Remove transparency/raster effects."
        )

    cli_info: dict[str, Any] = {}
    if cli_path and cli_path.exists():
        proc = subprocess.run(
            [str(cli_path), "info", str(eps_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            errors.append(f"vectorcraft-cli info failed on EPS: {proc.stderr.strip()}")
        else:
            cli_info = json.loads(proc.stdout)
            fonts = cli_info.get("fonts", [])
            images = cli_info.get("images", {})
            info_meta = cli_info.get("info", {})
            color_mode = str(info_meta.get("colorMode", "")).lower()
            if fonts:
                errors.append(f"EPS contains un-outlined fonts: {fonts}")
            if images:
                errors.append(f"EPS contains embedded/linked raster images: {images}")
            if color_mode and color_mode != "rgb":
                errors.append(f"EPS colorMode is '{color_mode}', expected 'rgb'.")
            artboards = cli_info.get("artboards", [])
            if artboards:
                rect = artboards[0].get("rect", [0, 0, 0, 0])
                ab_w = rect[2] - rect[0]
                ab_h = rect[3] - rect[1]
                ab_mp = (ab_w * ab_h) / 1_000_000.0
                if ab_mp < min_adobe_mp:
                    warnings.append(
                        f"Artboard is {ab_w}x{ab_h} pt ({ab_mp:.2f} MP), below Adobe Stock 15 MP minimum."
                    )

    return {
        "ok": len(errors) == 0,
        "path": str(eps_path),
        "size_mb": round(size_mb, 3),
        "bbox": bbox_info,
        "cli_objects": cli_info.get("info", {}).get("objects"),
        "cli_kinds": cli_info.get("kinds"),
        "errors": errors,
        "warnings": warnings,
    }


def verify_jpg(jpg_path: pathlib.Path) -> dict[str, Any]:
    """Validate RGB JPEG preview requirements."""
    errors: list[str] = []
    warnings: list[str] = []
    if not jpg_path.exists():
        return {"ok": False, "errors": [f"Missing JPG file: {jpg_path}"], "warnings": []}

    size_mb = jpg_path.stat().st_size / (1024 * 1024)
    if size_mb > 25.0:
        errors.append(f"JPG size {size_mb:.2f} MB exceeds VectorStock 25 MB limit.")

    info: dict[str, Any] = {}
    try:
        info = parse_jpeg_info(jpg_path)
        if info["components"] != 3:
            errors.append(
                f"JPG color components={info['components']} (expected 3 for RGB)."
            )
        if min(info["width"], info["height"]) < 1000:
            errors.append(
                f"JPG dimensions {info['width']}x{info['height']} px are below 1000 px minimum."
            )
        if info["megapixels"] < 4.0:
            warnings.append(
                f"JPG is {info['megapixels']} MP (< 4.0 MP standalone microstock recommendation)."
            )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Invalid JPG: {exc}")

    return {
        "ok": len(errors) == 0,
        "path": str(jpg_path),
        "size_mb": round(size_mb, 3),
        **info,
        "errors": errors,
        "warnings": warnings,
    }


def verify_ai(ai_path: pathlib.Path) -> dict[str, Any]:
    """Validate PDF-compatible .ai file."""
    errors: list[str] = []
    warnings: list[str] = []
    if not ai_path.exists():
        return {"ok": False, "errors": [f"Missing AI file: {ai_path}"], "warnings": []}

    size_mb = ai_path.stat().st_size / (1024 * 1024)
    if size_mb == 0:
        errors.append("AI file is empty.")
    if size_mb > 45.0:
        errors.append(f"AI size {size_mb:.2f} MB exceeds Adobe Stock 45 MB limit.")

    head = ai_path.read_bytes()[:64]
    if not (head.startswith(b"%PDF-") or head.startswith(b"%!PS-Adobe")):
        errors.append("AI file does not start with %PDF- or %!PS-Adobe header.")
    elif head.startswith(b"%!PS-Adobe"):
        warnings.append("AI file appears to be legacy v7 PostScript rather than PDF-compatible .ai.")

    return {
        "ok": len(errors) == 0,
        "path": str(ai_path),
        "size_mb": round(size_mb, 3),
        "errors": errors,
        "warnings": warnings,
    }


def build_eps_zip(eps_path: pathlib.Path, zip_path: pathlib.Path) -> dict[str, Any]:
    """Create <slug>.zip containing ONLY <slug>.eps at archive root and verify CRC."""
    errors: list[str] = []
    if not eps_path.exists():
        return {"ok": False, "errors": [f"Cannot zip missing EPS: {eps_path}"], "warnings": []}

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(eps_path, arcname=eps_path.name)

    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        names = zf.namelist()
        if bad is not None:
            errors.append(f"ZIP CRC error on member: {bad}")
        if names != [eps_path.name]:
            errors.append(f"ZIP contents {names} != expected [{eps_path.name}]")

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    if size_mb > 150.0:
        errors.append(f"ZIP size {size_mb:.2f} MB exceeds VectorStock 150 MB limit.")

    return {
        "ok": len(errors) == 0,
        "path": str(zip_path),
        "size_mb": round(size_mb, 3),
        "members": [eps_path.name],
        "errors": errors,
        "warnings": [],
    }


def verify_single_asset(
    asset_dir: pathlib.Path,
    slug: str,
    cli_path: pathlib.Path | None,
    allow_any_size: bool,
    render_check: bool,
) -> dict[str, Any]:
    """Verify EPS, JPG, AI, build EPS ZIP, and optionally render roundtrip PNG."""
    eps_path = asset_dir / f"{slug}.eps"
    jpg_path = asset_dir / f"{slug}.jpg"
    ai_path = asset_dir / f"{slug}.ai"
    zip_path = asset_dir / f"{slug}.zip"

    slug_warnings: list[str] = []
    if len(slug) > 26:
        slug_warnings.append(
            f"Slug '{slug}' is {len(slug)} chars; Adobe Stock recommends filename <= 30 chars (slug <= 26)."
        )

    eps_res = verify_eps(eps_path, cli_path, allow_any_size=allow_any_size)
    jpg_res = verify_jpg(jpg_path)
    ai_res = verify_ai(ai_path)
    zip_res = build_eps_zip(eps_path, zip_path) if eps_path.exists() else {
        "ok": False,
        "errors": ["Skipped ZIP because EPS is missing."],
        "warnings": [],
    }

    eps_mp = eps_res.get("bbox", {}).get("megapixels", 0.0)
    jpg_min_side = min(jpg_res.get("width", 0), jpg_res.get("height", 0))
    platform_compat = {
        "adobe_stock": bool(eps_res["ok"] and 15.0 <= eps_mp <= 65.0),
        "shutterstock": bool(eps_res["ok"] and 4.0 <= eps_mp <= 25.0),
        "vecteezy": bool(eps_res["ok"] and 4.0 <= eps_mp <= 25.0),
        "vectorstock": bool(zip_res["ok"] and jpg_res["ok"] and jpg_min_side >= 1000),
    }

    roundtrip_path = None
    if render_check and cli_path and cli_path.exists() and eps_path.exists():
        qa_dir = asset_dir / "qa"
        qa_dir.mkdir(parents=True, exist_ok=True)
        rt = qa_dir / "eps_roundtrip.png"
        proc = subprocess.run(
            [str(cli_path), "convert", str(eps_path), str(rt), "--ppi", "18"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            roundtrip_path = str(rt)
        else:
            eps_res["warnings"].append(f"EPS roundtrip PNG render failed: {proc.stderr.strip()}")

    overall_ok = all(r["ok"] for r in (eps_res, jpg_res, ai_res, zip_res))
    return {
        "ok": overall_ok,
        "slug": slug,
        "slug_warnings": slug_warnings,
        "platform_compatibility": platform_compat,
        "eps": eps_res,
        "jpg": jpg_res,
        "ai": ai_res,
        "zip": zip_res,
        "roundtrip_png": roundtrip_path,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify microstock exports and package EPS ZIP.")
    parser.add_argument("--dir", help="Asset directory containing exported files (single-asset mode).")
    parser.add_argument("--slug", help="Base asset slug (single-asset mode).")
    parser.add_argument(
        "--batch-root",
        help="Collection folder containing <slug>/<slug>.eps subfolders (batch mode).",
    )
    parser.add_argument(
        "--cli-path",
        default=DEFAULT_CLI,
        help="Path to vectorcraft-cli.exe (optional; auto-skipped if absent).",
    )
    parser.add_argument(
        "--render-check",
        action="store_true",
        help="Also render <slug>.eps back to qa/eps_roundtrip.png via vectorcraft-cli convert.",
    )
    parser.add_argument(
        "--allow-any-size",
        action="store_true",
        help="Keep custom canvas megapixel dimensions as warnings instead of hard errors.",
    )
    args = parser.parse_args()

    cli_path = pathlib.Path(args.cli_path) if args.cli_path else None
    if cli_path and not cli_path.exists():
        found = shutil.which("vectorcraft-cli")
        cli_path = pathlib.Path(found) if found else None

    if args.batch_root:
        root = pathlib.Path(args.batch_root).resolve()
        results: list[dict[str, Any]] = []
        for sub in sorted(root.iterdir()):
            if not sub.is_dir() or sub.name in ("metadata", "qa"):
                continue
            if (sub / f"{sub.name}.eps").exists() or (sub / f"{sub.name}.vectorcraft").exists():
                results.append(
                    verify_single_asset(sub, sub.name, cli_path, args.allow_any_size, args.render_check)
                )
        all_ok = bool(results) and all(r["ok"] for r in results)
        print(json.dumps({
            "ok": all_ok,
            "count": len(results),
            "passed": sum(1 for r in results if r["ok"]),
            "failed": [r["slug"] for r in results if not r["ok"]],
            "assets": results,
        }, indent=2))
        return 0 if all_ok else 1

    if not (args.dir and args.slug):
        parser.error("Provide --dir and --slug for single-asset mode, or --batch-root for batch mode.")

    asset_dir = pathlib.Path(args.dir).resolve()
    report = verify_single_asset(
        asset_dir, args.slug, cli_path, args.allow_any_size, args.render_check
    )
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
