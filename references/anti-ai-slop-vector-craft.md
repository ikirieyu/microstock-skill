# Panduan Karya Vektor Anti-AI-Slop & Riset Pasar Microstock

Dokumen ini memastikan karya yang dibuat lewat VectorCraft MCP terasa seperti ilustrasi studio profesional yang benar-benar dibeli desainer/perusahaan — bukan keluaran generik yang terlihat seperti *AI slop*.

---

## 1. Mengapa Karya Vektor Gagal Laku atau Ditolak (*AI Slop*, *Similar Content* & *Trademark*)

1. **Konsep Klise & Tanpa Pembeli Nyata**: Menggambar otak neon bercahaya, puzzle jabat tangan generik, atau blob manusia berjari aneh yang sudah jutaan duplikatnya di internet.
2. **Grid Ikon / Badge Sederhana di Atas Putih Polos (*Similar Content* Adobe Stock)**: Menyusun 6–12 ikon datar sederhana atau stiker angka/teks (`2027`, `NEW YEAR`) dalam kotak grid seragam di atas `#FFFFFF` polos adalah format paling jenuh di Adobe Stock dan sangat sering ditolak sebagai *"Similar Content in Our Collection"*. Gantilah dengan adegan penuh latar (*full-bleed editorial scene*), tata letak Bento asimetris, kartu berdimensi, atau kemasan ilustratif kaya detail.
3. **Kemiripan Visual & Kata Kunci Merek (*Visible Trademark* Shutterstock)**: Menggambar ikon yang menyerupai logo aplikasi nyata (seperti tombol *play* di dalam lingkaran berwarna yang identik ikon media player/YouTube, gelembung pesan/kamera/keranjang khas merek OS) atau mencantumkan kata bermerek di metadata (`iOS`, `Android`, `Docker`, `Kubernetes`, `Notion`, `Instagram`, `TikTok`, `ChatGPT`, `Copilot`).
4. **Geometri Primitif Kaku**: Menumpuk persegi panjang dan oval default tanpa kurva Bézier organik, tanpa ketebalan bervariasi, tanpa detail struktural.
5. **Warna Default / Norak**: Memakai warna primer mentah (`#ff0000`, `#0000ff`) atau stroke hitam default `1 pt` di semua objek.
6. **Potongan Palsu (*Fake Cutout*)**: Menutup bagian belakang memakai warna putih latar. Ketika pembeli mengganti background menjadi gelap/berwarna, potongan putih terlihat cacat dan ditolak reviewer.
7. **Efek Raster Terselubung**: Memakai drop shadow, gaussian blur, outer glow, atau transparansi yang saat diekspor ke EPS 9 / Level 2 memicu rasterisasi bitmap.

---

## 2. Protokol Riset Pra-Gambar (Jangan Langsung Menggambar)

### Langkah A: Riset Permintaan Pasar (`search_web`)
Jalankan pencarian web sebelum menentukan topik:
- Cek tanggal sekarang, cari kebutuhan **4–8 minggu ke depan** (musim, hari besar global, kuartal bisnis, kampanye ritel) ATAU niche **evergreen komersial** dengan *buyer intent* tinggi:
  - **UI/SaaS & Fintech Spots**: Ilustrasi editorial modern tentang otomatisasi kerja, analitik energi bersih, keamanan data, pembayaran digital tanpa logo merek nyata.
  - **Packaging, Label & Badges**: Bingkai botani apothecary, lencana kopi spesialti/bakery artisan, segel produk organik, stiker retro modern.
  - **Infographic & Modular Sets**: Set ikon konsisten (9–16 ikon dalam satu grid), elemen diagram alur, komponen infografis yang mudah diedit per grup.
  - **Botanical, Food & Lifestyle Craft**: Ilustrasi bahan kuliner bergaya linocut/risograph/flat editorial, tanaman hias interior, perlengkapan outdoor/camping.
  - **Surface Patterns & Backgrounds**: Pola geometris/botani modern yang selaras untuk tekstil, sampul buku, atau kemasan.
- **Rumus Validasi Topik**:
  - *Siapa pembelinya?* (Agency kemasan? Tim marketing SaaS? Kreator presentasi?)
  - *Bisa dipakai di mana?* (Hero banner web butuh copy space; set ikon butuh jarak rapi antar item; label butuh teks yang mudah diganti atau ornamen seimbang).
  - *Apakah aman IP?* Pastikan nol logo asli, karakter berhak cipta, atau desain produk ikonik bermerek.

### Langkah B: Riset Visual, Studi Referensi Nyata & Penyusunan Cetak Biru (*Blueprint*)
Sebelum memanggil `draw_shape` / `draw_path` atau menulis formula geometri prosedural:
1. **Wajib melihat referensi visual nyata terlebih dahulu**:
   - Gunakan subagent `browser` untuk mencari galeri referensi di internet / microstock nyata (atau bila `browser` tidak tersedia, panggil `image-generator` untuk membuat visual study sheet), lalu **inspeksi file gambarnya dengan `read_file`**.
   - Pelajari anatomi visual, rasio jarak negatif-positif, kurva siluet, dan struktur elemen (misalnya proporsi mesin espresso, bentuk daun eucalyptus asli, sudut screen `45°` & kepadatan titik halftone, atau detail lencana klasik) agar desain tidak lahir dari tebakan rumus semata.
2. Tulis rencana teknis ringkas:
   - **Gaya Visual**: Pilih satu gaya konsisten — misal *Modern Flat Editorial dengan Cel-Shading*, *Clean Monoline Badge Set*, *Mid-Century Geometric*, atau *Botanical Organic Cutout*.
   - **Palet Terkurasi (4–8 warna hex)**:
     - 1 Warna Latar/Kanvas netral atau kontras lembut
     - 2–3 Warna Utama (Base + Shadow yang lebih gelap/dingin + Highlight yang lebih terang/hangat)
     - 1–2 Warna Aksen berenergi tinggi untuk titik fokus (maksimal 10–15% area)
   - **Pembagian Layer**: `Background`, `Midground`, `Hero`, `Shadows_Highlights`, `Foreground_Accents`.

---

## 3. Teknik Konstruksi Profesional di VectorCraft MCP

### A. Kurva Bézier Halus (`draw_path`)
- Gunakan objek anchor dengan handle `in` dan `out` (`[{x, y, in:[ix, iy], out:[ox, oy]}, ...]`) atau SVG `d` dengan `C`/`S`/`Q` alih-alih poligon patah.
- Jaga simetri titik kontrol: pada puncak lengkungan halus, handle `in` dan `out` kolinear dengan jarak ~`0.552 × radius` untuk busur lingkaran mulus.
- Gunakan `closed: true` (atau `Z` pada `d`) untuk **semua** bentuk yang memiliki `fill`.

### B. Pathfinder untuk Potongan & Cel-Shading Nyata (`pathfinder`)
- **Membuat Lubang Nyata**: Buat shape luar + shape lubang, lalu jalankan `pathfinder` `minusFront` (atau `object.compoundPath.make`) agar latar belakang terlihat tembus secara geometris!
- **Membuat Bayangan / Highlight Terklip Rapi**:
  1. Duplikasi siluet objek utama (`object.move {copy: true, dx: 0, dy: 0}` atau buat ulang path identik).
  2. Buat shape pemotong bayangan yang lebih besar di atas sisi yang membelakangi cahaya.
  3. Pilih keduanya, jalankan `pathfinder` `intersect` → hasil potongan bayangan presisi menempel pas di tepi siluet tanpa keluar garis!
  4. Beri warna *shade* solid (15–25% lebih gelap + sedikit geser hue ke arah biru/ungu dingin) dengan `opacity: 100`, `stroke: "none"`.

### C. Tekstur & Kedalaman Tanpa Raster (100% Aman EPS Level 2)
- Hindari total: `blur.*`, `stylize.dropShadow`, `stylize.outerGlow`, serta `opacity < 100`.
- Ganti dengan:
  - **2–3-Tone Cel Shading** + **Rim Light tipis** (kurva lengkung terang di sisi cahaya).
  - **Aksen Geometris Halus**: Garis highlight lengkung (`cap: "round"`), titik kilau berpola, dedaunan/awan berlapis, atau *stepped offset frame*.
  - **Gradien Terkontrol**: Jika memakai gradien linear/radial, pertahankan kontras halus (misal langit senja atau badan silinder) dan wajib periksa hasil render `.eps` setelah konversi untuk memastikan tidak ada banding kasar.

### D. Disiplin Ketebalan Garis & Alignment
- Jika memakai gaya ber-outline (*inked/monoline*): gunakan ketebalan konsisten yang proporsional terhadap sisi terpendek desain (misal `~0.2%` dari `min(W, H)` untuk outline primer dan `~0.1%` untuk detail sekunder) dengan `cap: "round"`, `join: "round"`.
- Untuk ikon, emblem, atau ilustrasi monoline yang akan sering di-resize pembeli, konversi stroke menjadi kurva tertutup lewat `object.path.outlineStroke` setelah revisi visual selesai.

### E. Pipeline Referensi Realistis → `Unlimited-SVG` / VectorCraft Trace (Agar Objek Tidak Kaku)
Ketika membuat barang nyata atau bentuk organik kompleks (mesin kopi vintage, kalkun realistis, satwa liar, tangan, kuliner gourmet, kendaraan, bunga realistis) yang rentan terlihat kaku bila disusun dari elips/kotak mentah:
1. **Prompt Referensi Ramah-Vektor (`image-generator`)**:
   - Wajib minta: *"flat editorial vector illustration style, clean closed shapes, 2-tone cel shading, uniform solid background, NO photographic noise, NO soft blur, NO drop shadow, NO text, NO logos"*.
2. **Konversi via `unlimited_svg_bridge.py`**:
   - Prioritaskan `baidu/Unlimited-SVG` (`vllm` / `hf-space` / `hf-local`) dengan `temperature: 0.4–0.6` untuk ilustrasi artistik atau `0.0–0.2` untuk diagram presisi; atau gunakan fallback offline `vectorcraft-trace` (`colors: 16–28`, `overlapping`, `gradients: false`).
   - Pastikan letterbox abu-abu `2048×2048` terhapus, `<filter>`/`opacity < 1` dibersihkan, dan artboard dirapatkan ke bounding box objek (`artboard.fitToArt`) pada skala `15–24 MP`.

---

## 4. Kriteria Lolos Inspeksi Visual (Loop Revisi)

Saat meninjau `qa/preview_vN.png` dengan `read_file`, wajib tolak dan revisi ulang jika terlihat salah satu dari kondisi ini:
- Siluet hero sulit dikenali saat di-zoom out kecil.
- Ada elemen melayang tanpa sambungan logis atau sudut tajam patah di kurva yang seharusnya mulus.
- Jarak antar item dalam set/grid tidak seragam (`object.align` / `align.distribute*` belum dipakai).
- Teks belum dikonversi ke outline, jarak huruf (*kerning/padding*) sempit, atau terpotong bingkai.
- Warna objek utama tenggelam dalam warna background (kontras nilai terang-gelap lemah).
- Ukuran artboard dan margin pas mengikuti desain (`artboard.fitToArt` untuk objek terisolasi, atau bingkai proporsional untuk banner/poster), tanpa ruang kosong mubazir dan dengan total bounding box artwork yang memenuhi `>= 4 MP` untuk Shutterstock.

---

### F. Standar Konstruksi Halftone, Line-Screen & Manga Screen Tone Autentik

Saat membuat aset *halftone* komersial secara prosedural/geometris di VectorCraft, hindari grid titik terlalu renggang (polkadot mainan) maupun titik yang terlalu besar hingga saling bertumpuk berantakan. Ikuti kaidah stok grafis profesional agar setiap bulatan tetap **bulat utuh, jelas, dan bersih**:
1. **Sudut Lattice Klasik `45°`**: Gunakan kisi rotasi `45°` (`u = x*cos(45°) + y*sin(45°)`, `v = -x*sin(45°) + y*cos(45°)`) — atau *45° staggered grid* sejajar tepi kotak (`step_y = 0.5 * step_x`, baris ganjil bergeser `0.5 * step_x`) agar tepi atas/bawah pita gradasi tetap lurus rata.
2. **Aturan Emas Tanpa Tumpuk (*Zero-Collision Dot Ratio*)**: Pastikan setiap bulatan halftone **jelas terbaca dan tidak saling menabrak**. Atur `r_max <= 0.43 * pitch` (`diameter_maks <= 0.86 * pitch`) sehingga antar-titik di area tergelap sekalipun masih menyisakan ruang napas `>= 14%` dari `pitch` — tidak pernah melebur menjadi gumpalan ulat bergerigi atau tumpang-tindih antarlapisan warna/garis.
3. **Pemotongan Bersih di Tepi Bentuk (*Strict Perimeter Margin*)**: Jangan mengecilkan titik terluar menjadi serpihan mikro di pinggir bola/kotak (`min(r, R - dist)` membuat rim tampak pecah). Sebaliknya, hanya tampilkan pusat titik yang memenuhi `dist_to_edge >= r_max` (atau terpotong rapi di sumbu batas).
4. **Line-Screen / Engraving Waves**: Jaga celah putih di antara pita garis paralel tetap bersih (`half_w_max <= 0.42 * pitch`) agar ritme garis tetap terbaca tajam sebagai *closed polygon ribbons*, bukan blok hitam pekat.
5. **Batas Kepadatan Path EPS**: Seimbangkan *pitch* agar jumlah objek per file berkisar `600–2.200` path vektor bersih (`0.15–3 MB` EPS), tetap ringan dibuka di Illustrator maupun memenuhi syarat `<= 45 MB` Adobe Stock.
