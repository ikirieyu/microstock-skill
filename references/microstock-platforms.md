# Spesifikasi Teknis & Metadata Microstock (4 Platform)

Dokumen ini merangkum standar teknis file dan format metadata CSV resmi untuk **Adobe Stock**, **Shutterstock**, **Vecteezy**, dan **VectorStock**.

---

## 1. Ukuran Kanvas Adaptif & Standar File Microstock

Ukuran dan rasio kanvas **harus mengikuti kebutuhan desain** (bukan dikunci pada satu ukuran kaku). Untuk memastikan satu desain lolos ke seluruh platform tanpa memotong atau menarik rasio gambar:

### A. Cara Menentukan Ukuran Kanvas dari Desain
1. **Desain dengan Rasio Tetap** (*web banner 16:9 / 2:1 / 3:1, poster/kartu 4:5 / 3:4, set ikon grid, pola seamless 1:1*):
   - Rancang lebar (`W0`) dan tinggi (`H0`) sesuai proporsi alami desainnya.
   - Untuk desain dengan bingkai/latar penuh, biarkan kanvas pas dengan bingkai luar desain (`0%` padding tambahan).
2. **Desain Bebas / Objek Terisolasi** (*emblem, maskot, ilustrasi objek tunggal, buket botani, set ikon lepas*):
   - Gambar pada proporsi alaminya, lalu rapatkan artboard ke batas objek (`artboard.fitToArt`) ditambah padding seimbang (misalnya `4%–8%` dari sisi terpendek) agar tidak ada area kosong berlebih.
3. **Penyesuaian Skala Proporsional (Menjaga Rasio `W : H` 100% Utuh)**:
   - Jika target hanya **Shutterstock + Vecteezy + VectorStock**: pastikan luas kanvas & bounding box karya berada di **`4.0–25.0 MP`** (misal target `6–16 MP`).
   - Jika target **semua 4 platform sekaligus** (termasuk **Adobe Stock** yang mensyaratkan artboard `>= 15 MP`): pilih irisan **`15.0–24.0 MP`** (misal target `16.0 MP`).
   - Rumus skala seragam (mengubah ukuran artboard + seluruh artwork secara proporsional tanpa distorsi):
     $$s = \sqrt{\frac{\text{TargetMP} \times 1\,000\,000}{W_0 \times H_0}}, \qquad W = \operatorname{round}(W_0 \cdot s), \qquad H = \operatorname{round}(H_0 \cdot s)$$
   - Contoh berbagai rasio desain pada `TargetMP = 16.0`:
     - `16:9` (banner) → `5333 × 3000 pt` (`16.0 MP`)
     - `2:1` (wide header) → `5657 × 2828 pt` (`16.0 MP`)
     - `4:5` (poster/IG) → `3578 × 4472 pt` (`16.0 MP`)
     - `3:4` (editorial card) → `3464 × 4619 pt` (`16.0 MP`)
     - `1:1` (badge/pattern) → `4000 × 4000 pt` (`16.0 MP`)
   - Jika pengguna meminta ukuran eksak tertentu (misal `1920 × 1080 pt` atau ukuran cetak spesifik), pertahankan ukuran tersebut lalu atur `ppi` ekspor JPG agar hasil raster JPG tetap memenuhi batas resolusi platform.

### B. Tabel Standar Teknis Lintas Platform

| Parameter | Nilai Rekomendasi | Alasan Kompatibilitas Lintas Platform |
| :--- | :--- | :--- |
| **Artboard Size** | Mengikuti rasio desain `W × H` (target area `15–24 MP` untuk 4 platform; min `4 MP` untuk Shutterstock/Vecteezy) | Memenuhi **Adobe Stock** (`15–65 MP`), **Shutterstock** (`4–25 MP`), **Vecteezy** (`4–25 MP`), dan **VectorStock** (`>= 1000 px`). |
| **Color Mode** | `RGB` (`sRGB`) | Wajib RGB untuk Adobe Stock, direkomendasikan sRGB untuk preview akurat di Shutterstock, Vecteezy, VectorStock. |
| **Origin** | `(0, 0)` | Sesuai syarat Adobe Stock (sudut kiri atas artboard di `(0,0)`). |
| **Artwork Bounding Box** | Rapat mengikuti artboard (isi 85–100% kanvas; minimal `>= 4 MP`) | Shutterstock menghitung resolusi dari **bounding box objek vektor**, bukan artboard kosong! |
| **EPS Level** | **PostScript Level 2** (`level: 2`), tanpa preview TIFF/PNG (`previewFormat: "none"`, `thumbnails: false`) | Kompatibel setara **EPS 8/9/10 legacy** ("jangan versi tinggi, cukup EPS 9"), ukuran ramping sesuai anjuran VectorStock, bebas objek modern/transparansi mentah. |
| **Fonts / Type** | 100% di-outline (`type.createOutlines`) | Nol missing font error di semua platform. |
| **Raster / Transparency** | 0% raster, 0% drop shadow/blur/opacity `< 100%` | Menghindari penolakan *"Contains raster effects / bitmaps in EPS"*. |
| **JPG Preview** | `ppi: 72` (atau `ppi` lebih tinggi bila artboard `< 4 MP`), `quality: 95`, `colorModel: "rgb"`, `<= 25 MB` | Lolos batas VectorStock (`>= 1000 px`, `<= 25 MB`) sekaligus layak jual sebagai JPG standalone (`>= 4 MP`). |
| **AI File** | PDF-compatible `.ai` (`aiVersion: "pdf"`, `editingData: true`, `<= 45 MB`) | Standar `.ai` Adobe Stock dengan layer dan path tetap bisa diedit. |
| **ZIP Archive** | `<slug>.zip` berisi **hanya `<slug>.eps`** di root arsip (`<= 150 MB`) | Siap upload pasangan `ZIP + JPG` VectorStock dan arsip EPS bersih. |

---

## 2. Ringkasan Upload per Platform

| Platform | File yang Diupload | Format CSV / Metadata |
| :--- | :--- | :--- |
| **Adobe Stock** | `<slug>.eps` atau `<slug>.ai` langsung (tanpa ZIP) | `adobestock.csv` diupload setelah file muncul di tab *New* |
| **Shutterstock** | `<slug>.eps` langsung (sistem auto-generate JPG) | `shutterstock.csv` diupload lewat tombol CSV di halaman *Submit* setelah file diproses |
| **Vecteezy** | `<slug>.eps` langsung (sistem auto-generate JPG) | `vecteezy.csv` diupload di halaman *Add Data* (`Filename` tanpa ekstensi jika via FTP) |
| **VectorStock** | `<slug>.zip` (berisi `.eps`) + `<slug>.jpg` berpasangan | Tidak ada importer CSV bawaan di web; gunakan IPTC/XMP tertanam di `.jpg`, `vectorstock.csv` (untuk Xpiks/Microstock+), atau salin dari `metadata.txt` |

---

## 3. Spesifikasi CSV Resmi Setiap Platform

### A. Adobe Stock (`adobestock.csv`)
- **Urutan Kolom**: `Filename,Title,Keywords,Category,Releases`
- **Aturan**:
  - `Filename`: Persis sama dengan file yang diupload beserta ekstensi (misal `solar_home_01.eps`), rekomendasi `<= 30` karakter.
  - `Title`: Maksimal **70 karakter**, deskriptif tanpa koma berlebihan atau istilah teknis file ("vector", "eps").
  - `Keywords`: Maksimal **50 kata kunci**, dipisahkan koma dalam tanda kutip ganda. **10 kata kunci pertama paling berpengaruh** pada ranking pencarian.
  - `Category`: Angka **1–21** (bukan nama teks).
  - `Releases`: Kosongkan jika tidak ada model/properti.

**Daftar ID Kategori Resmi Adobe Stock (1–21):**

| ID | Nama Kategori | ID | Nama Kategori |
| :-: | :--- | :-: | :--- |
| `1` | Animals | `12` | Lifestyle |
| `2` | Buildings and Architecture | `13` | People |
| `3` | Business | `14` | Plants and Flowers |
| `4` | Drinks | `15` | Culture and Religion |
| `5` | The Environment | `16` | Science |
| `6` | States of Mind | `17` | Social Issues |
| `7` | Food | `18` | Sports |
| `8` | Graphic Resources | `19` | Technology |
| `9` | Hobbies and Leisure | `20` | Transport |
| `10` | Industry | `21` | Travel |
| `11` | Landscapes | | |

---

### B. Shutterstock (`shutterstock.csv`)
- **Urutan Kolom**: `Filename,Description,Keywords,Categories,Illustration,Mature Content,Editorial`
- **Aturan**:
  - `Filename`: Nama file persis dengan ekstensi (misal `solar_home_01.eps`).
  - `Description`: Kalimat faktual **5–200 karakter** (minimal 5 kata), tanpa klaim promosi ("best", "cheap").
  - `Keywords`: **7–50 kata kunci**, dipisahkan koma, tanpa duplikasi kata dasar (*stem spamming*).
  - `Categories`: **1 atau 2 kategori** persis dari daftar resmi di bawah, dipisahkan koma (misal `Technology,Business/Finance`).
  - `Illustration`: `yes` (untuk karya vektor).
  - `Mature Content`: `no` (kecuali konten dewasa).
  - `Editorial`: `no` (untuk vektor komersial).

**Daftar 26 Kategori Resmi Shutterstock (Foto & Vektor — Case-Sensitive):**
- `Abstract`
- `Animals/Wildlife`
- `Backgrounds/Textures`
- `Beauty/Fashion`
- `Buildings/Landmarks`
- `Business/Finance`
- `Celebrities`
- `Education`
- `Food and Drink`
- `Healthcare/Medical`
- `Holidays`
- `Industrial`
- `Interiors`
- `Miscellaneous`
- `Nature`
- `Objects`
- `Parks/Outdoor`
- `People`
- `Religion`
- `Science`
- `Signs/Symbols`
- `Sports/Recreation`
- `Technology`
- `The Arts`
- `Transportation`
- `Vintage`

---

### C. Vecteezy (`vecteezy.csv`)
- **Urutan Kolom Resmi**: `Filename,Title,Keywords,License` (**hanya 4 kolom** — jangan sisipkan `Description` karena menggeser posisi `Keywords` & `License`)
- **Format Baris & Kutipan**: Header tanpa tanda kutip (`Filename,Title,Keywords,License`), sedangkan seluruh sel data diapit tanda kutip ganda (`"namafile.eps","Judul","kw1, kw2, ...","pro"`), encoding UTF-8 tanpa BOM.
- **Aturan**:
  - `Filename`: Nama file tanpa spasi (`solar_home_01.eps` untuk upload web; tanpa ekstensi `solar_home_01` jika via FTP).
  - `Title`: Judul deskriptif yang jelas.
  - `Keywords`: Kata kunci dipisahkan koma + spasi (`", "`), maksimal **50 kata kunci**.
  - `License`: Huruf kecil **`"pro"`** atau **`"free"`** (jangan kapital `Pro`/`Free`).

---

### D. VectorStock (`vectorstock.csv` + XMP/IPTC di `.jpg` + `metadata.txt`)
- **Urutan Kolom CSV**: `Filename,Title,Description,Keywords,Categories`
- **Catatan Penting**: Portal web VectorStock membaca **IPTC/XMP metadata dari `.jpg`** yang berpasangan dengan `.zip`, atau menerima upload via tools seperti Xpiks / Microstock+. Script `generate_metadata.py` menghasilkan `vectorstock.csv`, menyematkan XMP/IPTC langsung ke `<slug>.jpg`, sekaligus menyediakan `metadata.txt` untuk copy-paste cepat di halaman *Edit details*.
