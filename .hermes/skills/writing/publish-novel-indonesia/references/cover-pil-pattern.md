# Pola Sampul PIL — Sewa Jiwa (Karsakarya)

Rekaman desain sampul yang dibangun lewat `scripts/buat_cover_pil.py`, tanpa image generator.

## Komposisi vertikal
- **0–45%**: langit malam, gradien teal gelap (SKY_TOP #04141a → SKY_BOT #0b2a32), taburan 520 bintang (putih/krem/biru pucat/sedikit kemerahan), blur glow di kanan atas (gedung terbakar).
- **45–46%**: garis horizon.
- **46–61%**: air, gradien teal, streak refleksi gedung (vertikal samar), garis riak horizontal acak, titik-titik.
- **61–100%**: panel hitam pekat, semua teks di sini (latar polos, kontras tinggi).

## Elemen pusat
- Bilah vertikal (pedang/jarum/linggis) menancap di air di tengah kanvas, ujung bawah gagang.
- Riak konsentris di sekeliling dasar bilah (9 elips, warna selang selang).
- Satu blok gedung di belakang berwarna kemerahan gelap (redup, seperti terbakar).

## Skyline
- 13 gedung, lebar dan tinggi bervariasi, siluet hitam/maroon.
- Jendela sebagai blok 6×8 px, warna biru/krem/oranye/merah, 42% terang, 30% redup.

## Teks (atas → bawah, semua center)
1. `SEWA` / `JIWA` — DejaVuSerif-Bold 148pt, krem, tracking 26px, dua baris.
2. Divider: garis horizontal oranye + titik oranye di tengah.
3. `Jakarta, 2119` — DejaVuSans 44pt, krem, tracking 6px.
4. `esensi spiritual menggantikan mesiu` — DejaVuSans 36pt, abu-biru.
5. `"aku tidak pernah suka menyentuh orang"` — DejaVuSans 34pt, abu, kutip lengkung.
6. Divider lagi (lebih sempit).
7. `DUNIA DENGAN DAN TANPA KATA` — DejaVuSans-Bold 46pt, oranye, tracking 3px.

## Verifikasi (wajib)
- `vision_analyze` PNG sebelum serah.
- Cek: teks terbaca, nol overlap, kontras lolos AA, margin samping ≥140px.
- Ekor descender `J` nyaris menyentuh garis oranye — waspada kalau font/ukuran diubah.

## Output
- PNG 1600×2263 (rasio 1:1.41, cukup layar/sosmed).
- JPG quality 92 (untuk Play Books, sisi terpanjang ≥1400px — lolos).
- Untuk cetak 300dpi: ekspor ulang 2480px lebar.

## Font
- DejaVuSans, DejaVuSans-Bold, DejaVuSerif-Bold di `/usr/share/fonts/truetype/dejavu/`.
- Bebas-Regular di `/system/fonts/` hanya kapital — huruf kecil = tofu.