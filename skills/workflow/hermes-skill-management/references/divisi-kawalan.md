# Mengawal Divisi Tanpa Memimpinnya

Ketika user berkata *"atur agar Xiaochen kawal semua proses divisi publisher"*,
*"zork ga perlu lagi terlibat dalam divisi ini"*, atau *"biarkan Xiaochen dan
timnya bergerak"*, yang diminta bukan laporan tambahan — tapi **memindahkan
kendali ke kepala divisi, lalu keluar**.

Ini berbeda dari serah terima pertama (lihat `divisi-publisher-naskah.md`).
Serah terima menyerahkan *keputusan*. Ini menyerahkan *pengawasan*.

---

## Tiga lapis kawalan

Kepala divisi mengawasi dirinya sendiri lewat tiga lapis, dan lapis kedua
yang paling sering bolong.

### Lapis 1 — pemeriksa otomatis (`kawal_<divisi>.py`)

Bukan pengganti mata kepala divisi; ini yang membuat pelanggaran tidak bisa
disembunyikan. Diuji pada Divisi Penerbitan → `/root/kawal_penerbitan.py`.

Tujuh pemeriksaan, semua bisa dijalankan mesin:

| # | Periksa | Cara |
|---|---|---|
| 1 | Semua bab ada + panjang dalam target | `len(teks.split())` vs 1800–2200 |
| 2 | Aturan dunia tidak dilanggar | regex per aturan, dengan daftar bab yang boleh |
| 3 | Berkas wajib lengkap | `KONSEP`, `OUTLINE`, `KEPUTUSAN-KEPALA` |
| 4 | Arsip tidak berisi duplikat | hash isi berkas |
| 5 | Log keputusan terisi | hitung `\| Y` + `\| T` |
| 6 | Tidak ada staf macet | `ps -eo pid,etime,args`, parse etime > 15 menit |
| 7 | Progres skill tiap staf | baca `skill-progress.json` per profile |

Output diakhiri satu baris **`PUTUSAN:`** yang menyebut berapa pelanggaran.
Itu yang dibaca kepala divisi, bukan tabelnya.

**Aturan desain:** hanya aturan yang bisa dites mesin yang masuk lapis ini.
Selera, "platform mana", "apakah ini bagus" — tetap di kepala divisi.

### Lapis 2 — pemeriksaan yang aturannya bisa salah

Ini pelajaran mahal dari sesi ini: **pemeriksa membawa aturan, dan aturan bisa
keliru**. Yang harus diperbaiki bisa jadi alatnya, bukan karyanya.

Kasusnya: `kawal_penerbitan.py` menandai `bab 3: kata 'aku' 25x, maks 1`.
Xiaochen menolak merevisi, alasannya: *"kalau Lila dipaksa bilang 'saya'
seluruh bab, suaranya ilang."*

Cek cepat membuktikan dia benar — 25 kemunculan **semuanya di dalam dialog
anak 10 tahun**, nol di narasi. Aturannya yang terlalu kaku, bukan babnya.

Perbaikannya di alat, bukan di naskah: periksa hanya narasi.

```python
def tanpa_dialog(teks):
    """Buang isi dialog supaya tinggal narasi."""
    t = re.sub(r'"[^"]*"', ' ', teks)
    t = re.sub(r'\u201c[^\u201d]*\u201d', ' ', t)
    t = re.sub(r"\u2018[^\u2019]*\u2019", ' ', t)
    return t
```

**Pola yang harus dipegang:** kalau kepala divisi menolak pelanggaran dengan
alasan yang masuk akal, **uji alasannya sebelum menegakkan aturan**. Alat yang
mengalah pada alasan yang benar lebih berguna daripada alat yang selalu menang.

### Lapis 3 — cron harian, dijalankan kepala divisi

Prompt cron harus memuat **kedua cabang**, bukan cuma "laporkan":

```
1. jalankan kawal_<divisi>.py
2. baca baris PUTUSAN
3. kalau BERSIH  -> lanjutkan pekerjaan berikutnya, jangan menunggu disuruh
4. kalau ADA PELANGGARAN -> perbaiki sendiri, jalankan ulang sampai bersih
5. panggil staf sendiri kalau perlu
```

Tanpa cabang "kalau bersih → lanjut kerja", cron-nya cuma jadi mesin laporan.
Tanpa cabang "kalau kotor → perbaiki sendiri", kepala divisi jadi pelapor
masalah, bukan pemimpin.

---

## Blok `SOUL.md` yang membuat alatnya ditemukan

Alat yang tidak diketahui profile = berkas mati. Tempel blok ini ke SOUL
kepala divisi, dengan `<NAMA_KEPALA>` diganti:

```
## KAWALAN DIVISI <X>

Kamu kepala Divisi <X>. Kamu mengawal SEMUA proses divisi — bukan menunggu
Zork memeriksa.

/root/.venv-pdf/bin/python /root/kawal_<divisi>.py

PUTUSAN di akhir output: kalau ada pelanggaran, itu tugasmu memperbaiki —
bukan dilaporkan ke user sebagai 'ada masalah' lalu ditinggal.

Kamu juga yang memanggil staf. Zork tidak memanggil staf untukmu.
/opt/hermes-agent/bin/hermes -p yan -z "<brief>"
```

Poin terakhir itu yang paling sering dilanggar: **staf dipanggil kepala
divisi, bukan driver.** Kalau driver masih memanggil staf, serah terima belum
selesai betapapun dokumennya sudah ditulis.

---

## Dokumen serah terima

Berkas `SERAH-TERIMA.md` di direktori divisi. Tujuh bagian:

1. **Yang diserahkan** — direktori, proyek berjalan, alat, cron
2. **Tanggung jawab penuh** — memutuskan, memanggil staf, menjaga aturan,
   menulis, melapor, mengisi papan, mengisi SWOT
3. **Yang driver tidak lakukan lagi** — eksplisit: memanggil staf, memeriksa,
   memutuskan isi, melaporkan ke user
4. **Yang masih menggantung** — dengan tenggat yang **kepala divisi tetapkan
   sendiri**, bukan driver
5. **Yang tidak boleh diubah tanpa bicara user** — mandat, jumlah staf, janji
   ke pihak luar
6. **Alat** — tabel alat dan siapa yang menjalankan
7. **Penutup** — *"Kalau kamu menemukan strukturnya tidak cocok dengan cara
   kerjamu, ubah strukturnya. Kamu kepala, bukan pelaksana."*

---

## Handoff kanban

Tugas divisi yang masih `ready` dan belum ada pemiliknya **harus** di-assign
ke profile kepala divisi, bukan dibiarkan:

```bash
hermes kanban assign t_xxxxx webtovel
```

Tugas tanpa pemilik adalah tugas yang tidak akan dikerjakan, dan setelah
handoff driver tidak lagi memeriksanya.

---

## Yang driver masih boleh lakukan

- **Menyediakan alat baru** — script, pemeriksa tambahan, apa pun yang belum ada
- **Mengawasi jejak** lewat `aktivitas_asisten.py` (user berhak tahu)
- **Menjawab kalau ditanya** kepala divisi

Yang driver **tidak** lakukan: memanggil staf, memeriksa bab, memutuskan isi,
melaporkan keadaan divisi ke user dengan kata-katanya sendiri.

---

## Indikator serah terima benar-benar jalan

| Tanda berhasil | Tanda gagal |
|---|---|
| Kepala divisi memanggil staf sendiri | Driver masih `hermes -p yan -z` |
| Ada temuan yang diperbaiki **oleh kepala divisi** | Driver memperbaiki bab |
| `LOG-KEPUTUSAN.md` bertambah | Log kosong setelah sebulan |
| Laporan datang dari kepala divisi | Driver menulis ulang laporannya |
| Alat diperbaiki saat aturannya keliru | Aturan ditegakkan walau salah |
