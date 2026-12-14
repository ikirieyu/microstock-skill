#!/usr/bin/env python3
"""Unlimited-SVG & VectorCraft Hybrid Bridge for Organic Microstock Vectors.

Converts clean raster reference art (from image-generator or user photos) into
clean, unpadded, EPS-9-safe SVG files ready for VectorCraft import, using:
  1. vllm         : Local or remote OpenAI-compatible Unlimited-SVG server
  2. hf-space     : Public Hugging Face Space (akhaliq/Unlimited-SVG-ZeroGPU)
  3. hf-local     : Local Hugging Face Transformers GPU inference (baidu/Unlimited-SVG)
  4. vectorcraft-trace : Built-in offline VectorCraft Image Trace color fallback
  5. sanitize-only: Clean/unpad an existing SVG for EPS Level 2 compliance

Usage:
  python unlimited_svg_bridge.py --input ref.png --output clean.svg --backend auto
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

VECTORCRAFT_CLI = r"C:\Program Files\ArtCraft\VectorCraft\vectorcraft-cli.exe"
DEFAULT_HF_SPACE = "https://akhaliq-unlimited-svg-zerogpu.hf.space"
PAD_RGB = (127, 127, 127)
PAD_HEXES = {"#7f7f7f", "rgb(127,127,127)", "rgb(127, 127, 127)", "#808080"}


def flatten_alpha(image: Image.Image) -> Image.Image:
    """Composite transparent pixels onto solid white so alpha never turns black."""
    if image.mode not in ("RGBA", "LA", "PA") and "transparency" not in image.info:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    white = Image.new("RGB", rgba.size, (255, 255, 255))
    white.paste(rgba, mask=rgba.getchannel("A"))
    return white


def prepare_padded_2048(image_path: Path) -> tuple[bytes, dict[str, float]]:
    """Pad image cleanly to 2048x2048 as expected by Unlimited-SVG and record crop box."""
    with Image.open(image_path) as raw:
        im = flatten_alpha(ImageOps.exif_transpose(raw))
        orig_w, orig_h = im.size
        scale = 2048.0 / max(orig_w, orig_h)
        new_w = orig_w * scale
        new_h = orig_h * scale
        pad_x = (2048.0 - new_w) / 2.0
        pad_y = (2048.0 - new_h) / 2.0
        padded = ImageOps.pad(
            im,
            (2048, 2048),
            method=Image.Resampling.BICUBIC,
            color=PAD_RGB,
        )
        buf = io.BytesIO()
        padded.save(buf, format="PNG")
    meta = {
        "orig_w": float(orig_w),
        "orig_h": float(orig_h),
        "pad_x": pad_x,
        "pad_y": pad_y,
        "inner_w": new_w,
        "inner_h": new_h,
    }
    return buf.getvalue(), meta


def _parse_num(val: str | None) -> float | None:
    if not val:
        return None
    m = re.match(r"^\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", str(val))
    return float(m.group(1)) if m else None


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def sanitize_and_unpad_svg(
    raw_svg: str,
    crop_meta: dict[str, float] | None = None,
) -> str:
    """Remove 2048x2048 gray letterbox padding and sanitize filters/opacity/rasters for EPS 9."""
    match = re.search(r"<svg\b.*?</svg>", raw_svg, re.DOTALL | re.IGNORECASE)
    if match is None:
        raise RuntimeError("No valid <svg>...</svg> block found in output.")
    svg_text = match.group()

    # Register standard SVG namespace so output stays clean without ns0 prefixes
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg_text)

    # Determine source viewBox coordinates
    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        parts = [float(x) for x in re.split(r"[\s,]+", vb_raw.strip()) if x]
        vb_x, vb_y, vb_w, vb_h = parts if len(parts) == 4 else (0.0, 0.0, 2048.0, 2048.0)
    else:
        vb_x = 0.0
        vb_y = 0.0
        vb_w = _parse_num(root.attrib.get("width")) or 2048.0
        vb_h = _parse_num(root.attrib.get("height")) or 2048.0

    # Strip unsafe EPS-9 elements & attributes recursively
    def clean_elem(parent: ET.Element, is_root: bool = False) -> None:
        to_remove: list[ET.Element] = []
        for child in list(parent):
            local = _strip_ns(child.tag).lower()
            if local in ("filter", "image", "foreignobject", "script", "animate", "animatetransform", "mask"):
                to_remove.append(child)
                continue

            # Remove explicit opacity="0" invisible shapes
            op_val = child.attrib.get("opacity")
            if op_val is not None:
                num_op = _parse_num(op_val)
                if num_op is not None and num_op <= 0.02:
                    to_remove.append(child)
                    continue
                child.attrib["opacity"] = "1"

            for op_attr in ("fill-opacity", "stroke-opacity"):
                if op_attr in child.attrib:
                    num = _parse_num(child.attrib[op_attr])
                    if num is not None and num <= 0.02 and op_attr == "fill-opacity":
                        child.attrib["fill"] = "none"
                    child.attrib.pop(op_attr, None)

            child.attrib.pop("filter", None)
            child.attrib.pop("mix-blend-mode", None)

            # Strip inline CSS filter/opacity/blend props if style attr exists
            if "style" in child.attrib:
                decls = [d.strip() for d in child.attrib["style"].split(";") if d.strip()]
                kept = []
                for d in decls:
                    k = d.split(":", 1)[0].strip().lower()
                    if k in ("filter", "mix-blend-mode"):
                        continue
                    if k in ("opacity", "fill-opacity", "stroke-opacity"):
                        continue
                    kept.append(d)
                if kept:
                    child.attrib["style"] = "; ".join(kept)
                else:
                    child.attrib.pop("style", None)

            # Remove full-canvas gray padding rect from 2048x2048 letterbox
            if local == "rect" and is_root:
                fill_s = (child.attrib.get("fill") or "").strip().lower().replace(" ", "")
                rw = _parse_num(child.attrib.get("width")) or 0.0
                rh = _parse_num(child.attrib.get("height")) or 0.0
                if fill_s in PAD_HEXES and rw >= vb_w * 0.90 and rh >= vb_h * 0.90:
                    to_remove.append(child)
                    continue

            clean_elem(child, is_root=False)
            # Prune empty <g> containers
            if local == "g" and len(child) == 0:
                to_remove.append(child)

        for child in to_remove:
            parent.remove(child)

    clean_elem(root, is_root=True)

    # Restore original aspect ratio viewBox if image was padded into 2048x2048
    if crop_meta and vb_w > 0 and vb_h > 0:
        sx = vb_w / 2048.0
        sy = vb_h / 2048.0
        cx = vb_x + crop_meta["pad_x"] * sx
        cy = vb_y + crop_meta["pad_y"] * sy
        cw = crop_meta["inner_w"] * sx
        ch = crop_meta["inner_h"] * sy
        root.attrib["viewBox"] = f"{cx:.2f} {cy:.2f} {cw:.2f} {ch:.2f}"
        root.attrib["width"] = f"{int(round(crop_meta['orig_w']))}"
        root.attrib["height"] = f"{int(round(crop_meta['orig_h']))}"

    return ET.tostring(root, encoding="unicode")


def run_vllm(image_path: Path, temperature: float, max_tokens: int, base_url: str) -> tuple[str, dict[str, float]]:
    from openai import OpenAI

    png_bytes, crop_meta = prepare_padded_2048(image_path)
    url = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
    client = OpenAI(base_url=base_url, api_key=os.environ.get("UNLIMITED_SVG_API_KEY", "EMPTY"), timeout=600)
    chunks: list[str] = []
    stream = client.chat.completions.create(
        model="Unlimited-SVG",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": url}},
                    {"type": "text", "text": "<image> SVG:"},
                ],
            }
        ],
        temperature=temperature,
        top_p=1,
        max_tokens=max_tokens,
        stream=True,
        extra_body={"top_k": 0, "repetition_penalty": 1},
    )
    for chunk in stream:
        if chunk.choices:
            chunks.append(chunk.choices[0].delta.content or "")
    return "".join(chunks), crop_meta


def _auth_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {"User-Agent": "Mozilla/5.0"}
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token.strip()}"
    if extra:
        headers.update(extra)
    return headers


def _multipart_upload(upload_url: str, filename: str, png_bytes: bytes) -> str:
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + png_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        upload_url,
        data=body,
        headers=_auth_headers({"Content-Type": f"multipart/form-data; boundary={boundary}"}),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        uploaded = json.loads(resp.read().decode("utf-8"))
    if isinstance(uploaded, list) and uploaded:
        return uploaded[0]
    raise RuntimeError(f"Unexpected Gradio upload response: {uploaded}")


def run_hf_space(image_path: Path, temperature: float, max_tokens: int, space_url: str) -> tuple[str, dict[str, float]]:
    png_bytes, crop_meta = prepare_padded_2048(image_path)
    remote_path = _multipart_upload(f"{space_url}/gradio_api/upload", "input.png", png_bytes)

    payload = json.dumps({
        "data": [remote_path, float(temperature), int(max_tokens), "", None]
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{space_url}/gradio_api/call/generate",
        data=payload,
        headers=_auth_headers({"Content-Type": "application/json"}),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        event_info = json.loads(resp.read().decode("utf-8"))
    event_id = event_info["event_id"]

    sse_req = urllib.request.Request(
        f"{space_url}/gradio_api/call/generate/{event_id}",
        headers=_auth_headers(),
    )
    svg_chunks: list[str] = []
    with urllib.request.urlopen(sse_req, timeout=300) as sse:
        event_name = ""
        for raw_line in sse:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data_str = line[5:].strip()
                try:
                    parsed = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                item = parsed[0] if isinstance(parsed, list) and parsed else parsed
                if isinstance(item, str) and item.lstrip().startswith("{"):
                    try:
                        item = json.loads(item)
                    except json.JSONDecodeError:
                        pass
                if isinstance(item, dict):
                    if item.get("error"):
                        raise RuntimeError(f"Unlimited-SVG Space error: {item['error']}")
                    if "add" in item:
                        svg_chunks.append(str(item["add"]))
                    if item.get("done"):
                        break
                elif isinstance(item, str) and "<svg" in item:
                    svg_chunks.append(item)
                if event_name == "error":
                    raise RuntimeError(f"Unlimited-SVG Space SSE error: {parsed}")
    return "".join(svg_chunks), crop_meta


def run_hf_local(image_path: Path, temperature: float, max_tokens: int) -> tuple[str, dict[str, float]]:
    import torch
    from huggingface_hub import snapshot_download
    from safetensors import safe_open
    from safetensors.torch import load_file
    from transformers import AutoModel, AutoTokenizer

    png_bytes, crop_meta = prepare_padded_2048(image_path)
    model_path = snapshot_download("baidu/Unlimited-SVG")
    tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    options: dict[str, Any] = {"low_cpu_mem_usage": True}
    weights = list(Path(model_path).glob("model*.safetensors"))
    if len(weights) == 1:
        with safe_open(weights[0], framework="pt", device="cpu") as shard:
            metadata = shard.metadata()
        if metadata is None:
            options = {"low_cpu_mem_usage": False, "state_dict": load_file(weights[0])}

    model = AutoModel.from_pretrained(
        model_path,
        trust_remote_code=True,
        use_safetensors=True,
        torch_dtype=torch.bfloat16,
        attn_implementation="eager",
        **options,
    ).eval().cuda()
    orig_gen = model.generate

    def gen_override(*args: Any, **kwargs: Any) -> Any:
        if temperature <= 0.0:
            kwargs.pop("temperature", None)
            kwargs.update(max_new_tokens=max_tokens, no_repeat_ngram_size=0, do_sample=False, repetition_penalty=1)
        else:
            kwargs.update(max_new_tokens=max_tokens, no_repeat_ngram_size=0, do_sample=True, temperature=temperature, repetition_penalty=1)
        return orig_gen(*args, **kwargs)

    model.generate = gen_override
    with tempfile.TemporaryDirectory() as tmpdir:
        prepared = Path(tmpdir) / "input.png"
        prepared.write_bytes(png_bytes)
        with torch.inference_mode():
            raw = model.infer(
                tokenizer,
                prompt="<image> SVG:",
                image_file=str(prepared),
                output_path=tmpdir,
                base_size=2048,
                image_size=2048,
                crop_mode=False,
                eval_mode=True,
            )
    return str(raw), crop_meta


def run_vectorcraft_trace(
    image_path: Path,
    output_svg: Path,
    colors: int = 24,
    ignore_white: bool = False,
    target_mp: float = 16.0,
) -> None:
    """Offline fallback using VectorCraft's built-in color Image Trace engine."""
    with Image.open(image_path) as im:
        w, h = im.size
    proc = subprocess.Popen(
        [VECTORCRAFT_CLI, "mcp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )
    req_id = 0

    def rpc(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        nonlocal req_id
        req_id += 1
        req = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            req["params"] = params
        assert proc.stdin and proc.stdout
        proc.stdin.write(json.dumps(req) + "\n")
        proc.stdin.flush()
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("VectorCraft MCP EOF during trace")
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"MCP error: {msg['error']}")
                return msg.get("result", {})

    def tool(name: str, args: dict[str, Any]) -> Any:
        res = rpc("tools/call", {"name": name, "arguments": args})
        if res.get("isError"):
            raise RuntimeError(f"Tool {name} failed: {res.get('content')}")
        if "structuredContent" in res and isinstance(res["structuredContent"], dict):
            return res["structuredContent"]
        content = res.get("content", [])
        if content and isinstance(content[0], dict) and isinstance(content[0].get("text"), str):
            text = content[0]["text"].strip()
            if text.startswith("{") or text.startswith("["):
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    pass
        return res

    try:
        rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "svg-bridge", "version": "1.0"}})
        assert proc.stdin
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        proc.stdin.flush()

        tool("command_run", {"id": "file.new", "params": {"width": w, "height": h, "units": "Points", "colorMode": "rgb", "backgroundContents": "transparent", "title": image_path.stem}})
        tool("command_run", {"id": "file.place", "params": {"path": str(image_path.resolve()), "x": 0, "y": 0}})
        tool("command_run", {"id": "select.all", "params": {}})
        tool("command_run", {
            "id": "imageTrace.makeAndExpand",
            "params": {
                "params": {
                    "mode": "color",
                    "palette": "limited",
                    "colors": colors,
                    "paths": 85,
                    "corners": 75,
                    "noise": 4,
                    "method": "overlapping",
                    "gradients": False,
                    "shapes": False,
                    "autoGrouping": False,
                    "ignoreWhite": ignore_white,
                    "fills": True,
                    "strokes": False,
                },
                "byColor": True,
            },
        })
        tool("command_run", {"id": "artboard.fitToArt", "params": {"index": 0}})
        if target_mp and target_mp > 0:
            info = tool("command_run", {"id": "document.info", "params": {}})
            ab = info["document"]["artboards"][0]
            w0, h0 = float(ab["width"]), float(ab["height"])
            if w0 > 0 and h0 > 0:
                s = math.sqrt((target_mp * 1_000_000.0) / (w0 * h0))
                nw, nh = round(w0 * s), round(h0 * s)
                tool("command_run", {
                    "id": "artboard.setProps",
                    "params": {"index": 0, "width": nw, "height": nh, "x": 0, "y": 0, "scaleArt": True, "strokes": True, "corners": True, "patterns": True},
                })
        tool("command_run", {"id": "select.all", "params": {}})
        tool("command_run", {"id": "object.path.cleanUp", "params": {"strayPoints": True, "unpaintedObjects": True, "emptyTextPaths": True, "hairlineSlivers": True}})
        tool("export", {"path": str(output_svg.resolve()), "format": "svg"})
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
        except Exception:
            pass
        proc.wait(timeout=15)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert reference image to clean EPS-9-ready SVG via Unlimited-SVG or VectorCraft Trace.")
    parser.add_argument("--input", required=True, help="Path to source image (.png/.jpg) or .svg (with --backend sanitize-only).")
    parser.add_argument("--output", required=True, help="Destination .svg path.")
    parser.add_argument(
        "--backend",
        default="auto",
        choices=["auto", "vllm", "hf-space", "hf-local", "vectorcraft-trace", "sanitize-only"],
        help="Conversion engine to use.",
    )
    parser.add_argument("--temperature", type=float, default=0.5, help="Unlimited-SVG temperature (0.0-0.3 diagrams, 0.5-0.8 organic illustrations).")
    parser.add_argument("--max-tokens", type=int, default=24000, help="Max SVG tokens.")
    parser.add_argument("--vllm-url", default=os.environ.get("UNLIMITED_SVG_URL", "http://127.0.0.1:10000/v1"))
    parser.add_argument("--hf-space", default=os.environ.get("UNLIMITED_SVG_SPACE", DEFAULT_HF_SPACE))
    parser.add_argument("--trace-colors", type=int, default=24, help="Color count for offline vectorcraft-trace fallback.")
    parser.add_argument("--ignore-white", action="store_true", help="Drop white background in vectorcraft-trace fallback.")
    parser.add_argument("--target-mp", type=float, default=16.0, help="Target artboard megapixels when running vectorcraft-trace (0 disables scaling).")
    args = parser.parse_args()

    in_path = Path(args.input).resolve()
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not in_path.exists():
        print(json.dumps({"ok": False, "error": f"Input not found: {in_path}"}))
        return 1

    backend_used = args.backend
    if args.backend == "sanitize-only":
        clean = sanitize_and_unpad_svg(in_path.read_text(encoding="utf-8"))
        out_path.write_text(clean, encoding="utf-8")
        print(json.dumps({"ok": True, "backend": "sanitize-only", "output": str(out_path)}))
        return 0

    if args.backend == "vectorcraft-trace":
        run_vectorcraft_trace(in_path, out_path, colors=args.trace_colors, ignore_white=args.ignore_white, target_mp=args.target_mp)
        clean = sanitize_and_unpad_svg(out_path.read_text(encoding="utf-8"))
        out_path.write_text(clean, encoding="utf-8")
        print(json.dumps({"ok": True, "backend": "vectorcraft-trace", "output": str(out_path)}))
        return 0

    attempts: list[str] = []
    order = [args.backend] if args.backend != "auto" else []
    if args.backend == "auto":
        if os.environ.get("UNLIMITED_SVG_URL"):
            order.append("vllm")
        order.append("hf-space")
        order.append("hf-local")
        order.append("vectorcraft-trace")

    for eng in order:
        try:
            if eng == "vllm":
                raw_svg, crop_meta = run_vllm(in_path, args.temperature, args.max_tokens, args.vllm_url)
                clean = sanitize_and_unpad_svg(raw_svg, crop_meta)
                out_path.write_text(clean, encoding="utf-8")
                print(json.dumps({"ok": True, "backend": "vllm", "output": str(out_path), "attempts": attempts}))
                return 0
            if eng == "hf-space":
                raw_svg, crop_meta = run_hf_space(in_path, args.temperature, args.max_tokens, args.hf_space)
                clean = sanitize_and_unpad_svg(raw_svg, crop_meta)
                out_path.write_text(clean, encoding="utf-8")
                print(json.dumps({"ok": True, "backend": "hf-space", "output": str(out_path), "attempts": attempts}))
                return 0
            if eng == "hf-local":
                raw_svg, crop_meta = run_hf_local(in_path, args.temperature, args.max_tokens)
                clean = sanitize_and_unpad_svg(raw_svg, crop_meta)
                out_path.write_text(clean, encoding="utf-8")
                print(json.dumps({"ok": True, "backend": "hf-local", "output": str(out_path), "attempts": attempts}))
                return 0
            if eng == "vectorcraft-trace":
                run_vectorcraft_trace(in_path, out_path, colors=args.trace_colors, ignore_white=args.ignore_white, target_mp=args.target_mp)
                clean = sanitize_and_unpad_svg(out_path.read_text(encoding="utf-8"))
                out_path.write_text(clean, encoding="utf-8")
                print(json.dumps({"ok": True, "backend": "vectorcraft-trace", "output": str(out_path), "attempts": attempts}))
                return 0
        except Exception as exc:
            attempts.append(f"{eng}: {exc}")

    print(json.dumps({"ok": False, "error": "All backends failed", "attempts": attempts}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
