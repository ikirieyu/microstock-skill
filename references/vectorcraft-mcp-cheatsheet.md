# VectorCraft MCP Cheatsheet (Verified 0.25.2)

Referensi ringkas tool dan command ID yang sudah diverifikasi langsung pada `vectorcraft-cli.exe` (`0.25.2`).

---

## 1. Tool MCP Utama

| Kebutuhan | Nama MCP Tool | Parameter Inti |
| :--- | :--- | :--- |
| Buat dokumen baru | `command_run` | `id: "file.new"`, `params: {width, height (sesuaikan ukuran/rasio desain), units: "Points", colorMode: "rgb", rasterEffectsPpi: 300, backgroundContents: "transparent", title: "..."}` |
| Rapatkan kanvas ke desain | `command_run` | `id: "artboard.fitToArt"`, `params: {index: 0}` — merapatkan artboard tepat ke batas artwork |
| Atur ukuran/skala kanvas | `command_run` | `id: "artboard.setProps"`, `params: {index: 0, x: 0, y: 0, width, height, scaleArt: true, strokes: true, corners: true, patterns: true}` |
| Buat layer baru | `command_run` | `id: "layer.new"`, `params: {name: "Hero"}` (atau `layer.setProps` untuk rename) |
| Gambar shape primitif | `draw_shape` | `shape`: `"rectangle"\|"ellipse"\|"polygon"\|"star"\|"line"`, `fill`, `stroke`, `strokeWidth`, `radius`, `cap`, `join`, `name` |
| Gambar path Bézier / SVG | `draw_path` | `points` (`[[x,y],...]` atau `{x,y,in,out}`) atau `d` (SVG path string), `closed: true`, `fill`, `stroke`, `strokeWidth`, `cap`, `join`, `name` |
| Tambah teks | `add_text` | `text`, `x`, `y`, `fontSize`, `fontFamily`, `fill`, `justify` (wajib jalankan `type.createOutlines` sebelum ekspor final!) |
| Ubah cat/warna/gradien | `set_paint` | `ids`, `fill` (`"#rrggbb"`, `"none"`, atau `{"gradient": {...}}`), `stroke`, `strokeWidth` |
| Boolean Pathfinder | `pathfinder` | `operation`: `"unite"\|"minusFront"\|"intersect"\|"exclude"\|"divide"\|"trim"\|"merge"\|"crop"\|"outline"\|"minusBack"`, `ids: [bgId, cutId]` (back to front) |
| Transformasi | `transform` | `ids`, `dx`, `dy`, `rotate` (deg CCW), `scale`/`scaleX`/`scaleY` (%), `reflect` (`"vertical"\|"horizontal"`), `copy: true` |
| Batch langkah | `command_batch` | `steps: [{id, params}, ...]`, `atomic: true`, mendukung referensi `"$0.id"` / `"$last.id"` (maks 256 langkah per batch) |
| Inspeksi struktur | `doc_inspect` | `depth`, `ids`, `kind` — melihat layer tree, bounding box, opacity, selection |
| Render PNG untuk QA | `render_preview` / `screenshot` | `artboard: 0`, `scale: 0.25` (atau `path: ".../qa/preview_v1.png"`, `max_side: 1024`) |
| Simpan native master | `save_file` | `path: ".../<slug>.vectorcraft"` |
| Ekspor format output | `export` | `path`, `format` (`"eps"`, `"jpg"`, `"ai"`, ...), `artboard`, `options` |

> [!TIP]
> Selalu isi `stroke: "none"` secara eksplisit saat memanggil `draw_shape` / `draw_path` untuk bentuk tanpa garis tepi, karena nilai bawaan yang dihilangkan mewarisi appearance objek baru (`fill: #ffffff`, `stroke: #000000 1 pt`).

---

## 2. Command Cleanup, Outline & Preflight (`command_run`)

| Tujuan | Command ID | Parameter |
| :--- | :--- | :--- |
| Bersihkan sampah path | `object.path.cleanUp` | `{"strayPoints": true, "unpaintedObjects": true, "emptyTextPaths": true, "hairlineSlivers": true}` |
| Pilih path terbuka | `select.object.openPaths` | `{}` (lalu cek `doc_inspect` apakah ada shape ber-fill yang masih terbuka) |
| Pilih stray points | `select.object.strayPoints` | `{}` |
| Pilih sliver tipis | `select.object.hairlineSlivers` | `{}` |
| Konversi teks jadi outline | `type.createOutlines` | `{}` (pilih semua `Type` dulu dengan `select.all` atau `doc_inspect` `kind: "Type"`) |
| Konversi stroke jadi fill path | `object.path.outlineStroke` | `{}` (pilih objek ber-stroke yang ingin dikunci ukurannya) |
| Grup objek | `object.group` | `{"ids": [...]}` |
| Compound path | `object.compoundPath.make` | `{"ids": [...]}` |
| Ratakan posisi | `object.align` | `{"horizontal": "center", "vertical": "center", "to": "artboard"}` |
| Embed File Info | `file.info` | `{"title": "...", "description": "...", "keywords": [...]}` |
| Audit dokumen lengkap | `document.info` | `{}` — verifikasi `fonts: []`, `images: {}`, `colorMode: "RGB"`, `artboards` |

---

## 3. Parameter Ekspor Terverifikasi

### EPS 9 / Microstock Standard (`format: "eps"`)
```json
{
  "path": "D:/IXII/microstock/<proj>/<slug>/<slug>.eps",
  "format": "eps",
  "artboard": 0,
  "options": {
    "level": 2,
    "previewFormat": "none",
    "thumbnails": false,
    "cmykPostScript": false,
    "compatibleGradients": true,
    "flattenerPreset": "high",
    "embedFonts": true,
    "useArtboards": true
  }
}
```
- Menghasilkan header `%!PS-Adobe-3.0 EPSF-3.0`, `%%LanguageLevel: 2`, `%%DocumentData: Clean7Bit`, `%%BoundingBox: 0 0 W H`, RGB (`rg`), tanpa pembengkakan preview TIFF/PNG.

### JPG Preview (`format: "jpg"`)
```json
{
  "path": "D:/IXII/microstock/<proj>/<slug>/<slug>.jpg",
  "format": "jpg",
  "artboard": 0,
  "options": {
    "ppi": 72,
    "quality": 95,
    "colorModel": "rgb",
    "antiAlias": "art",
    "background": "white",
    "embedIcc": true,
    "method": "baseline"
  }
}
```
- `ppi: 72` menghasilkan ukuran piksel tepat `W × H` sesuai artboard (`1 px = 1 pt`). Jika artboard desain berukuran kecil (`< 4 MP` atau sisi terpendek `< 1000 px`), naikkan `ppi` (misal `144` / `216` / `300`) atau gunakan `scale` agar JPG tetap memenuhi syarat piksel tanpa mengubah rasio desain.

### Resep: Rapatkan Kanvas ke Desain & Skala Proporsional
Untuk ilustrasi terisolasi atau saat ukuran desain berubah setelah menggambar:
```powershell
python .agents/skills/vectorcraft-microstock/scripts/fit_canvas_to_design.py --in "<slug>.vectorcraft" --padding-pct 6 --target-mp 16
```
- Menjalankan `artboard.fitToArt` → memberi padding seimbang (default `6%` dari sisi terpendek, gunakan `0` untuk banner *full-bleed*) → menormalkan origin artboard ke `(0, 0)` → menskalakan artboard dan seluruh artwork secara seragam (`scaleArt: true`) agar rasio `W : H` tetap identik sambil memenuhi batas MP microstock (`--target-mp 0` untuk membiarkan ukuran asli apa adanya).

### Adobe Illustrator (`format: "ai"`)
```json
{
  "path": "D:/IXII/microstock/<proj>/<slug>/<slug>.ai",
  "format": "ai",
  "options": {
    "aiVersion": "pdf",
    "pdfCompatible": true,
    "editingData": true,
    "compress": true
  }
}
```

---

## 4. Fallback CLI Headless & Konversi `Unlimited-SVG` / Image Trace

```powershell
& "C:\Program Files\ArtCraft\VectorCraft\vectorcraft-cli.exe" info "<slug>.eps"
& "C:\Program Files\ArtCraft\VectorCraft\vectorcraft-cli.exe" convert "<slug>.eps" "qa/eps_roundtrip.png" --ppi 18
```
> Mengonversi ulang `<slug>.eps` ke PNG via `vectorcraft-cli convert` adalah cara paling akurat untuk memverifikasi bahwa file EPS Level 2 hasil ekspor ter-render persis sama dengan kanvas master tanpa artefak gradien atau clipping!

### Hybrid Neural & Native Tracing (`unlimited_svg_bridge.py`)
```powershell
# Otomatis (vllm -> hf-space -> hf-local -> vectorcraft-trace)
python .agents/skills/vectorcraft-microstock/scripts/unlimited_svg_bridge.py --input "ref.jpg" --output "organic.svg" --backend auto --temperature 0.5

# Pakai server Unlimited-SVG vLLM lokal/cloud (set UNLIMITED_SVG_URL=http://127.0.0.1:10000/v1)
python .agents/skills/vectorcraft-microstock/scripts/unlimited_svg_bridge.py --input "ref.jpg" --output "organic.svg" --backend vllm --temperature 0.2

# Pakai VectorCraft built-in multi-color tracer (100% offline, 0 raster, target 16 MP)
python .agents/skills/vectorcraft-microstock/scripts/unlimited_svg_bridge.py --input "ref.jpg" --output "organic.svg" --backend vectorcraft-trace --trace-colors 24 --target-mp 16
```
- Catatan `imageTrace.makeAndExpand` pada VectorCraft `0.25.2`: ketika `byColor: true` dipakai, `autoGrouping` harus `false`. Script di atas sudah mengatur kombinasi paling bersih (`mode: "color"`, `palette: "limited"`, `method: "overlapping"`, `gradients: false`, `paths: 85`, `corners: 75`, `noise: 4`).
