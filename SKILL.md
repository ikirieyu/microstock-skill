---
name: vectorcraft-microstock
description: >-
  End-to-end workflow for researching high-demand commercial microstock topics,
  drawing clean non-AI-slop vector illustrations in VectorCraft via its MCP
  server, iteratively inspecting and revising renders until visually flawless,
  exporting microstock-compliant EPS 9 (PostScript Level 2), JPG, AI, and
  EPS-only ZIP packages, and generating bulk metadata CSVs for Adobe Stock,
  Shutterstock, Vecteezy, and VectorStock plus one consolidated metadata.txt.
  Use whenever the user asks to create microstock vectors, commercial vector
  assets, or export VectorCraft illustrations with microstock metadata.
---

# VectorCraft Microstock Studio

Skill ini memandu pembuatan aset vektor komersial berkualitas tinggi di **VectorCraft** melalui **MCP server (`vectorcraft-cli mcp`)**, mulai dari riset pasar, perancangan vektor bebas *AI slop*, verifikasi visual berulang, ekspor standar microstock (**EPS 9 / PostScript Level 2**, **JPG**, **AI**, **ZIP berisi EPS**), hingga pembuatan metadata **CSV untuk 4 platform** (Adobe Stock, Shutterstock, Vecteezy, VectorStock) dan **1 file `metadata.txt`**.

> [!IMPORTANT]
> Pastikan MCP server `vectorcraft` terdaftar di `~/.gemini/config/mcp_config.json` (`vectorcraft-cli.exe mcp`).
> - Jika ingin **melihat AI menggambar live di layar VectorCraft**, jalankan [launch_vectorcraft_mcp.ps1](./scripts/launch_vectorcraft_mcp.ps1) (`vectorcraft.exe --control 7979`) sebelum sesi dimulai.
> - Jika tidak dijalankan, `vectorcraft-cli mcp` otomatis berjalan dalam mode `--headless` dengan hasil byte ekspor yang identik.

---

## Struktur Output Proyek

Simpan setiap karya baru dalam folder proyek tersendiri di workspace agar siap upload:

```text
# Proyek tunggal:
<project-dir>/<slug>/
├── <slug>.vectorcraft          # Master file native VectorCraft (editable)
├── <slug>.eps                  # EPS 9 / PostScript Level 2 (microstock standard)
├── <slug>.jpg                  # Preview RGB resolusi tinggi
├── <slug>.ai                   # PDF-compatible Adobe Illustrator (.ai)
├── <slug>.zip                  # Arsip ZIP berisi HANYA <slug>.eps di root
├── metadata/
│   ├── adobestock.csv          # CSV resmi Adobe Stock
│   ├── shutterstock.csv        # CSV resmi Shutterstock
│   ├── vecteezy.csv            # CSV resmi Vecteezy
│   ├── vectorstock.csv         # CSV kompatibel VectorStock / multi-uploader
│   └── metadata.txt            # 1 file teks ringkas siap copy-paste
└── qa/
    └── preview_v1.png ...      # Render QA selama siklus revisi (jangan diupload)

# Proyek batch (misal 10 desain 1 tema dalam 1 perintah):
<collection-dir>/
├── <slug_01>/ ... <slug_10>/   # Masing-masing berisi .vectorcraft, .eps, .jpg, .ai, .zip, qa/
└── metadata/
    ├── adobestock.csv          # 10 baris gabungan siap bulk upload
    ├── shutterstock.csv        # 10 baris gabungan siap bulk upload
    ├── vecteezy.csv            # 10 baris gabungan siap bulk upload
    ├── vectorstock.csv         # 10 baris gabungan siap bulk upload
    └── metadata.txt            # 1 file TXT berisi seluruh 10 aset
```

> [!CAUTION]
> Panjang `<slug>` **maksimal 26 karakter** (huruf kecil, angka, tanda `-` atau `_`, tanpa spasi) agar `<slug>.eps` (`<= 30` karakter) lolos batas panjang nama file Adobe Stock dan parser FTP microstock.

---

## Mode Batch: 1 Tema → Banyak / 10 Desain 100% Berbeda (1 Perintah)

Bila pengguna meminta pembuatan banyak desain sekaligus (misalnya **10 desain berbeda dari 1 tema**) dalam satu perintah:

1. **Matriks Keberagaman Wajib (Anti-Duplikat / Anti-*Similar Content*)**:
   Setiap desain dalam batch **WAJIB berbeda 100%** pada seluruh 5 sumbu berikut agar tidak ditolak Adobe Stock sebagai *Similar Content in Our Collection*:
   - **Sub-konsep & Pembeli**: beda kegunaan komersial (misal poster cetak, banner web lebar, vertical story, adegan isometrik, kartu botani, kemasan artisan, bento widget asimetris, banner promo, pola seamless). **Maksimal 1 set ikon modular per batch 10 desain**, dan **dilarang membuat grid ikon/badge datar polos (`3×2`/`3×3`) di atas latar putih kosong** karena sangat jenuh dan sering ditolak sebagai *Similar Content*.
   - **Gaya Visual**: beda teknik konstruksi (Bauhaus datar berlapis, paper-cut arsitektural, retro synthwave, linocut/woodcut botani, isometrik 3D-flat, bento neo-brutalist, dark-mode UI mockup, vintage ticket bertekstur, celestial editorial, pola geometri periodik).
   - **Ukuran & Rasio Kanvas**: sesuaikan setiap desain dengan rasio alaminya (`3:4`, `21:9`, `16:9`, `5:7`, `1:1`, `3:2`, `3:1`, `9:16`, `4:3`, `5:4`).
   - **Palet Warna**: dilarang memakai palet yang sama antar desain.
   - **Komposisi & Titik Fokus**: konstruksi geometri baru dengan kedalaman latar-tengah-depan (*full-bleed scene* atau bingkai penuh), tanpa mendaur ulang susunan grid kosong.
2. **Inspeksi Visual Kolektif**: Render seluruh QA preview (atau contact sheet) dan periksa satu per satu dengan `read_file`; revisi desain mana pun yang masih memiliki cacat sebelum ekspor final.
3. **Verifikasi Batch & Metadata Gabungan**:
   - Jalankan `package_and_verify.py --batch-root "<collection-dir>"` untuk mengecek seluruh 10 aset sekaligus.
   - Jalankan `generate_metadata.py --input "<collection-dir>/metadata/batch_meta.json" --out-dir "<collection-dir>/metadata"` (dengan field `"jpg"` di tiap item JSON) untuk menghasilkan **4 CSV gabungan (10 baris)** + **1 `metadata.txt` terpadu** + XMP/IPTC tertanam di ke-10 JPG.

---

## Fase 1: Riset Pasar & Referensi (WAJIB Sebelum Menggambar)

**DILARANG memanggil `draw_shape` / `draw_path` sebelum menyelesaikan riset berikut:**

1. **Riset Tren, Jenis Produk Nyata & Referensi Gambar (`search_web` + Studi Visual WAJIB)**:
   - **Jangan hanya mengandalkan pencarian keyword teks lalu menebak bentuk/rumus sendiri!** Pahami dulu **jenis/kategori produk komersial yang benar-benar dicari desainer** pada topik tersebut (misalnya untuk `halftone`: *45° linear gradient transition strips*, *radial sphere shading*, *variable-width line screen engraving*, *manga speedlines + Ben-Day frame*, *op-art distortion grid*, *seamless halftone tile*, dst.).
   - **Cari & Inspeksi Referensi Gambar Nyata terlebih dahulu**: gunakan `browser` (membuka galeri Adobe Stock / Shutterstock / Vecteezy bila aktif) atau buat lembar studi referensi visual via `image-generator` dan baca dengan `read_file` untuk mempelajari **proporsi asli, kepadatan elemen (seperti dot pitch rapat vs jarak renggang), screen angle (`45°`), alur negatif-positif, serta anatomi desain komersial terbaik** sebelum mulai menggambar atau menulis skrip geometri.
   - Cek tanggal hari ini dan targetkan **4–8 minggu ke depan** (momen musiman/event/kampanye komersial) atau kebutuhan evergreen B2B/komersial bervolume tinggi (lihat panduan niche di [anti-ai-slop-vector-craft.md](./references/anti-ai-slop-vector-craft.md)).
   - Validasi **siapa pembelinya** (desainer web, studio kemasan, pembuat presentasi, penerbit editorial) dan bagaimana aset akan dipakai ulang (butuh *copy space*, isolasi objek yang mudah dipindah, atau modularitas set).
2. **Audit Keamanan IP, Trademark & Anti-Jenuh Microstock**:
   - **NOL** merek dagang, logo nyata, karakter berhak cipta, desain produk ikonik bermerek, wajah orang nyata, atau properti ikonik tanpa rilis.
   - **NOL ikon tiruan logo aplikasi**: hindari tombol *play* dalam lingkaran/kotak yang mirip logo YouTube, gelembung pesan/kamera/peta yang menyerupai ikon merek OS/sosial media populer (`Visible Trademark` Shutterstock).
   - **NOL kata merek di metadata**: dilarang menulis nama merek/OS/platform di `slug`, `title`, `description`, atau `keywords` (seperti `iOS`, `Android`, `Docker`, `Kubernetes`, `Notion`, `Instagram`, `TikTok`, `YouTube`, `Photoshop`, `Copilot`, `ChatGPT`). Gunakan istilah netral generik (`mobile app`, `container platform`, `workspace card`, `social story`, `ai assistant`).
   - **Anti-Karakter Spesial & Stem Spamming**: gunakan hanya kalimat Bahasa Inggris bersih tanpa karakter `( ) [ ] / & : • ! ? © ® ™` di judul/deskripsi/keyword, dan jangan mengulang akar kata yang sama berlebih dalam daftar keyword.
3. **Riset Proporsi Visual & Cetak Biru (*Blueprint*)**:
   - **Sesuaikan ukuran & rasio kanvas dengan desainnya** (jangan memaksa semua karya memakai rasio baku yang sama):
     - Pilih rasio aspek (`W : H`) yang paling tepat melayani subjek & fungsi desain — misal banner web `16:9` / `2:1` / `3:1`, poster atau kartu vertikal `4:5` / `3:4` / `2:3`, grid set ikon `3:2` / `4:3`, lencana/pola *seamless* `1:1`, atau proporsi bebas mengikuti siluet objek.
     - Untuk **banner/kartu full-bleed**, rancang dimensi kanvas tepat sebesar bingkai desainnya (`0%` padding ekstra).
     - Untuk **ikon, stiker, maskot, atau ilustrasi terisolasi**, gambar sesuai proporsi alaminya lalu rapatkan kanvas mengikuti batas karya nyata (*bounding box*) dengan padding seimbang (`4%–8%` dari sisi terpendek) menggunakan `artboard.fitToArt` + `artboard.setProps`.
     - **Kepatuhan Microstock Tanpa Merusak Rasio**: Pertahankan rasio desain `W : H` apa adanya. Jika luas `W × H` berada di luar rentang microstock (`4–25 MP` minimum Shutterstock/Vecteezy; `15–25 MP` irisan aman bersama Adobe Stock), skalakan secara **seragam** (`s = sqrt((TargetMP × 1_000_000) / (W × H))`) dengan `artboard.setProps {scaleArt: true, strokes: true, corners: true, patterns: true}` — atau biarkan ukuran asli bila pengguna meminta dimensi spesifik. Lihat rumus & detail di [microstock-platforms.md](./references/microstock-platforms.md).
   - Rancang palet harmonis (4–8 warna utama + varian bayangan/highlight, lengkap dengan peran warna), hierarki layer, dan koordinat elemen sebelum mulai menggambar.

---

## Fase 2: Konstruksi Vektor Anti-AI-Slop di VectorCraft (Dual-Engine)

Baca panduan teknik lengkap di [anti-ai-slop-vector-craft.md](./references/anti-ai-slop-vector-craft.md) dan referensi API MCP di [vectorcraft-mcp-cheatsheet.md](./references/vectorcraft-mcp-cheatsheet.md).

Pilih **jalur konstruksi yang tepat** sesuai karakter objek agar ilustrasi tidak pernah terlihat kaku atau seperti primitif kasar:

### Jalur A — Pipeline Organik / Realistis (`Unlimited-SVG` + Reference Art → VectorCraft)
Gunakan jalur ini untuk **benda nyata yang kompleks, anatomi hewan/karakter, makanan/minuman detail, kendaraan, peralatan dapur/kopi, atau botani natural** yang akan terlihat kaku jika digambar manual dengan primitif sederhana:

1. **Buat Gambar Referensi Bersih (`image-generator`)**:
   - Minta subagent `image-generator` menghasilkan ilustrasi datar bergaya *editorial flat-vector / 2-tone cel-shading* dengan kontur halus presisi, latar polos seragam (krem/putih `#FFFFFF`), **tanpa grain foto, tanpa blur, tanpa drop shadow, tanpa teks, dan tanpa merek/logo**.
   - Periksa gambar referensi dulu dengan `read_file`; ulangi jika ada distorsi anatomi, artefak teks, atau bayangan kabur.
2. **Konversi Gambar → SVG Bersih EPS-9 ([unlimited_svg_bridge.py](./scripts/unlimited_svg_bridge.py))**:
   ```powershell
   python .agents/skills/vectorcraft-microstock/scripts/unlimited_svg_bridge.py --input "<ref_image>" --output "<project-dir>/<slug>/qa/<slug>_organic.svg" --backend auto --temperature 0.5
   ```
   - Urutan backend otomatis (`--backend auto`):
     1. **`vllm`** (`UNLIMITED_SVG_URL` bila menjalankan server `baidu/Unlimited-SVG` lokal/cloud GPU)
     2. **`hf-space`** (Hugging Face ZeroGPU Space `akhaliq/Unlimited-SVG-ZeroGPU`, mendukung `HF_TOKEN`)
     3. **`hf-local`** (`baidu/Unlimited-SVG` via `transformers` + CUDA BF16 lokal)
     4. **`vectorcraft-trace`** (*fallback* offline bawaan VectorCraft `imageTrace.makeAndExpand` `mode: "color"`, `overlapping`, `gradients: false`, `autoGrouping: false`, `byColor: true`, otomatis dirapatkan & diskalakan ke target MP).
   - Script otomatis membuang bar letterbox abu-abu `#7F7F7F` dari *padding* `2048×2048` `Unlimited-SVG`, memulihkan `viewBox` rasio asli, serta membersihkan `<filter>`, `<image>`, dan `opacity < 1` agar aman untuk EPS Level 2.
3. **Buka SVG di VectorCraft & Sempurnakan (`open_file`)**:
   - Buka `<slug>_organic.svg` dengan `open_file`, rapikan warna/layer, tambahkan tipografi *outlined* atau bingkai komersial bila perlu via MCP, lalu jalankan `fit_canvas_to_design.py` (`15–24 MP`) dan lanjutkan ke Fase 3.

### Jalur B — Konstruksi Geometris Langsung via MCP (`draw_shape` / `draw_path`)
Gunakan jalur ini untuk **set ikon UI/UX presisi, pola *seamless* matematis, tipografi poster, kartu arsitektural, widget Bento, atau diagram isometrik teknis**:

1. **Buat Dokumen Baru**:
   - Gunakan `command_run` → `file.new` dengan `units: "Points"`, `colorMode: "rgb"`, `rasterEffectsPpi: 300`, `width` & `height` sesuai ukuran alami atau proporsi desain di blueprint (origin `(0, 0)`).
2. **Aturan Kualitas Karya (Anti-Slop)**:
   - Gunakan **kurva Bézier halus** (`draw_path` dengan handle `in`/`out` atau path SVG `d` `C`/`S`/`Q`) untuk siluet organik, lipatan, daun, ekspresi karakter, atau objek realistis — **jangan** hanya menumpuk kotak/lingkaran kaku.
   - Gunakan **operasi Pathfinder nyata** (`pathfinder`: `unite`, `minusFront`, `intersect`, `divide`) untuk membuat lubang/potongan bersih — **jangan** menipu potongan dengan shape berwarna putih di atas latar.
   - **100% Vektor Murni Tanpa Raster**: Dilarang memakai `blur.gaussian`, `stylize.dropShadow`, `stylize.outerGlow`, blend mode non-normal, atau `opacity < 100` pada objek EPS agar tidak memicu rasterisasi saat flattening. Bangun kedalaman dengan *cel-shading* 2–3 nada, highlight terukur, dan tekstur vektor bersih.
   - **Kesesuaian Kanvas & Bounding Box**: Pastikan artwork tidak tenggelam dalam kanvas yang terlalu longgar maupun terpotong di tepi; untuk objek terisolasi rapatkan artboard ke desain lewat `artboard.fitToArt` (atau [fit_canvas_to_design.py](./scripts/fit_canvas_to_design.py)), dan jaga bounding box objek memenuhi minimal `>= 4 MP` saat diekspor ke Shutterstock/Vecteezy.
   - **Organisasi Layer & Tipografi**: Beri nama setiap layer dan grup secara logis (`Background`, `Midground`, `Hero`, `Details`). Jika ada teks, konversi seluruhnya menjadi kurva (`type.createOutlines`) sebelum ekspor akhir.

---

## Fase 3: Inspeksi Visual, Audit Teknis & Loop Revisi (WAJIB)

**Jangan pernah langsung ekspor final tanpa inspeksi visual dan teknis:**

1. **Inspeksi Struktural (`doc_inspect` + `command_run`)**:
   - Jalankan `object.path.cleanUp` (`{strayPoints: true, unpaintedObjects: true, emptyTextPaths: true, hairlineSlivers: true}`).
   - Cek `select.object.openPaths` (pastikan path berisi fill selalu tertutup) dan `document.info` (pastikan `fonts: []`, `images: {}`, `colorMode: "RGB"`).
   - Jika ada garis dekoratif/ikon monoline yang perlu konsistensi skala, jalankan `object.path.outlineStroke`.
2. **Render & Inspeksi Mata (`render_preview` / `screenshot` → `read_file`)**:
   - Simpan preview ke `qa/preview_v1.png` lalu buka gambar tersebut dengan `read_file` dan evaluasi kritis:
     - Apakah siluet tetap terbaca jelas pada ukuran thumbnail kecil?
     - Apakah ada proporsi janggal, tumpang tindih cacat, sambungan Bézier patah, celah antar shape, atau kontras warna lemah?
     - Apakah terlihat seperti karya studio komersial profesional dan **bukan** *AI slop*?
3. **Loop Perbaikan**:
   - Jika ditemukan kekurangan sekecil apa pun, perbaiki langsung melalui MCP (`draw_path`, `pathfinder`, `set_paint`, `transform`), simpan render baru (`qa/preview_v2.png`), dan periksa ulang hingga benar-benar rapi dan layak jual.

---

## Fase 4: Ekspor Microstock & Verifikasi Paket

Simpan file master, lalu ekspor tepat 4 format deliverable plus arsip ZIP EPS:

1. **Embed File Info di VectorCraft**: Jalankan `command_run` `file.info` (`title`, `description`, `keywords`).
2. **Simpan Master**: `save_file` → `<slug>.vectorcraft`.
3. **Ekspor EPS 9 / PostScript Level 2**:
   - Gunakan `export` dengan `format: "eps"`, `artboard: 0`, dan `options` berikut:
     ```json
     {
       "level": 2,
       "previewFormat": "none",
       "thumbnails": false,
       "cmykPostScript": false,
       "compatibleGradients": true,
       "flattenerPreset": "high",
       "embedFonts": true,
       "useArtboards": true
     }
     ```
4. **Ekspor JPG Preview Resolusi Tinggi**:
   - Gunakan `export` dengan `format: "jpg"`, `artboard: 0`, dan `options`:
     ```json
     {
       "ppi": 72,
       "quality": 95,
       "colorModel": "rgb",
       "antiAlias": "art",
       "background": "white",
       "embedIcc": true,
       "method": "baseline"
     }
     ```
     *(Catatan: `ppi: 72` menghasilkan `1 px = 1 pt`. Jika ukuran kanvas desain `< 4 MP` atau sisi terpendek `< 1000 px`, naikkan `ppi` secara proporsional—misalnya `ppi: 144` atau `216`—atau gunakan `scale` sehingga ekspor JPG tetap `>= 4 MP` dan `>= 1000 px` tanpa mengubah rasio desain.)*
5. **Ekspor AI (PDF-Compatible)**:
   - Gunakan `export` dengan `format: "ai"` dan `options`:
     ```json
     {
       "aiVersion": "pdf",
       "pdfCompatible": true,
       "editingData": true,
       "compress": true
     }
     ```
6. **Bungkus ZIP + Audit Otomatis**:
   Jalankan [package_and_verify.py](./scripts/package_and_verify.py) untuk membuat `<slug>.zip` (berisi hanya `<slug>.eps` di root) dan memverifikasi header EPS `LanguageLevel: 2`, nol raster/font, dimensi JPG RGB, integritas `.ai`, dan integritas `.zip`:
   ```powershell
   python .agents/skills/vectorcraft-microstock/scripts/package_and_verify.py --dir "<project-dir>/<slug>" --slug "<slug>"
   ```

---

## Fase 5: Pembuatan Metadata CSV (Semua Platform) + 1 `metadata.txt`

Setelah ekspor lolos verifikasi di Fase 4, langsung buat **seluruh CSV** dan **1 file `metadata.txt`** menggunakan [generate_metadata.py](./scripts/generate_metadata.py):

1. Siapkan file spesifikasi JSON (`metadata/meta_input.json`) berisi:
   - `slug`, `title` (`<= 70` karakter, deskriptif komersial, tanpa kata spam seperti *"vector eps"*),
   - `description` (`5–200` karakter, kalimat lengkap faktual untuk Shutterstock & Vecteezy),
   - `keywords` (`25–50` kata kunci berbahasa Inggris yang relevan; **10 kata kunci pertama paling penting**),
   - `adobe_category` (ID angka `1–21`, lihat [microstock-platforms.md](./references/microstock-platforms.md)),
   - `shutterstock_categories` (1–2 nama kategori resmi tepat seperti daftar Shutterstock),
   - `vecteezy_license` (`"Pro"` atau `"Free"`).
2. Jalankan script generator (otomatis memvalidasi batas karakter/kategori, menulis 4 CSV + 1 `metadata.txt`, serta menyematkan XMP/IPTC metadata langsung ke `<slug>.jpg` untuk VectorStock):
   ```powershell
   python .agents/skills/vectorcraft-microstock/scripts/generate_metadata.py --input "<project-dir>/<slug>/metadata/meta_input.json" --out-dir "<project-dir>/<slug>/metadata" --jpg "<project-dir>/<slug>/<slug>.jpg"
   ```
3. Pastikan output akhir menghasilkan:
   - `adobestock.csv`
   - `shutterstock.csv`
   - `vecteezy.csv`
   - `vectorstock.csv`
   - `metadata.txt`
   dan laporkan ringkasan hasil QA + lokasi seluruh file kepada pengguna.
