# Sewa Jiwa — versi humanized

Hasil `novel-humanizer` atas `../bab-01.md .. bab-26.md` (26 bab; `bab1.md` versi lama diabaikan sesuai instruksi).
File asli di `../` **tidak disentuh** (verified via md5 + mtime).

## Yang dihapus (tells AI, §8 skill)
- **193 em-dash** di body teks → koma, sesuai gaya pepat/telegraphic.
  - `' — '` (spaced) → `', '`
  - `'—'` glued antar-kata (`Nara—rebana`) → `', '`
  - KEEPER (tidak dihapus, fungsi stylistic): em-dash pemutus dialog di akhir kutipan
    (`"aku bisa—"`), 9 tempat; dan separator judul `# BAB N — Judul`.
- **bab-02**: 3 baris AI-flash yang putus continuity tanpa fungsi plot:
  - `Raka tidak lari.` (kontradiksi dengan baris berikutnya)
  - `Tersesat di antara dua pemburu.` (closer repetitif, §25)
  - `Di luar, angin berhembus membawa bau laut dan ancaman.` (filler atmosferik generik, §2)
- **bab-06**: artifact `** **` (line 85, §17).
- **bab-14**: `"Pak, ini saya yang,—"` → `"Pak, ini saya yang—"` (restored clean cut).
- **bab-24**: `something` (residu EN/chatbot) → `sesuatu`.

## Yang dijaga (per instruksi)
- Plot, nama (Raka, Nara, Warden Senja, Mbah Wiji, Bu Tuti, Bu Rohmah, Mbak Ros,
  Pak Sukri, Si Telinga, Bang Jek, Pak Sobri, Bu Somad, Koh An, Surti, dst.),
  dialog inti, angka (tiga meter, dua belas nama, empat ratus ribu, tiga bulan,
  2119, 2087, dst.), aturan dunia (getaran, batas sentuhan, harga emosi,
  klenik fungsional), detail lokal gritty (los ikan, kampung panggung,
  Pasar Gembong, Sunda Kelapa, Muara Baru, Petamburan, Tanah Abang).
- Style pepat/telegraphic: kalimat pendek, fragment, list ritmis,
  meta-closer `Aku baru tahu artinya bertahun-tahun kemudian` (pengulangan
  deliberate narator, bukan tell).

## Verifikasi (aimeter-id.py, 26 file)
- `em-dash/1k` drop dari baseline ~7–9 → 0.0–2.2 (dominan 0.5).
- Layout CV 0.56–0.95 (in-band fiksi manusia untuk ID pepat).
- Residu tells (regex skill, sebagian false-positive pada teks pepat):
  - `triad_dipaksakan`: list ritmis 3-item yang memang gaya novel ini → kept.
  - `pasif_berlebihan`: hit regex `dipakai|ditutup|dibuka` — mayoritas
    konteks valid (kata kerja pasif Indonesia umum, bukan tell AI).
  - `bantah_tanpa_langganan`: `aku tidak sedang takut` / `aku tidak sedang
    berpikir` — klaim naratif sah, bukan pembelaan klaim yang tidak ada.
  - `runup_staged`, `ungkapan_dalam`, `bukan_x_tapi_y`: hit regex longgar;
    konteksnya bukan run-up/ungkapan-dalam AI.
- Nama & istilah kunci: count per-bab identik orig vs humanized
  (except bab-02: `Raka` 26→25, karena baris `Raka tidak lari.` dihapus).
- Word delta per-bab: -15 … +13 (±2%), tanpa perubahan plot.

## Cara pakai
```
# diff per-bab (orig vs humanized)
diff /root/novel/naskah/sewa-jiwa/bab-02.md /root/novel/naskah/sewa-jiwa/humanized/bab-02.md

# ukur ulang meter
python3 /root/.hermes/profiles/xendeep/skills/novel-publishing/novel-humanizer/scripts/aimeter-id.py \
  /root/novel/naskah/sewa-jiwa/humanized/bab-02.md
```

## Pipeline selanjutnya
1. Review Bao/Yan/Tutu pada versi humanized (bukan versi orig).
2. Jika ada tell yang memang ingin dihapus di luar daftar ini, patch
   langsung di `humanized/bab-NN.md` (jangan di `../`).
3. Publish versi final dari `humanized/`.
