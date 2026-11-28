# Audit Lintas-Bab — Contoh Output Nyata

Sesi 2026‑11‑25, novel *Pembebas Abadi*, bab 1–10 (~8.500 kata). User minta "baca bersama sekarang, dan berikan masukan buat revisinya". Semua 10 file dibaca berurutan dulu, baru satu daftar prioritas dikeluarkan.

Format ini yang diterima user. Pakai sebagai template untuk audit Langkah 8.

## Struktur jawaban

1. **Kritis (harus dibenerin)** — lubang yang bikin cerita logis rusak.
2. **Struktural** — bab yang tidak punya gesekan, tokoh yang jadi alat plot.
3. **Karakter & voice** — siapa yang tidak bisa dibedakan dari siapa.
4. **Bahasa** — tic, repetisi, typo.
5. **Rekomendasi urutan revisi** — 7 langkah bernomor, urut dampak.
6. Satu pertanyaan keputusan di akhir: "eksekusi sekarang, atau bahas satu-satu?"

Setiap item = nama bab + kutipan. Tanpa kutipan, item dianggap tidak berguna.

## Contoh isi (ringkas)

**Kritis**
1. **Bab 7 bohong soal Nara.** bab 7: Rukmi bilang Nara adiknya, dibebaskan 300 tahun lalu. bab 10: Sira mengukir Nara dan menyebutnya "adikku". Pilih satu pemilik.
2. **Aritmatika umur tidak konsisten.** 2.200 tahun, 1 tahun/rilisan, seribu rilisan = 1.000+ tahun hilang. Sisa 1.200 tahun dari mana? Angka berubah 46 → 3 → 0 → 7 → 4 tanpa rumus. Fix: satu rumus di `konsep/<judul>.md`.
3. **Aturan keterlambatan muncul dari mana.** Bab 2 & 3 Pencatat menurunkan angka karena "berjalan ke pelabuhan, bukan ke alamat". Aturan ini tidak pernah disiapkan. Terasa wasit mengarang.

**Struktural**
4. Pencatat = deus ex machina. Muncul, bagi aturan, buka pintu (bab 4), hilang; bab 8 "tidak punya akses"; bab 10 cuma tertawa. Tidak punya nama, tubuh, motif.
5. Utang Sukma (3 jiwa, bab 5) tidak pernah ditagih sepanjang bab 7–10.
6. Bab 6 lompatan waktu 11 bulan jadi ringkasan; satu-satunya tempat Sira berubah, adegannya tidak ada.
7. Bab 8–10 tipis (587/637/698 kata). Rak ditemukan (9) → diisi penuh (10) tanpa gesekan.

**Karakter & voice**
8. Sira tidak punya keinginan — motivasi 10 bab cuma "tidak mau jadi rak" (menghindari, bukan mengejar). Pembaca tidak punya alasan peduli.
9. Rukmi masuk bab 7, langsung jadi sahabat; kasih buku 300 tahun tanpa syarat di bab 10. Nol negosiasi.
10. Widara / Arga / Rukmi / Sukma semuanya perempuan tua yang bicara datar. Empat karakter, satu suara.

**Bahasa**
11. Repetisi lewat batas: "seperti orang membaca daftar belanja" ×2, "tidak tergesa-gesa" ×3, "Dua ribu tahun, dan kau masih pikir X" ×4, "Dia tidak menjawab" ×9. Kalau mau mantra, sekali per bab.
12. Typo: "leret ke hadapan" → "luruh ke lantai"; "cincin menempel di jari yang sudah jadi debu" (jari sudah debu, kok ada cincin menempel); "Kau istrimu aku?" → "Kau istriku?"; "SIra" di bab 8 dijelaskan "tanpa huruf besar di tengah" padahal ada.

## Catatan proses

- Baca semua bab dengan `read_file` satu per satu. Jangan menyusun audit dari ingatan konsep — konsep dan naskah sudah menyimpang di sesi ini.
- Jangan campur pujian ke dalam daftar. Pujian di atas daftar, satu paragraf maksimal.
- Panjang audit wajar: 12 item untuk 10 bab. Kalau lebih dari 20, ada yang tumpang tindih — gabungkan.
