# Shorts / Reels dari naskah — tanpa TTS, tanpa image generator

Pipeline: teks → PDF frame (reportlab) → PNG (`pdftoppm`) → mp4 (ffmpeg concat).
Teruji: 6 frame, 16 detik, 1080×1920 @30fps, 0.1 MB.

Skrip: `/root/buat_shorts.py` · keluaran: `/root/konten/shorts/<slug>/<slug>.mp4`

---

## Kenapa tipografi, bukan gambar

Shorts ditonton tanpa suara lebih sering daripada dengan suara, dan tipografi
konsisten mengalahkan gambar AI yang tidak nyambung antar-frame. Latar solid +
satu warna aksen + huruf condensed = cukup untuk menjaring, dan jujur (tidak
berpura-pura jadi film pendek).

Yang membuat Shorts ini punya alasan ditonton **bukan efeknya, tapi kalimatnya**.
Kalimatnya sudah ada di naskah.

---

## Alur render

```python
# 1 frame = 1 PDF 1 halaman berukuran 1080x1920 pt
c = canvas.Canvas(path, pagesize=(1080, 1920))
c.setFillColor(HexColor(cfg["latar"])); c.rect(0, 0, 1080, 1920, stroke=0, fill=1)
# ... teks ...
c.showPage(); c.save()

# PDF -> PNG (72 dpi = 1 pt = 1 px, jadi kanvas 1080x1920 pt = 1080x1920 px)
subprocess.run(["pdftoppm", "-png", "-r", "72", "-singlefile", pdf, png_stem])
```

Lalu concat list untuk ffmpeg:

```
file '/abs/path/f001.png'
duration 2
file '/abs/path/f002.png'
duration 3
file '/abs/path/f006.png'      # frame terakhir diulang, kalau tidak durasinya hilang
```

```bash
ffmpeg -y -f concat -safe 0 -i daftar.txt \
  -vf "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" \
  -c:v libx264 -preset medium -crf 20 -movflags +faststart out.mp4
```

`-safe 0` wajib kalau path absolut. `format=yuv420p` wajib untuk pemutar HP.

---

## PITFALL 1 — Font Bebas hanya punya glyph KAPITAL

Huruf kecil dirender jadi **kotak tofu**. Gejala: teks terlihat sebagai deretan
kotak, dan `vision_analyze` menyebutnya "tofu glyph". Tidak ada error di log —
render sukses, PDF valid, PNG jadi. Hanya isinya rusak.

```python
if font == "BEBAS":
    teks = teks.upper()
```

`NotoSerif-Bold` punya kapital + huruf kecil, jadi jangan uppercase yang itu.

**Cara mendeteksi lebih awal tanpa mata:** render dua baris — satu lowercase,
satu UPPERCASE — dengan font yang dicurigai, lalu bandingkan. Kalau hanya baris
kapital yang terbaca, fontnya kapital-only.

---

## PITFALL 2 — Zona UI YouTube Shorts

UI Shorts menutupi **bawah ~15%** (caption, judul channel, tombol like/komentar)
dan **kanan ~10%**. Label yang ditaruh di 80% tinggi layar pasti tertutup.

Yang bekerja: taruh label sebagai **kicker menempel di atas blok teks utama**,
bukan di dasar frame.

```python
puncak = H/2 + total/2 + 50
c.line(W/2 - 60, puncak, W/2 + 60, puncak)          # garis aksen
c.drawCentredString(W/2, puncak + 14, label.upper()) # label rapat di atas garis
```

---

## PITFALL 3 — Hirarki retak kalau label jauh dari teks

Versi pertama menaruh label 350 px di bawah teks utama → terbaca sebagai dua
kluster terpisah tanpa penghubung visual. Kritik visual menyebutnya
"komposisi retak".

Yang benar: label + garis + judul sebagai satu blok, rasio ukuran ±1:2,2,
lalu seluruh blok di tengah vertikal. Ruang kosong atas-bawah dibiarkan —
di Shorts whitespace bukan masalah, teks kecil di tengah frame yang masalah.

---

## PITFALL 4 — Teks terlalu kecil untuk layar HP

Ukuran awal 96 pt pada kanvas 1080×1920 hanya ±5% tinggi frame. Setelah kritik
visual ("teks terasa kecil, kurang hero"), skala dinaikkan 1,12×. Kalau ragu,
mulai dari 110 dan susutkan otomatis sampai muat dalam 5 baris:

```python
while ukuran > 40:
    baris = pecah_baris(c, teks, font, ukuran, W - 180)
    if len(baris) <= 5: break
    ukuran -= 6
```

---

## Verifikasi wajib (3 lapis, jangan skip)

```bash
ffprobe -v error -show_entries format=duration,size:stream=width,height,codec_name \
  -of default=noprint_wrappers=1 out.mp4
# harapan: h264, 1080x1920, duration > 0

ffmpeg -y -loglevel error -ss 8 -i out.mp4 -frames:v 1 /tmp/cek.png
```
Lalu `vision_analyze` frame itu. **Render sukses ≠ hasil benar** — ketiga
pitfall di atas semuanya lolos `ffprobe`.

Cek juga kata "aku" pada frame yang diambil dari kalimat narasi: kalau naskahnya
memakai POV "dia", seluruh teks Shorts harus "dia" juga.

---

## Format JSON konten

```json
{
  "slug": "sewa-jiwa-01",
  "label_bawah": "Sewa Jiwa",
  "latar": "#0E1F22",
  "aksen": "#E07B3C",
  "frames": [
    {"teks": "aku tidak pernah", "detik": 2, "ukuran": 110},
    {"teks": "suka menyentuh orang", "detik": 3, "ukuran": 110},
    {"teks": "berhenti", "detik": 4, "ukuran": 130}
  ]
}
```

Proporsi yang bekerja: 16–25 detik total, 2–4 detik per frame, satu gagasan per
frame, frame terakhir paling pendek teksnya (kata kunci).

---

## Empat jenis Shorts dari bahan yang sudah ada

| Jenis | Bahan | Bentuk |
|---|---|---|
| **Satu Kalimat** | kalimat terkuat per bab | 3–5 frame, judul muncul di akhir |
| **Dua Dunia** | sampul yang sudah ada | kartu terbelah, teks bergerak kiri→kanan |
| **Angka** | statistik naskah (bab, kata, revisi) | angka besar, kalimat terakhir = alasan tonton ulang |
| **Sebelum/Sesudah** | dua versi satu bab | kalimat versi lama vs baru — hanya penulis yang punya ini |

Bahan 26 bab × 2–3 kalimat = 30–40 Shorts tanpa menulis apa pun baru.

---

## Ukur keberhasilan dari retensi, bukan views

| Metrik | Target | Artinya kalau gagal |
|---|---|---|
| Rata-rata durasi tonton | >50% | teksnya tidak menahan |
| Swipe-away 3 detik pertama | <40% | hook tidak bekerja |
| Klik ke deskripsi | 1–3% | tidak ada yang mau lebih |

Rata-rata tonton **di bawah 30% → hentikan produksi**. Problemnya di format,
bukan di jumlah konten.

---

## Kenapa Shorts dulu, bukan TikTok

Umur konten. TikTok bagus mati 3–7 hari; Shorts masih ditemukan enam bulan
kemudian lewat pencarian. Dan penonton Shorts bisa lanjut ke deskripsi berisi
tautan — di TikTok mereka keluar dan lupa.

Shorts = **pintu masuk**, bukan tujuan akhir. Tiap Shorts wajib punya judul
karya + arahan ke buku, atau ia jadi konsumsi sekali pakai.

---

## Batas jujur

Video dengan gambar statis + teks bergerak bukan konten bagus. Itu cukup untuk
menjaring, dan itu jujur. Jangan janjikan YouTube panjang: video 8 menit tanpa
gambar bergerak selalu gagal, dan aset gambar yang ada (sampul + kartu) hanya
cukup untuk 30 detik.

---

## Penjadwalan, frekuensi, dan aturan main kanal

Semua angka di bawah bersumber dari halaman bantuan resmi YouTube yang dibuka
langsung, atau dari perhitungan kapasitas. Yang tidak bisa dipastikan ditandai
**belum pasti** — jangan diubah jadi seolah fakta.

### Aturan resmi yang mudah dilanggar tanpa sadar

| Hal | Nilai | Sumber |
|---|---|---|
| Durasi maksimum Shorts | **3 menit** (sejak Okt 2024; sebelumnya 60 dtk) | support.google.com/youtube — Shorts |
| Monetisasi iklan penuh | 1.000 sub + 4.000 jam tonton **atau** 10 juta tayangan Shorts / 90 hari | YPP requirements |
| Fan funding | 500 sub + 3 upload publik / 90 hari + 3.000 jam **atau** 3 juta tayangan Shorts | YPP requirements |
| Tanda "dibuat untuk anak" | **wajib** di setiap video | support.google.com/youtube/answer/9528076 |
| Konten berulang tanpa nilai tambah | dilarang | YouTube Spam Policies |

**Yang paling relevan untuk pipeline ini:** larangan *"konten berulang tanpa
nilai tambah"*. Dua puluh Shorts yang cuma mengganti kalimat dengan template
identik **persis** yang dilarang — variasi format bukan hiasan, itu syarat.

**Monetisasi bukan tujuan.** 10 juta tayangan Shorts / 90 hari = ~111 ribu
tayangan/hari. Untuk novel, jalur uangnya penjualan buku, bukan AdSense.

### Frekuensi — hitung dari kapasitas, jangan kutip artikel

Waktu per video: pilih kalimat 10 mnt, susun frame 5 mnt, tulis caption 10 mnt,
render 1 mnt, **unggah + metadata 10–15 mnt**. Total ~45 mnt, dan yang paling
mahal adalah unggah karena hanya manusia yang bisa.

**Rekomendasi: 3 video/minggu** (2,25 jam/minggu). Alasannya bukan selera:
10 video untuk garis dasar = 3,5 minggu; 7/minggu memicu risiko "konten
berulang"; dan jadwal yang tidak bisa dipegang lebih buruk daripada jadwal
jarang yang konsisten.

**Kelewat satu hari:** lewati, jangan dikejar. **Kelewat 2 minggu:** hentikan
produksi sampai ada waktu lagi.

### Jam unggah — jangan karang

YouTube **tidak** mengumumkan jam terbaik untuk Shorts, dan Shorts disebar
lewat feed bukan notifikasi, jadi jam unggah kurang berpengaruh dibanding video
panjang. Klaim "jam terbaik 18:00" adalah generalisasi dari kanal besar.

Yang bisa dipastikan: pilih jam yang **bisa konsisten**, catat di tabel ukur,
uji sendiri setelah 10 video.

### Aturan kanal

- **Nama kanal** = nama penulis atau nama dunia, jangan judul satu buku —
  kanal bernama satu judul tidak bisa dipakai untuk buku berikutnya.
- **Judul** = `[kalimat kuat] | [nama buku]`, maks 60 karakter, tanpa kapital
  semua, tanpa emoji.
- **Tagar** maksimal 3: `#sewajiwa #fiksiindonesia #novelindonesia`.
  Haram: `#fyp` `#viral` (tidak berpengaruh di YouTube, cuma terlihat murah),
  `#shorts` (tidak perlu), tagar yang tidak nyambung isi (= spam).
- **Judul karya maksimal 2× per video** (kicker di frame + judul YouTube).
  Lebih dari itu video terasa iklan, bukan cerita.
- **Video 1–10: nol jualan, nol tautan beli.** Sepuluh video pertama ada untuk
  mengumpulkan data; kalau video pertama sudah jualan, tidak ada yang bertahan
  dan yang didapat cuma "tidak ada yang tertarik" tanpa tahu kenapa.
- **Komentar negatif:** kritik teknis dibalas, tidak suka cerita didiamkan,
  serangan pribadi dihapus, pertanyaan sungguh-sungguh dibalas semua.
- **Haram:** minta like/subscribe di detik pertama, huruf kapital semua,
  clickbait menyesatkan, beli tayangan/subscriber, musik tanpa lisensi
  (Content ID — tiga sanksi = akun mati).

### Urutan yang benar untuk tautan jualan

Rilis bukunya dulu (Karyakarsa / Play Books), **baru** taruh tautan di Shorts.
Kalau dibalik: orang klik, tidak ada tempat beli, dan mereka tidak kembali.

