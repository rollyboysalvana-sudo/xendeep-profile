# Divisi Factory — Template Reproducible

Sesi 2026‑11‑26. Setelah divisi publisher pertama jalan, user minta dua hal berturut-turut:
**"jadikan satu template buat pengembangan divisi lain"** lalu **"polanya analisa dan perbaiki agar ke depan lebih cepat kita buat duplikasi divisi"**.

Yang kedua itu koreksi, bukan tambahan. Artinya template yang cuma daftar bagian tidak cukup — harus menghapus kerja manualnya.

---

## Tujuh bagian wajib, masing-masing dengan garis gagal

Template tanpa garis gagal akan dipenuhi asal-asalan. Tiap bagian punya pertanyaan **dan** kondisi "gagal kalau", supaya divisi yang bolong kelihatan bolong.

| # | Bagian | Pertanyaan | Gagal kalau |
|---|---|---|---|
| 1 | Mandat | Divisi ini ada untuk apa? | lebih dari satu kalimat — berarti itu dua divisi |
| 2 | Batas kewenangan | Apa yang diputuskan sendiri, apa yang naik ke user? | semua naik ke user — divisi tidak berfungsi |
| 3 | Peran & wilayah | Siapa mengerjakan apa, dan apa yang TIDAK | dua peran bisa mengerjakan hal sama |
| 4 | Alur kerja | Urutan dari permintaan ke hasil, siapa periksa siapa | tidak ada pemeriksaan silang |
| 5 | Standar mutu | Apa yang membuat hasil layak? Siapa menyatakan? | tidak ada yang berwenang menolak |
| 6 | Eskalasi | Kapan staf berhenti dan tanya? Kapan kepala naik? | staf dibiarkan menebak |
| 7 | Pencatatan | Apa dicatat, di mana, siapa baca | tidak ada catatan — user tidak bisa mengawasi |

---

## Lima titik lambat pembuatan manual (dan perbaikannya)

Ini yang harus diperbaiki kalau user bilang "biar lebih cepat".

### 1. Hafal 8 argumen CLI
Waktu bikin divisi pertama, perintahnya:

```
template_divisi.py buat "riset-pasar" --kepala Yan \
  --staf "Bao:riset sumber,Tutu:uji selera,Xiaochen:tulis" \
  --mandat "..." --pola "riset-bangun-uji"
```

Terlalu banyak untuk diingat, dan salah satu argumen lupa = divisi setengah jadi.
**Perbaikan: resep.** Satu kata memuat seluruh konfigurasi. `pabrik_divisi.py buat penerbitan`.

### 2. 80% isinya boilerplate
`wewenang`, `naik ke user`, `eskalasi staf`, `eskalasi kepala`, `larangan staf`, `patokan baik` — **isinya sama untuk semua divisi**. Yang benar-benar khas cuma `mandat`, `staf`, `pola`, dan `mutu`.

**Perbaikan:** lima bagian pertama jadi konstanta modul. Resep cukup menyuplai `mutu` (5 butir), sisanya dirakit.

### 3. Tidak bisa kloning divisi yang sudah jalan
Skenario paling sering: divisi baru **mirip** yang sudah ada, beda kepala atau beda domain.

**Perbaikan:** `kloning <sumber> jadi <baru> --kepala X`. Yang dikloning **bentuknya**, bukan jawabannya — mandat, wilayah staf, dan mutu sengaja diisi teks "sesuaikan ini dulu", supaya tidak ada yang lupa mengubah dan divisi baru jadi salinan buta.

### 4. Mandat tidak divalidasi
Divisi gagal paling sering karena **mandatnya dua kalimat**. Hasilnya satu divisi perlahan menyerap pekerjaan divisi lain, dan batas kewenangan jadi omong kosong.

```python
def validasi_mandat(m):
    if not m or len(m) < 20:
        return "mandat terlalu pendek — jelaskan untuk apa divisi ini ada"
    if m.count(".") > 1 or (" dan " in m.lower() and "," in m):
        return ("mandat lebih dari satu kalimat — berarti itu dua divisi. "
                "Pecah jadi dua divisi terpisah.")
    return None
```

Pesan errornya harus menyebut **apa yang harus dilakukan** ("pecah jadi dua"), bukan cuma "tidak valid".

### 5. Berkas jadi, tapi tidak ada urutan bacanya
Empat berkas di satu direktori tanpa penunjuk = kepala divisi membuka yang salah, atau tidak membuka sama sekali.

**Perbaikan:** `README.md` otomatis dengan urutan baca eksplisit (DIVISI → PAPAN → LOG → STAFF), plus `periksa <divisi>` yang melaporkan berkas hilang **dan menghitung keputusan di `LOG-KEPUTUSAN.md`**.

Hitungan keputusan itu bagian terpenting dari `periksa`. Berkas lengkap tapi nol keputusan setelah sebulan = divisi teater. Kelengkapan berkas tidak membuktikan apa pun.

---

## Tiga pola staf

Pilih berdasarkan **apa yang dihasilkan divisi**, bukan siapa yang kebetulan tersedia.

### `penguji-pencipta-penilai`
Satu menguji, satu mencipta, satu menilai dari sisi pengguna. Untuk divisi yang **menghasilkan karya** (tulisan, desain, produk).
**Risiko:** pencipta dan penilai bisa buntu kalau kepala tidak memutuskan. Pola ini butuh kepala yang berani menolak.

### `riset-bangun-uji`
Satu mencari bahan, satu membangun, satu menguji. Untuk divisi **teknis dan riset**.
**Risiko:** penguji dianggap penghalang kalau tidak diberi wewenang menolak tertulis. Wewenang itu harus ada di bagian "standar mutu", bukan di budaya.

### `luar-dalam-jembatan`
Satu membaca dunia luar, satu mengerjakan inti, satu menjembatani ke pengguna. Untuk divisi **layanan**.
**Risiko:** jembatan menyaring terlalu banyak sampai masalah tidak sampai ke inti. Perlu satu jalur eskalasi yang melewati jembatan.

---

## Resep yang sudah teruji

| Resep | Kepala | Staf | Pola |
|---|---|---|---|
| `penerbitan` | Xiaochen | Yan audit, Bao kreatif, Tutu pasar | penguji-pencipta-penilai |
| `riset-pasar` | Yan | Bao sumber, Tutu selera, Xiaochen laporan | riset-bangun-uji |
| `teknis` | Zork | Yan risiko, Bao ringan, Novel dokumentasi | riset-bangun-uji |
| `dukungan` | Tutu | Xiaochen jawaban, Yan kebenaran, Bao akal-akalan | luar-dalam-jembatan |
| `kualitas` | Yan | Tutu pengguna, Bao kasus, Novel tindak lanjut | penguji-pencipta-penilai |

Tiap resep punya `mutu` **domain-specific** — 5 butir yang benar-benar menentukan mutu di bidang itu. Ini yang membedakan resep dari template kosong:

- penerbitan → *"layak jual dinyatakan oleh penilai pasar, bukan oleh penulisnya"*
- riset-pasar → *"ukuran pasar disebut angkanya, bukan 'besar'"*
- teknis → *"perubahan bisa dibatalkan"*
- dukungan → *"kesalahan sendiri diakui, tidak dialihkan"*
- kualitas → *"lolos uji dinyatakan tertulis, bukan lisan"*

---

## Struktur berkas yang dihasilkan

```
divisi-<nama>/
├── README.md              urutan baca, perintah cepat, cara kloning
├── DIVISI-<NAMA>.md       9 bagian (7 wajib + cara memanggil + risiko)
├── PAPAN-<NAMA>.md        5 kolom: menunggu keputusan / dikerjakan /
│                          menunggu periksa / disetujui / ditolak
├── LOG-KEPUTUSAN.md       format 6 baris per keputusan
└── STAFF/
    ├── <staf1>.md         wilayah, larangan, kapan berhenti, progres skill
    ├── <staf2>.md
    └── <staf3>.md
```

Kolom papan sengaja lima, bukan tiga. Bedanya: **"menunggu periksa"** terpisah dari **"dikerjakan"**, supaya pekerjaan yang selesai tapi belum diperiksa tidak menyamar sebagai selesai.

Setiap brief staf diakhiri perintah `katalog_skill.py catat` + `swot.py tambah` — supaya staf mencatat progresnya sendiri, bukan driver yang mencatat untuk mereka.

---

## Pitfalls

- **Jangan berhenti di "template = daftar bagian".** User yang bilang *"agar lebih cepat"* sedang menagih pengurangan langkah manual, bukan penambahan dokumentasi. Kalau setelah dibuat template masih harus mengisi delapan argumen, template-nya gagal.
- **`kloning` harus memaksa penyesuaian, bukan menyalin jawaban.** Mandat hasil kloning diisi teks "ubah mandat ini dulu". Kalau kloning menyalin mandat sumber apa adanya, dua divisi akan punya mandat sama dan saling menyerap pekerjaan.
- **Validator mandat jangan cuma cek panjang.** Cek jumlah kalimat juga — itu satu-satunya cara mendeteksi divisi yang menyerap dua pekerjaan.
- **`periksa` wajib menghitung keputusan, bukan cuma berkas.** Divisi bisa punya struktur rapi dan nol keputusan selama sebulan; tanpa hitungan itu, `periksa` cuma memberi rasa aman palsu.
- **Jangan bikin divisi untuk pekerjaan sekali jalan.** Divisi butuh papan, log, dan tiga brief — sekitar 380 baris. Untuk satu tugas, itu overhead murni. Divisi masuk kalau pekerjaannya berulang.
- **Kepala divisi sebaiknya bukan driver utama.** Kalau Zork memimpin sekaligus mengawasi, tidak ada yang bisa menegurnya. Di resep `teknis`, Zork jadi kepala — itu boleh, tapi `periksa` jadi satu-satunya pengawas, jadi hitungan keputusannya penting.
- **Batas 3 staf itu keras.** Divisi 5 staf terdengar produktif dan berakhir dengan kepala yang kehilangan jejak siapa mengerjakan apa. Kalau butuh lebih, pecah jadi dua divisi dengan mandat berbeda.
