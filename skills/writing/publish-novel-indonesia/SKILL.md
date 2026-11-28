---
name: publish-novel-indonesia
description: Use when packaging, publishing, or promoting a finished Indonesian novel — building print-ready PDF and valid EPUB from markdown chapters, rendering cover art without an image generator, generating Shorts/Reels promo videos from chapter lines with ffmpeg, and publishing to Karyakarsa and Google Play Books Partner Center. Covers EPUB internals, cover-as-code with reportlab, typographic video rendering, platform metadata fields, and copy-paste-ready blurb files.
---

# Publish Novel Indonesia

Alur dari naskah markdown → file jualan → naik ke platform. Teruji pada novel 26 bab / 51.378 kata.

- **Dewan Kritikus Sastra**: Wajib melibatkan tim kritikus internal secara permanen (Bao: analitik, matematis, logis, sarkas; Yan: serius, bedah detail mendalam; Tutu: ceria, kocak, anti-klenik, Xianxia addict pengikut Wang Lin/Han Li/Er Gen) untuk menguliti tiap bab novel cultivation Nusantara sebelum dirilis ke Karyakarsa.

---

## Kapan pakai skill ini

- Naskah fiksi sudah selesai dan perlu dibungkus jadi PDF/EPUB.
- Perlu sampul tapi tidak ada image generator.
- Perlu naik ke Karyakarsa / Google Play Books / platform Indonesia lain.
- Penulis minta "teks yang bisa dicopy" untuk form platform.

---

## Langkah 1: PDF cetak dari markdown

Pakai reportlab di venv terpisah (PEP 668 — jangan install ke system python).

```bash
python -m venv /root/.venv-pdf
/root/.venv-pdf/bin/pip install reportlab pypdf
```

- Halaman **A5** (148×210mm) untuk novel — bukan A4.
- Font body: DejaVu Sans sebagai fallback Verdana. Register manual:

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
```

- Verifikasi hasil dengan pypdf, bukan asumsi:

```python
from pypdf import PdfReader
r = PdfReader(path)
print(len(r.pages))
print(r.pages[len(r.pages)//2].extract_text()[:150])
```

**Pitfall:** jumlah halaman berubah setelah revisi bab. Selalu build ulang dan cek ulang jumlah halaman + kata.

---

## Langkah 2: EPUB yang valid

```bash
/root/.venv-pdf/bin/pip install ebooklib
```

Pola minimal yang terbukti valid:

```python
from ebooklib import epub
book = epub.EpubBook()
book.set_identifier("slug-tahun")
book.set_title("Judul")
book.set_language("id")
book.add_author("Nama Penulis")
book.set_cover("cover.jpg", Path("sampul.jpg").read_bytes())

css = epub.EpubItem(uid="style", file_name="style/main.css",
                    media_type="text/css", content=CSS)
book.add_item(css)

for i, f in enumerate(sorted(base.glob("bab-*.md")), 1):
    c = epub.EpubHtml(title=judul, file_name=f"bab-{i:02d}.xhtml", lang="id")
    c.content = f'<?xml version="1.0" encoding="utf-8"?>\n<html ...><body>{html}</body></html>'
    c.add_item(css)
    book.add_item(c)
    chapters.append(c)

book.toc = tuple(chapters)
book.add_item(epub.EpubNcx())
book.add_item(epub.EpubNav())
book.spine = ["nav"] + chapters
epub.write_epub(str(out), book, {})
```

Konversi markdown minimalis sendiri — jangan pasang parser berat untuk 3 konstruksi:

```python
p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
p = re.sub(r"\*(.+?)\*", r"<em>\1</em>", p)
# "---" → <hr/>
# "# " → h1, "## " → h2
```

### Verifikasi EPUB (wajib, bukan opsional)

```python
import zipfile, re
z = zipfile.ZipFile("out.epub")
print("zip valid:", z.testzip() is None)
print("mimetype pertama:", z.namelist()[0] == "mimetype")   # syarat EPUB
print("bab xhtml:", len([n for n in z.namelist() if re.match(r"EPUB/bab-\d+\.xhtml", n)]))
print("ada cover:", any("cover" in n.lower() for n in z.namelist()))
```

**Pitfall:** `mimetype` harus entri pertama dan tidak dikompresi — ebooklib mengurus ini, tapi verifikasi tetap perlu.

**Pitfall:** verifikasi isi, bukan cuma struktur. Baca satu bab yang baru direvisi dan pastikan perubahan masuk (`"Bu Rohmah" in bab13`).

---

## Langkah 3: Sampul tanpa image generator

Kalau tool `image_gen` tidak tersedia, **gambar pakai reportlab** — hasilnya vektor, tajam di resolusi apa pun, dan tidak butuh API.

Pola: satu halaman A5, semua elemen digambar dengan `c.rect()`, `c.circle()`, `c.drawCentredString()`, `beginPath()`.

Lalu render ke PNG untuk dilihat/dikirim:

```bash
pdftoppm -png -r 300 -singlefile Sampul.pdf sampul.png
```

**Pitfall:** selalu `vision_analyze` hasilnya sebelum menyerahkan. Tiga putaran koreksi di sesi ini semuanya ditemukan lewat cek visual: ring kepotong frame, keris nabrak footer, teks redup tak terbaca, gedung menutupi judul.

**Pitfall:** elemen dekoratif bisa menabrak zona teks. Turunkan puncak tertinggi, kecilkan ring — jangan hapus, karena yang diminta justru gradasinya.

### 3b. Sampul ilustrasi via PIL (raster)

Kalau sampul butuh ilustrasi penuh (gradasi langit berbintang, skyline, riak air, objek menancap di air) — bukan sekadar teks di latar polos — pakai **PIL/Pillow**, bukan reportlab. Render raster, langsung export PNG + JPG tanpa `pdftoppm`.

Prinsipnya sama semua baris digambar manual: gradien lewat loop baris + interpolasi warna, bintang/acakan lewat `random.seed()` supaya hasil deterministik, gedung = persegi + jendela acak, teks = `ImageFont.truetype` + center manual + aksen garis/titik.

```python
img = Image.new("RGB", (W, H), warna)
d = ImageDraw.Draw(img)
# ...gambar...
img.save("sampul.png", optimize=True)
img.save("sampul.jpg", quality=92, optimize=True)
```

**Verifikasi wajib:** `vision_analyze` hasil PNG sebelum menyerahkan — cek teks terbaca, nol overlap, kontras lolos AA, margin samping.

Script siap jalan: `scripts/buat_cover_pil.py` (template konstanta di atas file). Pola desain teruji (Sewa Jiwa → Karsakarya): `references/cover-pil-pattern.md`.

**Pitfall:** 1600px lebar cukup layar/sosmed; cetak 300dpi perlu ekspor ulang 2480px.

### Font display "dark" di Android/Termux

Tersedia di `/system/fonts/`: `Bebas-Regular.ttf`, `NotoSerif-Bold.ttf`. Barlow Semi Condensed Black juga ada. Untuk kesan keras/berat:

- font condensed black, huruf rapat
- emboss hitam 4 arah (offset ±0.28pt di 4 sudut)
- warna menyatu latar tapi tetap kontras (mis. rust `#E07B3C` di latar hijau-hitam)

Jangan pakai putih/krem di latar gelap untuk tagline kecil — 7pt putih tipis paling cepat hilang.

---

## Langkah 4: Teks form platform — file .txt terpisah

Keluhan yang muncul: *"panduan bikin bisa di copy dong text nya"*.

Markdown di chat susah dicopy. Solusinya **dua-duanya**:

1. Tulis tiap field sebagai file `.txt` sendiri di `publish-teks/`:

```
01-judul.txt
02-subjudul.txt
03-deskripsi-karyakarsa.txt
04-deskripsi-playbooks.txt
05-kategori.txt
06-tag.txt
07-harga.txt
08-catatan-pembeli.txt
09-bio-kreator.txt
10-post-pertama.txt
11-metadata-playbooks.txt
```

2. Kirim juga versi **fenced code block** di chat per field — di Telegram tinggal tekan lama → Copy.

**Aturan:** satu field = satu blok kode. Jangan gabung banyak field dalam satu blok besar, pembaca akan menyalin header ikut.

---

## Langkah 5: Shorts / Reels untuk menjaring pembaca

Setelah naskah selesai tapi **belum ada yang tahu naskahnya ada**, aset jualan
berikutnya bukan iklan — tapi potongan konten pendek.

Pipeline: teks → PDF frame (reportlab) → PNG (`pdftoppm`) → mp4 (ffmpeg concat).
Teruji: 6 frame, 16 detik, 1080×1920 @30fps.

```bash
apt-get install -y ffmpeg          # ~100 MB, sekali
/root/.venv-pdf/bin/python scripts/buat_shorts.py contoh
/root/.venv-pdf/bin/python scripts/buat_shorts.py render konten.json
```

**Tiga pitfall yang semuanya LOLOS `ffprobe`** — file valid, isinya rusak:

1. **Font Bebas hanya punya glyph KAPITAL.** Huruf kecil jadi kotak tofu, tanpa
   error apa pun. `if font == "BEBAS": teks = teks.upper()`.
2. **UI Shorts menutupi bawah ~15%.** Label di dasar frame pasti ketutup —
   taruh sebagai kicker menempel di atas blok teks.
3. **Teks 96pt terlalu kecil** di layar HP. Kalibrasi 1,12×, dan susutkan
   otomatis sampai muat 5 baris.

**Verifikasi wajib:** ambil satu frame dengan `ffmpeg -ss`, lalu `vision_analyze`.
Render sukses ≠ hasil benar.

Detail lengkap — alur concat ffmpeg, format JSON frame, empat jenis Shorts dari
bahan yang sudah ada, metrik retensi (bukan views), kenapa Shorts sebelum
TikTok (umur konten + tautan di deskripsi), dan **aturan main kanal** (batas
durasi resmi 3 menit, syarat monetisasi, kewajiban tanda "dibuat untuk anak",
larangan konten berulang, frekuensi 3/minggu yang dihitung dari kapasitas
unggah, jadwal, format judul/deskripsi/tagar, dan kenapa video 1–10 harus nol
jualan) → `references/shorts-video-pipeline.md`.

**Batas jujur:** video 8 menit tanpa gambar bergerak selalu gagal. Aset gambar
yang ada (sampul + kartu) hanya cukup untuk 30 detik. Jangan janjikan YouTube
panjang sebelum ada sumber gambar bergerak.

---

## Karyakarsa & Google Play Books Partner Center

- **Karyakarsa.com:** Target utama novel cultivation Nusantara. Karena proteksi Cloudflare/antibot yang ketat, unggah dilakukan melalui skrip pembantu Playwright (`upload_to_karyakarsa.py`) yang membuka browser lokal untuk login manual dan penyalinan naskah otomatis ke clipboard.
- Wajib sambungkan rekening bank **sebelum** bisa jual.
- Bisa jual PDF + EPUB sekaligus sebagai satu paket.
- Field: judul, subjudul, deskripsi, kategori, tag, harga, catatan pembeli, bio kreator.

---

## Google Play Books Partner Center

- `https://play.google.com/books/partner` → **Get Started**.
- **EPUB lebih baik dari PDF** di sini — reflow, ukuran huruf bisa diubah pembaca.
- Sampul **JPG**, sisi terpanjang ≥1400 px. Konversi dari PNG: `Image.open(png).convert("RGB").save("x.jpg", quality=92)`.
- Wajib: nama penerbit, negara, alamat, **NPWP**, rekening bank. Verifikasi 1–3 hari.
- Metadata: Title, Subtitle, Author, Language=`Indonesian`, Description, BISAC, Publisher, Rights, Price (IDR), DRM.
- Komisi Google 30%. Review 1–5 hari.
- BISAC untuk fiksi spekulatif Indonesia: `FIC028010` (Science Fiction / Apocalyptic & Post-Apocalyptic).

---

## Strategi rilis

**Jangan rilis dua platform di hari yang sama.**

1. **Minggu 1** — platform lokal (Karyakarsa) saja. Taruh **3 bab pertama gratis** sebagai pintu masuk, jual sisanya sebagai paket selesai.
2. **Minggu 2–4** — kumpulkan 5–10 ulasan **jujur** (jangan minta yang bagus).
3. **Bulan 2** — masuk Google Play Books dengan ulasan sebagai bukti sosial.
4. **Bulan 3** — pertimbangkan ISBN untuk toko fisik.

**Yang tidak disarankan untuk novel sastra-spekulatif 50k kata:** Wattpad (pembaca cari romance remaja + chapter cepat), Webnovel/GoodNovel (kontrak eksklusif, selera cultivation xianxia), Amazon KDP (pasar Indonesia kecil).

---

## Yang TIDAK bisa diotomatiskan

Pendaftaran akun platform **wajib atas nama penulis** — verifikasi email, rekening bank, NPWP. Jangan pernah daftar pakai akun agent. Uang penjualan dan pajak harus jatuh ke nama yang benar.

Yang agent lakukan: siapkan semua file + teks, penulis tinggal tempel.

---

## Checklist sebelum serah terima

- [ ] PDF A5 di-build ulang setelah revisi terakhir
- [ ] Jumlah halaman & kata dicatat ulang
- [ ] EPUB lolos cek zip + mimetype + jumlah bab + cover
- [ ] Satu bab yang direvisi dicek isinya benar-benar masuk
- [ ] Sampul JPG ≥1400px untuk Play Books
- [ ] `publish-teks/*.txt` lengkap
- [ ] Versi fenced code block disertakan di chat

---

## Script siap pakai

`scripts/buat_epub.py` — build EPUB + verifikasi otomatis (zip, mimetype entri pertama, jumlah bab, cover, nav) dalam satu jalan. Ubah konstanta di atas file (`BASE`, `JUDUL`, `PENULIS`, `SAMPUL`), lalu:

```bash
/root/.venv-pdf/bin/python scripts/buat_epub.py
```

Assert-nya sengaja gagal berisik kalau ada yang tidak beres — jangan diganti jadi `print`.

`scripts/buat_shorts.py` — teks → frame PNG → mp4 9:16 siap unggah. Tanpa TTS, tanpa image generator. Ubah `CONTOH` di bawah file atau kirim JSON lewat `render`. Sudah memuat ketiga pitfall di atas (uppercase Bebas, kicker label, skala teks 1,12×).

```bash
/root/.venv-pdf/bin/python scripts/buat_shorts.py contoh
/root/.venv-pdf/bin/python scripts/buat_shorts.py render konten.json
```

---

## Skill terkait

- `revisi-naskah-fiksi` — resep merevisi bab setelah review, sebelum masuk tahap publish.
- `gaya-penulis-indonesia` — kalau naskah perlu dinilai gayanya dulu.
- [references/shorts-video-pipeline.md](references/shorts-video-pipeline.md) — Pipeline video pendek lengkap: concat ffmpeg, format JSON frame, empat jenis Shorts, metrik retensi, batas jujur soal YouTube panjang, aturan main kanal resmi (durasi, monetisasi, larangan konten berulang), dan frekuensi/jadwal/judul/tagar/disiplin tautan.
