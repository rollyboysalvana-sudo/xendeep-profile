# Divisi Publisher Naskah — Kepala Divisi + Tiga Staf

Sesi 2026‑11‑26. User mengubah tiga persona review yang tadinya disintesis manual menjadi **divisi tetap**: "jadikan mereka divisi publisher", lalu "biarkan xiao chen dan timnya bergerak dan berkembang" dan "zork lebih hal baru". Ini resepnya.

## Struktur

```
        USER
          |
     [  ZORK  ]  alat & pengawasan — BUKAN atasan
          |
    [ XIAOCHEN ]  KEPALA DIVISI (profil penulis / webtovel)
      /   |   \
   [Yan] [Bao] [Tutu]
   audit kreatif pasar
```

- **Kepala divisi = profil penulis** (di sini `webtovel`). Dia menulis naskah *dan* memutuskan.
- **Tiga staf = profil persona** (`yan`, `bao`, `tutu`).
- **Driver utama (default profile) keluar dari rantai komando.** Kalau perlu sesuatu, bicara ke kepala divisi — jangan menyuruh staf.

Struktur lengkap ditulis ke `novel/DIVISI-PUBLISHER.md` supaya kepalanya bisa membacanya sendiri di setiap sesi. Tanpa file itu, kepala divisi tidak tahu dia kepala.

## Aturan divisi (tulis di file, bukan cuma di prompt)

1. **Kepala divisi yang memutuskan.** Staf mengusulkan, kepala memilih. Kalau menolak, tulis alasannya — jangan diam-diam tidak dipakai.
2. **Staf tidak menulis naskah.** Yan audit, Bao usul, Tutu nilai. Prosa ditulis kepala. Kalau staf menulis prosa, suaranya tabrakan.
3. **Wilayah tegas.** Yan tidak menilai pasar. Tutu tidak mengaudit logika. Bao tidak memutuskan mutu akhir. Keluar wilayah = usulan diabaikan.
4. **Hasil staf harus bisa dipakai.** Bukan "ini lemah" tapi "ini lemah, ganti begini". Bukan "ide bagus" tapi "ide ini, di adegan ini, begini caranya".
5. **Bertengkar boleh, tapi mendarat.** Kepala memutuskan; keputusan dicatat beserta alasannya.
6. **Satu mulut.** Staf tidak bicara langsung ke user; semuanya lewat kepala divisi.
7. **Driver di luar komando.** Alat, pencatatan, pengawasan saja.
8. **Semua kerja dicatat** supaya user bisa mengawasi tanpa bertanya.

## Alur kerja

Naskah baru — **audit sebelum menulis, bukan sesudah**:

```
User beri arah
  -> kepala susun konsep + outline
  -> Yan audit logika (SEBELUM bab 1 ditulis)
  -> Bao perkaya mekanik & dunia
  -> kepala tulis bab
  -> Tutu nilai daya tarik
  -> Yan periksa konsistensi antar bab
  -> kepala putuskan revisi
  -> kepala lapor ke user
```

Memperbaiki logika setelah 10 bab ditulis jauh lebih mahal daripada sebelum bab 1. Ini alasan urutannya audit-dulu.

Revisi: Tutu temukan bab lemah → kepala putuskan → Yan cek revisi tidak merusak konsistensi → kepala revisi → Tutu nilai ulang.

Rilis: kepala pastikan selesai → Tutu nilai kelayakan jual → Yan cek tidak ada janji ke pembaca yang dilanggar → Bao usul sudut promosi → kepala siapkan berkas → user unggah sendiri.

## Resep brief per staf

Tiap brief **wajib** memuat: berkas yang dibaca (jalur persis + ukuran), tugas, yang TIDAK boleh dikerjakan, format keluaran, tempat menulis hasil, dan perintah `katalog_skill.py catat` di akhir supaya profil itu mencatat progresnya sendiri.

Yang membuat hasilnya berguna — bukan tiga esai pujian:

- **Yan** → "cari LUBANG LOGIKA dan ATURAN YANG BERTABRAKAN. Bukan pujian." Beri daftar uji spesifik dari konsep (aturan X vs bab Y). Minta format: lubang / aturan bertabrakan / pertanyaan belum dijawab / yang sudah kuat (singkat) / 3 perbaikan mendesak. **Wajib: "jangan cuma bilang ini lemah tanpa usul."**
- **Tutu** → paksa dua rubrik kalau dia pernah mengaku "nilai pakai metrik web novel doang": Rubrik A pembaca web novel, Rubrik B pembaca sastra lambat. Minta skor 1–10 per kriteria **dan versi perbaikannya** untuk tiap skor di bawah 7 ("kalau kalimatnya kurang, tulis kalimatnya"). Ini yang membuat dia tidak cuma mengkritik dari kursi penonton.
- **Bao** → minta hal-hal yang bisa jadi lebih kaya tapi belum dipakai, dalam bentuk **adegan spesifik**, bukan abstrak. Tutup dengan "SATU IDE BESAR: jangan aman — usulkan yang paling berani", plus minta versi turun satu tingkat kalau idenya terlalu jauh.

## Resep brief ke kepala divisi

Setelah tiga laporan masuk, panggil kepala dengan tugas **memutuskan, bukan menulis dulu**:

1. Baca ketiga laporan + konsep + outline.
2. Untuk tiap temuan: DIPAKAI / DITOLAK / DITUNDA, dengan alasan.
3. Ajukan 4–5 pertanyaan keputusan yang benar-benar menentukan (aturan yang saling meniadakan, aturan yang dilanggar bab, ide besar berani atau tidak, target pembaca).
4. Tulis `KEPUTUSAN-KEPALA.md`: tabel Temuan × Staf × Keputusan × Alasan × Dampak-bab, bagian ATURAN YANG DIREVISI, bagian TARGET PEMBACA, bagian **YANG DITOLAK** (jangan diam-diam dibuang).
5. Baru revisi bab sesuai keputusannya.
6. Catat progres skill-nya sendiri lewat `katalog_skill.py catat`.
7. **Lapor ke user, bukan ke driver.**

## Pitfall

- **Jangan sintesis sendiri kalau sudah ada kepala divisi.** Itu mengambil alih pekerjaannya dan membuat struktur jadi hiasan. Kalau kepala divisi mengerjakan semuanya sendiri dan staf cuma dekorasi, divisinya tidak ada gunanya — sebut itu terus terang.
- **Tiga staf jalan paralel, kepala jalan sesudahnya.** Ketiganya membaca berkas yang sama, jadi aman paralel; kepala butuh hasil ketiganya. Jangan jalankan kepala bersamaan.
- **Staf yang mengaku kelemahan diri adalah kesempatan menguji perbaikannya.** Tutu bilang kelemahannya "nilai pakai metrik web novel doang, naskah lambat-dalam nggak punya bahasa penilaian" — brief berikutnya harus memaksa dia membuat rubrik kedua, bukan rubrik yang sama dengan nama baru.
- **Hasil staf bisa lebih berani dari yang kamu duga.** Bao mengusulkan narasi yang kehilangan kalimat di bab akhir sebagai pengganti penjelasan. Jangan saring ide besar sebelum kepala divisi melihatnya; penyaringan itu tugas kepala.
- **Laporan kepala divisi bukan laporanmu.** Setelah diserahkan, driver tidak merangkum ulang dengan kata-katanya sendiri — user membaca versi kepalanya.
- 3 profil × ~3 menit = ~10 menit dinding waktu kalau paralel. Cek `wc -l` tiap `/tmp/<staf>.md`, jangan tunggu stdout.

## Bagaimana kepala divisi yang bagus bersikap (bukti sesi 2026‑11‑26)

Xiaochen menghasilkan `KEPUTUSAN-KEPALA.md` 44 KB. Empat sikap yang membuatnya bernilai — jadikan tolok ukur, bukan harapan:

1. **Menolak usul yang benar tapi dengan cara yang salah.** Yan benar bahwa aturan 2 dan 4 saling meniadakan; Xiaochen menolak *solusi* Yan ("bayar dua kali") dengan alasan pembaca: *"itu bikin pembaca ngitung, bukan ngerasa"* — lalu mengambil versi lain (ingatan cair 24 jam balik ke pemiliknya) yang lebih pahit secara emosi.
2. **Memilih target pembaca secara sadar, bukan mengejar skor.** Tutu memberi 4,9 di rubrik web novel dan 6,7 di rubrik sastra lambat. Xiaochen **tidak** mengejar 4,9: *"Skor 4,9 itu bukan cacat yang dikejar — itu konsekuensi. Yang kuperbaiki cuma pintu masuknya."* Ini keputusan yang paling menentukan seluruh strategi jual, dan hanya kepala divisi yang boleh mengambilnya.
3. **Menegur staf tanpa drama.** *"Tutu nyuruh aku milih terus di rekomendasi kelima dia sendiri milih buat aku — tanpa nyebut ongkosnya."* Kepala yang baik menyebut celah penalaran staf, bukan cuma hasilnya.
4. **Menurunkan ide besar satu tingkat, bukan menolak atau menelan.** Ide Bao (kalimat hilang dari halaman) ditolak karena *"pembaca bakal ngira editornya kecolongan"*; versi turunannya — kata **"aku"** hilang satu per bab di bab 8–10 — diterima dengan alasan terukur: *"Efek 70%, risiko 10%."*

Dan yang paling penting: **kepala divisi menulis checklist verifikasinya sendiri**, lalu checklist itu dijalankan oleh mesin, bukan diklaim.

```
- [ ] panjang 1800-2200 kata
- [ ] "slot kosong" tidak muncul
- [ ] angka 45 tidak bisa dihitung dari bab 1
- [ ] "aku" tepat 1x, di dalam mulut orang lain
- [ ] narasi mayoritas "dia"
```

Verifikasi jangan dipercaya dari laporan kepala — jalankan. Sesi ini 8/8 lolos. Catatan: grep `-w "aku"` **case-sensitive** dan melaporkan 0 padahal ada 1 ("Aku cuma jual kuenya") — pakai `grep -i` atau `re.findall(r"\baku\b", t, re.I)` sebelum menyimpulkan checklist gagal.

## Menyerahkan pertanyaan terbuka ke user

Kepala divisi yang baik menutup laporannya dengan satu pertanyaan yang **butuh keputusan user sekarang**, bukan ringkasan. Sesi ini:

> *"Aturan 1 (persetujuan) itu rem moral Reza, dan di bab 4 nanti dia melanggarnya buat pertama kali — cuma karena Ayah. Itu bukan lubang, itu tema. Kalau nanti kamu ngerasa bab 4 terlalu berat, bilang sekarang sebelum aku nulis."*

Itu tanda divisi berfungsi: kepala tahu batas kewenangannya dan berhenti di situ.
