#!/usr/bin/env python3
"""Generate and validate microstock metadata CSVs (Adobe Stock, Shutterstock,
Vecteezy, VectorStock) plus one unified metadata.txt and optional JPEG XMP/IPTC.

Usage:
  python generate_metadata.py --input meta_input.json --out-dir ./metadata --jpg ../asset.jpg
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import struct
import sys
import xml.sax.saxutils as xml_escape
from typing import Any

ADOBE_CATEGORIES: dict[int, str] = {
    1: "Animals",
    2: "Buildings and Architecture",
    3: "Business",
    4: "Drinks",
    5: "The Environment",
    6: "States of Mind",
    7: "Food",
    8: "Graphic Resources",
    9: "Hobbies and Leisure",
    10: "Industry",
    11: "Landscapes",
    12: "Lifestyle",
    13: "People",
    14: "Plants and Flowers",
    15: "Culture and Religion",
    16: "Science",
    17: "Social Issues",
    18: "Sports",
    19: "Technology",
    20: "Transport",
    21: "Travel",
}

SHUTTERSTOCK_CATEGORIES: set[str] = {
    "Abstract",
    "Animals/Wildlife",
    "Backgrounds/Textures",
    "Beauty/Fashion",
    "Buildings/Landmarks",
    "Business/Finance",
    "Celebrities",
    "Education",
    "Food and Drink",
    "Healthcare/Medical",
    "Holidays",
    "Industrial",
    "Interiors",
    "Miscellaneous",
    "Nature",
    "Objects",
    "Parks/Outdoor",
    "People",
    "Religion",
    "Science",
    "Signs/Symbols",
    "Sports/Recreation",
    "Technology",
    "The Arts",
    "Transportation",
    "Vintage",
}

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")

TRADEMARK_TERMS: tuple[str, ...] = (
    "ios", "android", "iphone", "ipad", "macos", "apple watch", "apple pay", "airpods",
    "windows os", "windows 10", "windows 11", "ms windows", "microsoft",
    "google", "chrome", "safari", "youtube", "instagram", "facebook", "meta",
    "whatsapp", "tiktok", "twitter", "linkedin", "snapchat", "pinterest", "reddit",
    "discord", "telegram", "spotify", "netflix", "amazon", "aws", "azure",
    "shopify", "stripe", "paypal", "visa", "mastercard", "amex", "bitcoin",
    "ethereum", "docker", "kubernetes", "notion", "figma", "sketch", "photoshop",
    "illustrator", "adobe", "canva", "slack", "zoom", "openai", "chatgpt",
    "gemini", "claude", "copilot", "xbox", "playstation", "nintendo", "nike",
    "adidas", "tesla", "uber", "airbnb",
)
TRADEMARK_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in TRADEMARK_TERMS) + r")\b", re.IGNORECASE)
SPECIAL_TEXT_RE = re.compile(r"[^A-Za-z0-9 ,.\-']")
SPECIAL_KW_RE = re.compile(r"[^A-Za-z0-9 \-]")
STOP_STEMS: set[str] = {"and", "for", "the", "with", "set", "pack", "art", "design", "style"}


def _check_trademarks_and_chars(
    slug: str, title: str, description: str, keywords: list[str], allow_trademarks: bool = False
) -> tuple[list[str], list[str]]:
    """Detect commercial trademark risks, special chars, and repetitive keyword stems."""
    errs: list[str] = []
    warns: list[str] = []

    if not allow_trademarks:
        for field_name, text in [
            ("slug", slug.replace("_", " ").replace("-", " ")),
            ("title", title),
            ("description", description),
            ("keywords", ", ".join(keywords)),
        ]:
            hits = sorted({m.group(1).lower() for m in TRADEMARK_RE.finditer(text)})
            if hits:
                errs.append(
                    f"Potential trademark term(s) {hits} in {field_name}; replace with generic terms to avoid Shutterstock/Adobe rejection."
                )

    for field_name, text in [("title", title), ("description", description)]:
        bad = sorted(set(SPECIAL_TEXT_RE.findall(text)))
        if bad:
            errs.append(
                f"Disallowed special character(s) {bad} in {field_name}; Shutterstock requires clean English prose without (), /, &, :, bullets, or symbols."
            )

    bad_kws = [(kw, sorted(set(SPECIAL_KW_RE.findall(kw)))) for kw in keywords if SPECIAL_KW_RE.search(kw)]
    if bad_kws:
        errs.append(
            f"Disallowed special character(s) in keywords {bad_kws[:5]}; keep keywords alphanumeric ASCII + space/hyphen only."
        )

    # Check stem repetition across keywords (Shutterstock rejects repetitive words/phrases)
    stem_counts: dict[str, int] = {}
    for kw in keywords:
        tokens = {tok.lower().rstrip("s") for tok in re.findall(r"[A-Za-z0-9]+", kw) if len(tok) >= 3}
        for st in tokens:
            if st in STOP_STEMS:
                continue
            stem_counts[st] = stem_counts.get(st, 0) + 1
    repeated_err = {k: v for k, v in stem_counts.items() if v > 5}
    repeated_warn = {k: v for k, v in stem_counts.items() if 4 <= v <= 5}
    if repeated_err:
        errs.append(
            f"Repetitive keyword stem(s) {repeated_err} (>5 occurrences); diversify synonyms to prevent Shutterstock spam rejection."
        )
    if repeated_warn:
        warns.append(
            f"Keyword stem(s) {repeated_warn} appear 4-5 times; consider varying synonyms."
        )
    return errs, warns


def normalize_keywords(raw: str | list[str]) -> list[str]:
    """Clean and deduplicate keywords while preserving original priority order."""
    if isinstance(raw, str):
        items = [part.strip() for part in raw.split(",")]
    else:
        items = [str(part).strip() for part in raw]
    seen: set[str] = set()
    cleaned: list[str] = []
    for kw in items:
        if not kw:
            continue
        norm = kw.lower()
        if norm not in seen:
            seen.add(norm)
            cleaned.append(kw)
    return cleaned


def validate_item(item: dict[str, Any], allow_trademarks: bool = False) -> tuple[dict[str, Any], list[str], list[str]]:
    """Validate metadata item against Adobe Stock, Shutterstock, Vecteezy, VectorStock rules."""
    errors: list[str] = []
    warnings: list[str] = []

    slug = str(item.get("slug", "")).strip()
    if not slug or not SLUG_RE.match(slug):
        errors.append(
            f"Invalid slug '{slug}'. Use lowercase letters, digits, '-' or '_', no spaces."
        )
    elif len(slug) > 26:
        warnings.append(
            f"Slug '{slug}' is {len(slug)} chars; Adobe Stock recommends filename <= 30 chars."
        )

    title = re.sub(r"\s+", " ", str(item.get("title", "")).strip())
    if not title:
        errors.append("Title is required.")
    elif len(title) > 70:
        errors.append(
            f"Title length {len(title)} exceeds Adobe Stock 70-character limit: '{title}'"
        )

    description = re.sub(r"\s+", " ", str(item.get("description", "")).strip())
    if not description:
        description = title
    if len(description) < 5 or len(description) > 200:
        errors.append(
            f"Description length {len(description)} must be 5..200 chars for Shutterstock."
        )
    elif len(description.split()) < 5:
        warnings.append(
            "Shutterstock recommends descriptions with at least 5 descriptive words."
        )

    keywords = normalize_keywords(item.get("keywords", []))
    if len(keywords) < 7:
        errors.append(f"Only {len(keywords)} keywords provided; Shutterstock requires 7..50.")
    elif len(keywords) > 50:
        errors.append(f"{len(keywords)} keywords provided; maximum allowed is 50.")
    elif len(keywords) < 20:
        warnings.append(
            f"Only {len(keywords)} keywords provided; 25..45 strong keywords improves discoverability."
        )

    try:
        adobe_cat = int(item["adobe_category"])
    except (KeyError, TypeError, ValueError):
        adobe_cat = -1
    if adobe_cat not in ADOBE_CATEGORIES:
        errors.append(
            f"adobe_category '{item.get('adobe_category')}' must be an integer 1..21."
        )

    ss_cats_raw = item.get("shutterstock_categories", [])
    if isinstance(ss_cats_raw, str):
        ss_cats = [c.strip() for c in ss_cats_raw.split(",") if c.strip()]
    else:
        ss_cats = [str(c).strip() for c in ss_cats_raw if str(c).strip()]
    if not (1 <= len(ss_cats) <= 2):
        errors.append(
            f"shutterstock_categories must have 1 or 2 items (got {len(ss_cats)})."
        )
    for cat in ss_cats:
        if cat not in SHUTTERSTOCK_CATEGORIES:
            errors.append(
                f"Invalid Shutterstock category '{cat}'. Must match official 26 categories."
            )

    vz_license = str(item.get("vecteezy_license", "pro")).strip().lower()
    if vz_license not in ("pro", "free", "editorial"):
        errors.append("vecteezy_license must be 'pro', 'free', or 'editorial'.")

    c_errs, c_warns = _check_trademarks_and_chars(slug, title, description, keywords, allow_trademarks=allow_trademarks)
    errors.extend(c_errs)
    warnings.extend(c_warns)

    def _yes_no(val: Any, default: bool) -> str:
        if isinstance(val, bool):
            return "yes" if val else "no"
        if isinstance(val, str):
            s = val.strip().lower()
            if s in ("no", "false", "0", ""):
                return "no"
            if s in ("yes", "true", "1"):
                return "yes"
        return "yes" if default else "no"

    releases = str(item.get("releases", "")).strip()
    illustration = _yes_no(item.get("illustration"), True)
    mature = _yes_no(item.get("mature_content"), False)
    editorial = _yes_no(item.get("editorial"), False)

    normalized = {
        "slug": slug,
        "title": title,
        "description": description,
        "keywords": keywords,
        "adobe_category": adobe_cat,
        "shutterstock_categories": ss_cats,
        "vecteezy_license": vz_license,
        "releases": releases,
        "illustration": illustration,
        "mature_content": mature,
        "editorial": editorial,
        "jpg": item.get("jpg"),
    }
    return normalized, errors, warnings


def _truncate_utf8(text: str, max_bytes: int) -> bytes:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return raw
    return raw[:max_bytes].decode("utf-8", errors="ignore").encode("utf-8")


def _iptc_tag(record: int, dataset: int, payload: bytes) -> bytes:
    if len(payload) > 32767:
        raise ValueError("IPTC tag exceeds 32767 bytes")
    return b"\x1c" + struct.pack(">BBH", record, dataset, len(payload)) + payload


def build_xmp_segment(title: str, description: str, keywords: list[str]) -> bytes:
    """Build JPEG APP1 XMP segment carrying dc:title, dc:description, dc:subject."""
    esc_title = xml_escape.escape(title)
    esc_desc = xml_escape.escape(description)
    kw_items = "".join(f"<rdf:li>{xml_escape.escape(k)}</rdf:li>" for k in keywords)
    xmp = (
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<dc:title><rdf:Alt>"
        f'<rdf:li xml:lang="x-default">{esc_title}</rdf:li>'
        "</rdf:Alt></dc:title>"
        "<dc:description><rdf:Alt>"
        f'<rdf:li xml:lang="x-default">{esc_desc}</rdf:li>'
        "</rdf:Alt></dc:description>"
        f"<dc:subject><rdf:Bag>{kw_items}</rdf:Bag></dc:subject>"
        "</rdf:Description>"
        "</rdf:RDF>"
        "</x:xmpmeta>"
        '<?xpacket end="w"?>'
    )
    payload = b"http://ns.adobe.com/xap/1.0/\x00" + xmp.encode("utf-8")
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def build_iptc_app13_segment(title: str, description: str, keywords: list[str]) -> bytes:
    """Build JPEG APP13 Photoshop 3.0 / 8BIM 0x0404 IPTC-IIM metadata segment."""
    iptc_parts = [
        _iptc_tag(1, 90, b"\x1b%G"),  # UTF-8 character set
        _iptc_tag(2, 0, struct.pack(">H", 4)),  # IPTC record version 4
        _iptc_tag(2, 5, _truncate_utf8(title, 64)),  # Object Name / Title
        _iptc_tag(2, 120, _truncate_utf8(description, 2000)),  # Caption-Abstract
    ]
    for kw in keywords:
        iptc_parts.append(_iptc_tag(2, 25, _truncate_utf8(kw, 64)))
    iptc_bytes = b"".join(iptc_parts)

    # 8BIM resource block: signature + ID(0x0404) + empty pascal name(2 bytes) + size + data + even pad
    pad = b"\x00" if len(iptc_bytes) % 2 == 1 else b""
    bim = b"8BIM" + struct.pack(">HH", 0x0404, 0) + struct.pack(">I", len(iptc_bytes)) + iptc_bytes + pad
    payload = b"Photoshop 3.0\x00" + bim
    return b"\xff\xed" + struct.pack(">H", len(payload) + 2) + payload


def embed_jpeg_metadata(
    jpg_path: pathlib.Path, title: str, description: str, keywords: list[str]
) -> None:
    """Idempotently embed XMP (APP1) and IPTC-IIM (APP13) metadata into a JPEG file."""
    data = jpg_path.read_bytes()
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError(f"{jpg_path} is not a valid JPEG file")

    pos = 2
    n = len(data)
    head_segments: list[bytes] = []
    tail_offset = 2

    while pos + 1 < n:
        if data[pos] != 0xFF:
            tail_offset = pos
            break
        marker_start = pos
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            tail_offset = marker_start
            break
        marker = data[pos]
        pos += 1
        if marker == 0xDA:  # Start of Scan — keep everything from here to EOF verbatim
            tail_offset = marker_start
            break
        if marker == 0x00 or (0xD0 <= marker <= 0xD9) or marker == 0x01:
            head_segments.append(data[marker_start:pos])
            continue
        if pos + 2 > n:
            tail_offset = marker_start
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        seg_end = pos + seg_len
        seg_bytes = data[marker_start:seg_end]
        payload = data[pos + 2 : seg_end]

        is_old_xmp = marker == 0xE1 and payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00")
        is_old_iptc = marker == 0xED and payload.startswith(b"Photoshop 3.0\x00")
        if not (is_old_xmp or is_old_iptc):
            head_segments.append(seg_bytes)
        pos = seg_end
        tail_offset = pos

    xmp_seg = build_xmp_segment(title, description, keywords)
    iptc_seg = build_iptc_app13_segment(title, description, keywords)

    # Keep APP0 (JFIF) first if present, then insert XMP + IPTC
    out_chunks = [b"\xff\xd8"]
    inserted = False
    for seg in head_segments:
        out_chunks.append(seg)
        if not inserted and len(seg) >= 2 and seg[1] == 0xE0:
            out_chunks.extend([xmp_seg, iptc_seg])
            inserted = True
    if not inserted:
        out_chunks = [b"\xff\xd8", xmp_seg, iptc_seg, *head_segments]
    out_chunks.append(data[tail_offset:])
    jpg_path.write_bytes(b"".join(out_chunks))


def write_outputs(
    items: list[dict[str, Any]],
    out_dir: pathlib.Path,
    adobe_ext: str = ".eps",
    vecteezy_ftp: bool = False,
) -> list[str]:
    """Write adobestock.csv, shutterstock.csv, vecteezy.csv, vectorstock.csv, and metadata.txt."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    # 1. Adobe Stock CSV
    adobe_path = out_dir / "adobestock.csv"
    with adobe_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"])
        for it in items:
            w.writerow([
                f"{it['slug']}{adobe_ext}",
                it["title"],
                ", ".join(it["keywords"]),
                it["adobe_category"],
                it["releases"],
            ])
    written.append(str(adobe_path))

    # 2. Shutterstock CSV
    ss_path = out_dir / "shutterstock.csv"
    with ss_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "Filename",
            "Description",
            "Keywords",
            "Categories",
            "Illustration",
            "Mature Content",
            "Editorial",
        ])
        for it in items:
            w.writerow([
                f"{it['slug']}.eps",
                it["description"],
                ",".join(it["keywords"]),
                ",".join(it["shutterstock_categories"]),
                it["illustration"],
                it["mature_content"],
                it["editorial"],
            ])
    written.append(str(ss_path))

    # 3. Vecteezy CSV (verified 4-column schema: unquoted header, QUOTE_ALL data rows, lowercase license)
    vz_path = out_dir / "vecteezy.csv"
    with vz_path.open("w", encoding="utf-8", newline="") as f:
        w_hdr = csv.writer(f, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
        w_hdr.writerow(["Filename", "Title", "Keywords", "License"])
        w_row = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        for it in items:
            fname = it["slug"] if vecteezy_ftp else f"{it['slug']}.eps"
            w_row.writerow([
                fname,
                it["title"],
                ", ".join(it["keywords"]),
                it["vecteezy_license"],
            ])
    written.append(str(vz_path))

    # 4. VectorStock CSV (for multi-agency uploaders / Xpiks / Microstock+)
    vs_path = out_dir / "vectorstock.csv"
    with vs_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Filename", "Title", "Description", "Keywords", "Categories"])
        for it in items:
            w.writerow([
                f"{it['slug']}.zip",
                it["title"],
                it["description"],
                ", ".join(it["keywords"]),
                ", ".join(it["shutterstock_categories"]),
            ])
    written.append(str(vs_path))

    # 5. Unified metadata.txt (1 file)
    txt_path = out_dir / "metadata.txt"
    blocks: list[str] = []
    for idx, it in enumerate(items, start=1):
        kw_str = ", ".join(it["keywords"])
        top10 = ", ".join(it["keywords"][:10])
        adobe_name = ADOBE_CATEGORIES[it["adobe_category"]]
        ss_cats = ", ".join(it["shutterstock_categories"])
        header = (
            f"=== ASSET {idx}: {it['slug']} ==="
            if len(items) > 1
            else f"=== MICROSTOCK METADATA: {it['slug']} ==="
        )
        blocks.append(
            "\n".join([
                header,
                f"Slug / Base Filename : {it['slug']}",
                f"Vector EPS File      : {it['slug']}.eps (EPS 9 / PostScript Level 2)",
                f"Preview JPG File     : {it['slug']}.jpg",
                f"Illustrator AI File  : {it['slug']}.ai",
                f"Archive ZIP File     : {it['slug']}.zip",
                "",
                f"Title ({len(it['title'])}/70 chars):",
                it["title"],
                "",
                f"Description ({len(it['description'])}/200 chars):",
                it["description"],
                "",
                f"Top 10 Primary Keywords:",
                top10,
                "",
                f"All Keywords ({len(it['keywords'])}/50):",
                kw_str,
                "",
                "Platform Categories & Settings:",
                f"  - Adobe Stock : {it['adobe_category']} ({adobe_name}) | Upload: {it['slug']}{adobe_ext}",
                f"  - Shutterstock  : {ss_cats} | Illustration={it['illustration']} | Mature={it['mature_content']} | Editorial={it['editorial']} | Upload: {it['slug']}.eps",
                f"  - Vecteezy     : License={it['vecteezy_license']} | Upload: {it['slug']}.eps",
                f"  - VectorStock  : {ss_cats} | Upload Pair: {it['slug']}.zip + {it['slug']}.jpg",
            ])
        )
    txt_path.write_text(("\n\n" + "=" * 60 + "\n\n").join(blocks) + "\n", encoding="utf-8")
    written.append(str(txt_path))
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate validated microstock CSVs and metadata.txt.")
    parser.add_argument("--input", help="Path to JSON file (single dict or list of dicts).")
    parser.add_argument("--out-dir", required=True, help="Output folder for CSVs and metadata.txt.")
    parser.add_argument("--jpg", help="Optional single JPG path to embed XMP + IPTC metadata into.")
    parser.add_argument("--adobe-ext", default=".eps", choices=[".eps", ".ai"], help="Filename extension in adobestock.csv.")
    parser.add_argument("--vecteezy-ftp", action="store_true", help="Omit file extension in vecteezy.csv Filename (FTP mode).")
    # Direct CLI flags for single-asset invocation without JSON file
    parser.add_argument("--slug")
    parser.add_argument("--title")
    parser.add_argument("--description")
    parser.add_argument("--keywords")
    parser.add_argument("--adobe-category", type=int)
    parser.add_argument("--shutterstock-categories")
    parser.add_argument("--vecteezy-license", default="pro")
    parser.add_argument("--allow-trademarks", action="store_true", help="Allow trademarked terms for explicit editorial assets.")
    args = parser.parse_args()

    raw_items: list[dict[str, Any]]
    if args.input:
        loaded = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8-sig"))
        raw_items = loaded if isinstance(loaded, list) else [loaded]
    else:
        if not (args.slug and args.title and args.keywords and args.adobe_category and args.shutterstock_categories):
            parser.error("Provide --input JSON or all required CLI flags (--slug, --title, --keywords, --adobe-category, --shutterstock-categories).")
        raw_items = [{
            "slug": args.slug,
            "title": args.title,
            "description": args.description or args.title,
            "keywords": args.keywords,
            "adobe_category": args.adobe_category,
            "shutterstock_categories": args.shutterstock_categories,
            "vecteezy_license": args.vecteezy_license,
            "jpg": args.jpg,
        }]

    validated: list[dict[str, Any]] = []
    all_errors: list[str] = []
    all_warnings: list[str] = []

    for idx, raw in enumerate(raw_items):
        norm, errs, warns = validate_item(raw, allow_trademarks=args.allow_trademarks)
        if errs:
            all_errors.extend([f"Item {idx} ({raw.get('slug', '?')}): {e}" for e in errs])
        all_warnings.extend([f"Item {idx} ({raw.get('slug', '?')}): {w}" for w in warns])
        validated.append(norm)

    if all_errors:
        print(json.dumps({"ok": False, "errors": all_errors, "warnings": all_warnings}, indent=2))
        return 1

    out_dir = pathlib.Path(args.out_dir).resolve()
    written = write_outputs(
        validated,
        out_dir,
        adobe_ext=args.adobe_ext,
        vecteezy_ftp=args.vecteezy_ftp,
    )

    embedded_jpgs: list[str] = []
    for it in validated:
        jpg_target = it.get("jpg") or (args.jpg if len(validated) == 1 else None)
        if jpg_target:
            jp = pathlib.Path(jpg_target)
            if jp.exists():
                embed_jpeg_metadata(jp, it["title"], it["description"], it["keywords"])
                embedded_jpgs.append(str(jp))
            else:
                all_warnings.append(f"JPG path not found for XMP/IPTC embedding: {jp}")

    print(json.dumps({
        "ok": True,
        "count": len(validated),
        "written": written,
        "embedded_jpgs": embedded_jpgs,
        "warnings": all_warnings,
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
