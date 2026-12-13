# ATURAN MAIN — Terima Input / Ide / Link (2026-12-13)

## Prinsip
Setiap input (ide, chat, link, referensi) DIFILTER dulu sebelum dieksekusi.
Gak boleh langsung nge-generate aksi dari input mentah.

## Alur 5W1H (WAJIB per input)
1. **What** — apa input-nya? (ide / link / koreksi / data)
2. **Why** — kenapa dikirim sekarang? (tujuan user, bukan asumsi)
3. **Who** — siapa yang perlu tau / kerja?
4. **When** — kapan? (sekarang / nanti / gate approval)
5. **Where** — di mana konteksnya? (env mana, file mana, profile mana)
6. **How** — gimana eksekusinya? (siapa + apa + verify)

## Filter (gak boleh skip)
- **Konteks SEKARANG**, bukan history. Jangan bangun relation karena "ini mirip
  yang kemarin" — cek dulu apa yang udah ke-arsip (lihat ARCHIVE-master).
- **1 input = 1 arah fokus.** Jangan campur aduk multi-task dari 1 input.
- **Gak jelas = tanya.** Jangan nebak tujuan user.
- **Eksplisit vs implisit.** Kalau user bilang "lanjut", cek arsip
  (ARCHIVE-master) dulu sebelum lanjut.

## Output per input
- Kategori: [ide] [koreksi] [perintah] [referensi] [status]
- 5W1H: ringkasan 6 poin
- Aksi: 1 langkah konkret (delegasi / eksekusi / tanya balik)
- Urutan: sebelum / setelah input lain
- Gate: approve user / auto / no gate

## Rule tim
Semua asisten (riset, swarm-dash, kurasi, dll) ngikutin ini. Kalau input
ke-delegasi, brief-nya udah harus 5W1H-selesai, bukan input mentah.
