# Menulis Arc 10 Bab Berturut-turut

Sesi 2026‑11‑25, novel *Pembebas Abadi*: bab 1–10 ditulis dalam satu sesi, total ~8.500 kata. Catatan apa yang berhasil dan apa yang harus dijaga.

## Urutan yang berhasil

1. **Konsep dulu, bukan bab.** Logline → dunia → kekuatan + harga → 3 bab pertama ringkas. Baru tulis bab. Sesi ini sempat lompat ke bab sebelum konsep matang, hasilnya harus ditulis ulang.
2. **Bab 1 ditulis, lalu direview, lalu direvisi penuh** sebelum bab 2. Jangan tulis 2–10 di atas bab 1 yang masih bocor — semua turunan ikut bocor.
3. **Satu bab per `write_file`.** Jangan gabung beberapa bab dalam satu call; kualitas turun dan tidak bisa direvisi terpisah.
4. **Setelah bab 5, cek titik balik.** Kalau bab 6–10 masih mengulang pola bab 1–5 (datang, bebas/tolak, pergi), arc tidak punya eskalasi. Di sesi ini eskalasinya baru muncul di bab 7 (pembebas kedua) — dua bab lebih lambat dari ideal.

## Struktur arc 10 bab yang terpakai

| Bab | Fungsi | Wajib ada |
|---|---|---|
| 1 | in medias res + harga terlihat | satu keputusan, satu angka, satu ancaman konkret |
| 2–3 | tiga contoh berbeda dari aturan | motif yang saling bertabrakan, bukan tiga korban |
| 4 | protagonis memilih untuk **menolak** memilih | penolakan itu harus punya konsekuensi |
| 5 | tawaran dari pihak luar | syarat yang bertabrakan dengan nilai protagonis |
| 6 | biaya tawaran ditagih | tokoh pendukung jadi korban, bukan protagonis |
| 7 | pembebas kedua = cermin | cara berbeda menyimpan ingatan |
| 8 | identitas protagonis dipertanyakan | satu fakta yang membalik asal-usul |
| 9 | aturan inti dibuka | harus datang dari artefak, bukan penjelasan |
| 10 | tutup arc + hook | protagonis berubah status, bukan berubah kuat |

## Versi revisi penuh (setelah audit 10 bab)

Arc yang sama ditulis ulang total: 8.542 → 10.766 kata. Perubahan kunci relatif struktur di atas:

| Bab | Perubahan kunci |
|---|---|
| 1 | keinginan protagonis ditanam (satu nama, hilang dalam satu gang) + pihak luar diperkenalkan lewat satu kalimat bekas luka |
| 2 | aturan keterlambatan **tertulis di daftar** sebelum dipakai; alamat ketiga = protagonis sendiri |
| 3 | pihak luar ternyata yang mengajari protagonis menulis nama 300 tahun lalu |
| 4 | protagonis menolak memilih, dan tokoh **menolak dibebaskan** — lebih kuat daripada dibebaskan |
| 5 | pihak luar diberi motif + kegagalan masa lalu, bukan cuma tawaran |
| 6 | tokoh pendukung mengancam protagonis; kegagalan terjadi di tengah arc |
| 7 | pembebas kedua = guru keahlian, bukan cuma cermin |
| 8 | artefak inti berbayar: nama utuh + setahun masa depan |
| 9 | harga artefak diuji di adegan nyata |
| 10 | ancaman institusional konkret + klausa tematik penutup ("nama tidak punya nilai bagi kami") |

Pelajaran: **arc 10 bab yang sudah "selesai" masih bisa digemukkan ~40% tanpa satu adegan baru** kalau tiap lubang diobati dengan mengubah *siapa yang tahu apa* dan *apa yang harus dibayar*, bukan menambah peristiwa.

Geografi masuk sebagai lapisan terakhir (nama zona + jarak tempuh per perpindahan), bukan sebagai setting baru — lihat `atlas-geografi-naskah.md`.

## Pitfall yang muncul

### Terkonfirmasi saat baca-bersama 10 bab (audit Langkah 8 di SKILL.md)

- **Kontradiksi kepemilikan tokoh.** Nara = adik Rukmi (bab 7) sekaligus adik Sira (bab 10). Tidak mungkin. Tentukan satu pemilik, tokoh lain hanya penyimpan nama.
- **Artefak inti didapat gratis.** Bab 9 Sira menemukan rak, bab 10 langsung mengisi penuh — nol gesekan. Artefak yang mengubah status protagonis harus **dibayar** (harga, kehilangan, negosiasi), bukan ditemukan.
- **Pihak luar jadi dewa penutup.** Pencatat kasih aturan, buka pintu (bab 4), lalu hilang; bab 8 "tidak punya akses"; bab 10 cuma tertawa. Institusi tanpa motif = alat plot.
- **Utang tidak pernah ditagih.** Pinjaman 3 jiwa (bab 5) hilang total di bab 7–10. Setiap ancaman yang diumumkan harus punya jatuh tempo di dalam arc, atau pembaca berhenti percaya ancaman berikutnya.
- **Lompatan waktu jadi ringkasan.** "Tujuh tahun berlalu dalam sebelas bulan. Sira bekerja." — satu-satunya tempat tokoh berubah (mulai bertanya dulu sebelum membebaskan), tapi adegannya tidak ditulis.

- **Harga sistem yang tidak dihitung di muka.** 3 botol → "5 puluh tahun" di konsep, jadi 7 tahun di naskah. Pembaca menagih aritmatika. Hitung sebelum menulis, tulis angkanya sekali, lalu jangan diubah.
- **Tokoh institusional tanpa nama** (Pencatat) bekerja untuk arc 1, tapi harus diberi nama dan motif paling lambat bab 10 — kalau tidak, hook arc 2 terasa kosong, bukan misterius.
- **Bab pendek di ekor arc.** Bab 8–10 di sesi ini 587–698 kata vs median 880. Penyebabnya: semua konflik sudah selesai di bab 9, bab 10 cuma menutup. Obatnya: pindahkan satu konflik dari bab 10 ke bab 8–9, dan taruh hook arc 2 lebih awal.
- **Dua proyek dalam satu sesi.** User sempat bingung karena *Sewa Jiwa* dan *Pembebas Abadi* bercampur di percakapan. Simpan konsep masing-masing di `konsep/<judul>.md` dan sebut nama proyek di setiap balasan panjang.

## Konvensi path

```
/root/novel/konsep/<judul>.md
/root/novel/naskah/<judul>/babNN.md
```

Selalu simpan konsep sebelum bab. Tanpa konsep, revisi tidak bisa dicek terhadap aturan sistem.
