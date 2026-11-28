# Catatan Performa Model Lokal (127.0.0.1:20128)

Diuji sesi 2026-11-26 dengan prompt identik ("reply OK only"), timeout 60 detik:

| Model | Hasil | Waktu | Catatan |
|-------|-------|-------|---------|
| cbai/deepseek-v4.1-flash | output 0 byte | 45+ detik (timeout) | default, tidak balas |
| oc/nemotron-3.5-lightning-free | kosong | 60 detik (timeout) | tidak balas |
| cbai/deepseek-v4.1-flash-free | HTTP 400 service not found | 55 detik | model tidak terkoneksi |
| oc/jev-1.13-free | HTTP 400 ModelProtocolUnsupported | 58 detik | protokol tidak didukung |

**Kesimpulan:** semua model lokal sama lambat (55–60 detik minimal), beberapa error. Ganti model tidak mempercepat.

**Rekomendasi kerja:**
- Pakai satu model saja untuk satu tugas.
- Kurangi jumlah panggilan: tulis manual dulu, baru panggil model sekali untuk analisa/revisi singkat.
- Hindari `-z` berulang untuk subagent penulis (output 0 byte, quirk profil lokal).
- Jangan restart asisten saat model hang; tunggu atau panggil sekali lagi.
