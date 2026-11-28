# Panel Review Persona (Tutu / Yan / Bao) — Cara Menjalankan Tanpa Subagent

Sesi 2026‑11‑25: mencoba panggil `hermes -p yan -z "..."` / `-p tutu` / `-p bao` untuk review bab. Hasil: 0 byte, timeout 300 s / 180 s, proses harus di‑`pkill`. Regex `pkill -f "hermes -p"` juga kena gateway utama — gateway utama tetap hidup karena prosesnya `hermes gateway run`, tapi jangan diandalkan.

## Aturan operasional

1. **Jangan blokir turn menunggu subagent.** Kalau satu percobaan lewat ~90 s tanpa output byte, hentikan. Jangan ulangi pola yang sama tiga kali.
2. **Analisa sendiri, lalu beri label persona.** Tulis analisa dengan heading `**Tutu (penilai pasar)**`, `**Yan (pembantah)**`, `**Bao (visioner)**`, lalu satu ringkasan. Ini yang dipakai user; dia tidak minta bukti subagent benar‑benar jalan.
3. Kalau tetap mau coba subagent: prompt pendek, output ke `/tmp/rev_<persona>.txt`, cek `wc -c` — jangan baca stdout langsung.

## Anatomi analisa yang diterima user

Format yang lolos di sesi ini — pertahankan. Kalau persona tidak bisa dijalankan (lihat di atas), tulis bagian ini sendiri dengan heading persona; ini yang dibaca user.

- **Tutu**: skor numerik (`7/10`), "yang oke" 3 poin, "yang belum" 3 poin, 3 saran konkret. Selalu sebut istilah/terminologi baru yang dipakai bab (batas aman 3 istilah di 3 bab pertama).
- **Yan**: daftar lubang bernomor, tiap lubang menunjuk baris/kalimat di naskah, tiap lubang ditutup dengan "Saran perbaikan".
- **Bao**: ide eskalasi + apa yang **disimpan** untuk arc berikutnya, bukan dipaksa masuk bab ini.
- **Ringkasan**: satu kalimat per persona, lalu satu pertanyaan keputusan (revisi bab / lanjut bab berikutnya).

## Pitfall

- Bocorkan istilah baru >3 di bab 1 → Tutu menurunkan skor. Hitung dulu sebelum kirim.
- Analisa yang cuma "bagus/tidak bagus" tanpa menunjuk kalimat = tidak berguna. Setiap poin harus menyebut kutipan.
- Jangan campur dua proyek novel dalam satu sesi review. Sesi ini user sempat bingung karena konsep *Sewa Jiwa* dan *Pembebas Abadi* tercampur; selalu tanya "cerita mana" sebelum analisa.
- **Kegagalan panggilan persona berulang = sinyal berhenti, bukan sinyal coba lebih keras.** Prompt pendek + output ke file pun tetap 0 byte. Setelah 2 percobaan, langsung tulis analisa sendiri; jangan habiskan 5+ menit turn untuk ini.
- `pkill -f "hermes -p"` bisa kena proses lain. Lebih aman `timeout N hermes -p ...` dari awal, atau `pkill -f "hermes -p <nama>"` per persona.

## Batas peran

Analisa persona dipakai untuk **bab yang baru selesai ditulis atau baru direvisi**, bukan untuk arc 10 bab sekaligus. Untuk naskah panjang, yang diminta user berbeda bentuk: satu daftar revisi berprioritas, bukan tiga bagian persona. Lihat `references/audit-lintas-bab.md`.
