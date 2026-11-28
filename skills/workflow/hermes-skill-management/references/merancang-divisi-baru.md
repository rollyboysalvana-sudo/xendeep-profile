# Merancang Divisi dari Konsep: Sumber Daya, Pengendali, dan Uji Kelayakan

Dipakai ketika user minta **divisi baru** tetapi belum minta divisinya dibuat —
kalimatnya berbentuk *"buat divisi baru X, dan pikirkan kebutuhan sumberdaya
asisten dan pengendalinya"* lalu *"buat konsepnya dulu dan laporkan"*.

Itu dua perintah berbeda: **rancang dulu, jangan bangun.** Yang dikirim adalah
satu dokumen konsep; tidak ada profile baru, tidak ada berkas divisi, tidak ada
cron. Kalau langsung dibangun, user kehilangan kesempatan memutuskan platform,
prioritas, dan siapa yang mengunggah — dan itu justru tiga hal yang menentukan
apakah divisinya berguna.

---

## 1. Ukur dulu, jangan menebak sumber daya

Angka RAM harus dari mesin, bukan perkiraan. Di sesi ini:

```bash
free -m | head -2
```

```bash
/root/.venv-pdf/bin/python -c "
import subprocess, re
out = subprocess.run(['ps','-eo','rss,args'], capture_output=True, text=True).stdout
tot = 0; per = {}
for line in out.splitlines()[1:]:
    parts = line.split(None, 1)
    if len(parts) < 2: continue
    rss, args = int(parts[0]), parts[1]
    if 'hermes' not in args or 'grep' in args: continue
    tot += rss
    m = re.search(r'-p (\w+)', args)
    kunci = m.group(1) if m else 'zork'
    per[kunci] = per.get(kunci, 0) + rss
print('TOTAL hermes:', round(tot/1024), 'MB')
for k, v in sorted(per.items(), key=lambda x: -x[1]):
    print(f'  {k:12} {round(v/1024):>4} MB')
"
```

Hasil sesi ini: total Hermes 542 MB, ~142 MB per profile yang jalan.
Tersedia 2.397 MB dari 7.698 MB.

**Aturan yang diturunkan dari angka itu**, dan yang harus ditulis di konsep:

- Profile baru paling mahal. Kalau divisi baru bisa memakai profile yang sudah
  ada, **jumlah profile baru = 0**. Ini yang membuat divisi murah.
- Panggil staf **berurutan, bukan bersamaan**. Empat `-z` paralel ≈ +570 MB;
  berurutan ≈ +150–300 MB.
- Tulis batas kerasnya sebagai angka: *"RAM tersedia < 800 MB → maksimal 2
  asisten sekaligus."* Batas tanpa angka tidak akan dipatuhi.
- Gateway hanya untuk profile yang memang menerima pesan masuk. Kepala divisi
  yang dipanggil lewat `-z` **tidak butuh gateway**.

Token: pakai `session_model_usage` per profile (lihat
`per-profile-activity-reports.md`), lalu nyatakan biaya satu siklus divisi
sebagai **jumlah panggilan × perkiraan token**. Sesi ini: satu siklus konten =
5 panggilan ≈ 300–500 K input. Yang dibayar ~10% karena cache.

Selalu sertakan **cara menekan biaya** di tabel yang sama, bukan cuma totalnya:
audit fakta tidak perlu untuk kartu kutipan; staf visual tidak dipanggil untuk
konten teks.

---

## 2. Pengendali: tiga lapis, dan lapis kedua yang sering hilang

1. **Kepala divisi** — memutuskan, menolak, melapor, mengisi log.
2. **Pemeriksa otomatis** — aturan yang bisa diuji mesin.
3. **Cron harian** — laporan ke user.

Yang membedakan divisi dari teater: **lapis 2 harus benar-benar ada sebelum
produksi dimulai.** Untuk divisi konten, pemeriksanya beda dari divisi naskah
(tidak ada "panjang bab", tetapi ada):

| Yang diperiksa | Kenapa |
|---|---|
| tiap konten punya sumber yang bisa ditunjuk | mencegah kutipan karangan |
| tidak ada klaim yang belum ada di naskah | mencegah janji palsu ke pembaca |
| jumlah konten per karya seimbang | mencegah karya lama mendominasi |
| tiap konten punya tanggal | tahu mana yang basi |
| tidak ada konten tanpa persetujuan kepala | mencegah staf rilis sendiri |

Yang **tidak boleh** masuk pemeriksa otomatis: penilaian selera, "apakah ini
bagus", "apakah platform ini tepat". Itu wewenang kepala divisi; memaksakannya
ke skrip membuat skrip mengarang.

---

## 3. Tiga keputusan yang harus dikembalikan ke user

Konsep yang tidak menanyakan ini akan menghasilkan divisi yang memproduksi
sesuatu yang tidak pernah dipakai:

1. **Platform mana?** Menentukan format, dan format menentukan alat.
2. **Siapa yang mengunggah?** Divisi tidak punya akun dan tidak seharusnya
   punya. Kalau user yang mengunggah, **produksi harus dibatasi sesuai waktu
   unggah user** — kalau tidak, tumpukan konten menumpuk dan divisi kehilangan
   alasan hidup.
3. **Karya mana yang didahulukan?** Konten untuk karya yang belum rilis itu
   sia-sia.

Sertakan juga keputusan alat: **jangan pasang alat baru sebelum 20 konten
pertama terbukti dibaca.** Alat yang sudah ada (reportlab + `pdftoppm`) cukup
untuk kartu kutipan resolusi cetak. ffmpeg/TTS/image_gen ditandai "belum,
tunggu terbukti" — bukan dijanjikan.

---

## 4. Bentuk dokumen konsep yang diterima

Sepuluh bagian, urutannya penting karena bagian 6 (sumber daya) baru masuk akal
setelah bagian 3–5 menjelaskan pekerjaannya:

1. Mandat satu kalimat
2. Kenapa divisi ini perlu ada (masalah nyata, bukan "biar lengkap")
3. Bentuk divisi + bagan + **kenapa orang ini kepalanya, dan kenapa bukan yang
   lain** — sebutkan benturan tugasnya kalau ada
4. Peran + wilayah + yang **tidak** dikerjakan
5. Jenis pekerjaan bertingkat prioritas: murah/cepat → butuh kerja lebih →
   **butuh alat baru (tandai belum ada)**
6. Kebutuhan sumber daya: RAM terukur, token terukur, alat ada vs belum
7. Pengendali tiga lapis
8. Alur kerja
9. Risiko + pencegahan, termasuk risiko "tidak ada yang mengunggah"
10. Yang perlu diputuskan user sebelum dibangun

Tutup dengan satu paragraf jujur yang menyebut **kegagalan paling mungkin**.
Sesi ini: *"Konten yang tidak pernah diunggah sama nilainya dengan tidak ada
konten. Kalau kamu tidak punya waktu mengunggah, lebih baik divisi ini tidak
dibuat."* Paragraf itu yang membuat konsepnya bisa dipercaya; tanpa itu
dokumennya cuma promosi.

---

## 5. Memilih kepala divisi

Kepala dipilih dari **kemampuan yang paling menentukan mutu keluaran divisi**,
bukan dari siapa yang paling senior atau siapa yang paling sibuk.

- Divisi yang membuat karya → yang punya bahasa untuk menilai karya.
- Divisi riset → yang paling keras menolak klaim lemah.
- Divisi layanan → yang paling paham keluhan pengguna.

**Satu orang tidak boleh memimpin dua divisi dengan mandat berbeda.** Sesi ini
Xiaochen sudah memimpin Penerbitan, jadi Content Creators dipimpin Tutu —
Xiaochen tetap jadi penulis konten di sana. Tulis alasan ini di konsep, karena
user akan bertanya "kenapa bukan Xiaochen".

---

## 6. Setelah konsep disetujui

Baru bangun, dan pakai `pabrik_divisi.py` (lihat
`divisi-factory-template.md`). Tambahkan **resep baru** ke modul resep supaya
divisi berikutnya yang mirip cukup satu perintah — konsep yang sudah ditulis
adalah bahan resepnya: mandat, staf, pola, dan `mutu` sudah tersedia di sana.
