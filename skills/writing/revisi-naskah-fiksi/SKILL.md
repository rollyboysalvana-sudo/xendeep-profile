---
name: revisi-naskah-fiksi
description: Use when a fiction chapter or manuscript needs revision after review — turning a slow, reflective, or "nothing happens" chapter into one with real stakes, killing prose tics, fixing a flat cast, and verifying the rewrite with word counts and grep. Covers Indonesian-language fiction workflow.
---

# Revisi Naskah Fiksi

Resep kerja untuk merevisi bab/prosa fiksi setelah review bilang: *"lambat"*, *"bosan"*, *"bagus tapi aku nggak ngerasa apa-apa"*, *"tokohnya semua sama"*, *"nggak ada taruhan"*.

Teruji pada satu bab 2.017 kata → 2.400 kata, tanpa menambah adegan baru, hanya menata ulang yang sudah ada.

---

## Kapan pakai skill ini

- Review pembaca bilang bab lambat atau cuma refleksi.
- Bab jembatan (bridge chapter) yang harus ada tapi tidak punya peristiwa.
- Naskah ditulis per-bab oleh model berbeda sehingga suaranya goyah.
- Ada frasa yang terasa jadi tic.
- Ada review terstruktur dari persona (Tutu/Yan/Bao) yang harus diproses sebelum revisi.
- Usia protagonis berubah di tengah konsep dan perlu propagated ke semua bab.


---

## Langkah 0: Proses review persona (Tutu / Yan / Bao)

Kalau review datang dari tiga persona, jangan balas satu per satu. Sintesis dulu. Detail format + cara menjalankan tanpa subagent ada di `references/panel-review-persona.md`.

**Kalau user ingin ini permanen** — \"jadikan mereka divisi publisher\", \"biarkan xiao chen dan timnya bergerak sendiri\", \"bantu oleh yang lain sesuai skill masing-masing\" — jangan sintesis sendiri di sesi utama: serahkan ke profil kepala divisi. Struktur, aturan, alur kerja, dan resep brief-nya ada di `references/divisi-publisher-naskah.md`. Intinya: kepala divisi (profil penulis) membaca laporan ketiga staf lalu **memutuskan** DIPAKAI / DITOLAK / DITUNDA per temuan, menulisnya ke `KEPUTUSAN-KEPALA.md`, baru menulis ulang bab. Driver utama keluar dari rantai komando.

1. **Tutu (pasar)** — skor, rating, drop point, apa yang bikin pembaca bertahan. Ambil action item: «tunjuk scena yang agak safe», «bikin Nara lebih aktif», «akhir bab lebih deg-degan»\n2. **Yan (logika)** — lubang, inkonsistensi, asumsi belum terjawab. Ambil action item: «jeda waktu sinyal belum ada», «motivasi Raka goyah», «Nara bilang getaran berbeda nggak masuk akal»\n3. **Bao (visosi)** — ide escalasi, momen tematik, apa yang disimpan untuk arc berikutnya. Ambil action item, tapi jangan paksa masuk ke bab saat ini. Langkah-langkah di bawah adalah action item yang paling sering muncul dari review jenis ini — pakai sebagai checklist, bukan urutan wajib. Hanya langkah yang punya gejala di naskah yang dijalankan.

Hasilkan satu daftar revisi prioritas (maksimal 5 item), baru lalu masuk ke Langkah 1.\n\n---\n\n## Langkah 1: Cari tic, hitung, hapus

```bash
grep -c "aku baru tahu artinya bertahun-tahun kemudian" bab-NN.md
grep -c "aku tidak akan menjelaskan" bab-NN.md
```

Ambang: **lebih dari 1× per bab = tic**, bukan gaya. Ganti dengan kalimat langsung tanpa bingkai retrospektif.

- Sebelum: *"Aku baru tahu artinya bertahun-tahun kemudian: itu bukan hadiah."*
- Sesudah: *"Bukan hadiah. Cara mereka membuat aku tetap jadi orang."*

Alasannya: retrospeksi menurunkan tensi karena pembaca jadi tahu narator selamat. Kalimat langsung menjaga tensi di sekarang.

**Pitfall:** jangan hapus semua. Satu di bab pertama dan satu di bab terakhir masih boleh — itu bingkai, bukan tic.

**Pitfall:** jangan asal grep satu string tic. Kumpulkan dulu daftar tic yang benar-benar ada di naskah — bisa jadi berbeda dari contoh di atas.

**Pitfall:** tic bisa berupa **pola kalimat**, bukan frasa tetap. Di sesi berikutnya pemeriksa menandai `aku` muncul 25× di satu bab, padahal targetnya 1 — dan aturannya memang bisa diuji mesin, jadi tidak ada alasan menutupinya sebagai "gaya narator". Tulis batasnya di konsep sebagai angka yang bisa di-grep, bukan sebagai niat.

---

## Langkah 2: Pindahkan taruhan ke awal bab

Kalau elemen paling tajam ada di baris terakhir, **naikkan ke paragraf kedua**. Elemen itu yang bikin pembaca menunggu; di ujung, dia tidak punya alasan bertahan.

Cara pindah tanpa merusak: beri elemen itu **tindakan fisik kecil** yang bisa dilihat dari jauh.

- Sebelum: tokoh baru muncul di baris terakhir, tanpa alasan hadir sebelumnya.
- Sesudah: embernya sudah ditaruh di depan pintu di paragraf kedua. Ember penuh = dia datang untuk menanyai sesuatu.

---

## Langkah 3: Beri tokoh baru fungsi, bukan kejutan

Tokoh yang cuma muncul untuk mengucapkan baris terakhir = alat plot. Beri dia tiga hal:

1. **Cara tahu sendiri** yang berbeda dari tokoh lain — *"Saya dengar dari luar. Beda."* Dia bukan saksi, dia tetangga lima tahun.
2. **Argumen yang menyerang protagonis**, bukan mendukungnya.
3. **Alasan peduli** yang tidak ada hubungannya dengan plot utama.

---

## Langkah 4: Naikkan taruhan angka secara konsisten

Kalau bab punya jumlah (orang, hari, uang, butir obat), ubah jumlahnya dan **sapu semua kemunculan**. Grep wajib setelah edit:

```bash
grep -n "empat orang\|lima orang" bab-NN-revisi.md
```

Jumlah yang tidak konsisten = pembaca kehilangan kepercayaan pada detail, dan detail adalah satu-satunya aset prosa jenis ini.

---

## Langkah 5: Tautkan penutup ke pilihan

Penutup cliffhanger berupa **pertanyaan** menggantung tanpa taruhan. Penutup yang menautkan ke **pilihan yang harus diambil sekarang** memaksa bab berikutnya ada.

- Lemah: pertanyaan dari tokoh — *"Yang bunyi itu kamu?"*
- Kuat: benda yang menuntut tindakan — kertas bertulisan tangan, kursi yang sudah disiapkan, ember kosong.

---

## Langkah 6: Biarkan protagonis mencatat perubahannya

Kalau tokoh punya kebiasaan mencatat (buku tulis, jurnal, daftar), ubah catatannya supaya mencerminkan bahwa **dunia luar sudah bergeser**, bukan cuma perasaannya.

Perbedaan kecil dalam catatan (*"lima orang pergi. Empat pergi. Satu cuma pulang."*) menunjukkan dia sudah mulai kehilangan sesuatu — tanpa narator perlu mengumumkannya.

---

## Langkah 7: Bedakan suara tokoh

Kritik paling sering muncul: *"semua tokoh bicara dengan dialek penulis"*. Uji dengan cara ini — hapus semua atribusi dialog, lalu baca berurutan. Kalau tidak bisa ditebak siapa yang bicara, suaranya belum jadi.

Perbaikan cepat per tokoh:
- **Anak** — bicara pendek, salah istilah, bertanya balik. Bukan filsuf.
- **Orang tua** — mengulang, berhenti di tengah, menyebut hal yang tidak relevan.
- **Orang capek** — menjawab setengah, sering tidak menjawab.
- **Orang yang menyembunyikan sesuatu** — menjawab pertanyaan lain dari yang ditanya.

Beri minimal satu tokoh yang **bertele-tele atau membosankan**. Dunia yang semua orangnya pandai bicara terasa palsu.

---

## Langkah 10: Kawalan divisi — pasang alat pemeriksa, bukan menunggu driver

Kalau user bilang **"atur agar <kepala divisi> kawal semua proses"** atau **"biar dia yang jaga"**, jangan menambah instruksi di prompt lalu berharap. Deliverable-nya tiga lapis, dan lapis pertama yang paling sering dilupakan:

1. **Skrip pemeriksa** yang membaca keadaan dari berkas, bukan dari laporan siapa pun. `kawal_penerbitan.py` di sesi ini memeriksa tujuh hal sekaligus: panjang tiap bab vs target, pelanggaran aturan v4 (kata kunci milik antagonist muncul di bab yang salah, frekuensi kata ganti, angka umur yang membocorkan rahasia), kelengkapan berkas wajib, duplikat di `arsip/`, jumlah keputusan di log, proses staf macet >15 menit, dan progres skill seluruh profil.
2. **Pointer di `SOUL.md` kepala divisi** berisi perintahnya dan satu kalimat yang mengubah status temuan jadi tugasnya: *"PUTUSAN di akhir output: kalau ada pelanggaran, itu tugasmu memperbaiki — bukan dilaporkan ke user sebagai 'ada masalah' lalu ditinggal."*
3. **Cron kawalan** yang isinya tiga cabang, bukan sekadar melapor: kalau bersih → lanjut menulis bab berikutnya; kalau ada pelanggaran → perbaiki sendiri lalu jalankan ulang sampai bersih; kalau butuh staf → panggil sendiri.

Bentuk output yang membuat ini berguna: tiap pemeriksaan punya satu baris, dan **satu baris PUTUSAN di akhir** yang menyimpulkan. Tanpa itu, kepala divisi membaca tabel tujuh bagian dan menyimpulkan sendiri apa yang mendesak.

**Pitfall:** aturan yang ditulis di `KEPUTUSAN-KEPALA.md` harus bisa diuji mesin, atau kawalan ini cuma dekorasi. "Slot kosong hanya boleh bab 4 dan 10" bisa dijadikan regex dengan daftar bab yang sah. "Target pembaca: buku, bukan chapter" tidak bisa — itu ranah penilaian kepala, jangan dipaksakan ke skrip.

**Pitfall:** berkas arsip gampang jadi arsip palsu. Sesi ini `arsip/bab-01-v1.md` dan `arsip/bab-01-v2-pra-revisi.md` **byte-identik** — nama versi berbeda, isi sama, sehingga tidak jelas mana yang kanonik. Pemeriksa harus membandingkan hash isi, bukan nama berkas.

---

## Verifikasi akhir

```bash
echo "kata lama: $(wc -w < bab-NN.md)"; echo "kata baru: $(wc -w < bab-NN-revisi.md)"
echo -n "tic baru: "; grep -c "bertahun-tahun kemudian" bab-NN-revisi.md
```

Target: tic 0–1, kata naik 15–25%, dan **satu hal berubah di dunia luar** — bukan cuma di dalam dada protagonis.

Kalau audit lintas-bab (Langkah 8) memicu tulis ulang banyak bab sekaligus, verifikasi bukan cuma hitung kata. Cek juga klaim relasi dan sisa typo:

```bash
cd naskah/<proyek> && for f in bab*.md; do printf "%s\t%s\n" "$f" "$(wc -w < $f)"; done
echo "TOTAL: $(cat bab*.md | wc -w)"
grep -n "adikku\|saudaraku\|istrimu\|gores cuping" bab*.md   # harus kosong atau sesuai konsep
grep -n "sisa waktu\|angka:" bab1.md bab2.md | head -20       # angka harus cocok rumus konsep
```

Sesi ini: 8.542 → 10.473 kata, semua bab ≥891, grep relasi bersih. Median arc naik ~40% karena bab-bab tipis di ekor arc digemukkan dengan gesekan, bukan deskripsi.

Sapuan panjang per bab dalam satu arc (pakai sebelum lapor selesai):

```bash
cd naskah/<proyek> && for f in bab*.md; do printf "%s\t%s\n" "$f" "$(wc -w < $f)"; done
```

Bab yang jauh di bawah median (di sesi ini bab 8–10 jatuh ke 587–698 kata sementara median arc 880) = bab yang ditulis cepat untuk mengejar target jumlah bab. Tandai untuk digemukkan di sesi baca-bersama, jangan dianggap selesai. Lihat `references/arc-pendek-10-bab.md` untuk pola penulisan 10 bab berturut-turut.

Jangan langsung timpa file asli. Simpan `bab-NN-revisi.md`, tunjukkan bedanya, biarkan penulis memilih.

Kalau penulis bilang **"simpan bab lama di tempat lain"**, arsipkan — jangan timpa:

```bash
mkdir -p arsip && cp bab-NN.md arsip/bab-NN-asli.md && mv bab-NN-revisi.md bab-NN.md
```

Lalu **build ulang PDF** kalau naskah sudah pernah dijadikan PDF. Jumlah halaman dan kata akan bergeser; catat angka barunya supaya tidak ada laporan basi.

---

## Langkah 8: Audit lintas-bab (wajib sebelum bilang "arc selesai")

Revisi bab satu-satu tidak menangkap kontradiksi **antar** bab. Jalankan audit ini setelah semua bab dibaca berurutan. Sesi 2026‑11‑25 menemukan lubang fatal *hanya* karena 10 bab dibaca sekaligus.

Checklist, masing-masing satu pass `grep`:

```bash
# 1. Nama tokoh: siapa punya siapa
grep -n "adikku\|adikku\|saudaraku" bab*.md      # Nara diklaim adik Rukmi DAN adik Sira = mustahil

# 2. Angka besar milik tokoh
grep -n "[0-9]\{3,\} tahun\|[0-9]\{3,\} kata" bab*.md

# 3. Janji yang belum ditagih (utang, syarat, ancaman)
grep -n "berutang\|pinjaman\|kalau kau gagal\|akan menagih" bab*.md

# 4. Frasa berulang
grep -c "tidak tergesa-gesa\|seperti orang membaca daftar belanja" bab*.md
```

**Yang wajib dicek secara manual (grep tidak bisa):**
- **Aritmatika sistem.** Umur total vs harga per aksi vs sisa angka. 2.200 tahun − (seribu rilisan × 1 tahun) ≠ 46. Hitung di kepala, tulis rumusnya di `konsep/<judul>.md`, lalu pakai satu angka saja.
- **Aturan yang muncul saat dipakai.** Kalau pihak luar (pencatat, kantor, wasit) mengoreksi angka, aturan koreksinya harus sudah ada sebelum bab tempat ia dipakai — minimal satu rujukan samar. Kalau tidak, terasa wasit mengarang di tengah pertandingan.
- **Janji yang tidak pernah ditagih.** Utang Sukma (3 jiwa di bab 5) tidak pernah ditagih sampai bab 10 = pembaca jadi tidak percaya ancaman berikutnya.
- **Setiap tokoh pendukung bersuara sama.** Empat tokoh perempuan tua, semua bicara datar tanpa penanda = Tutu lupa siapa itu siapa. Uji: hapus atribusi dialog, cek apakah bisa dibedakan.
- **Institusi tanpa nama dan motif.** Pencatat tanpa nama boleh di arc 1, tapi wajib diberi nama + motif paling lambat bab 10.
- **Lompatan waktu yang jadi ringkasan.** "Tujuh tahun berlalu dalam sebelas bulan. Sira bekerja." = satu-satunya tempat tokoh berubah, tapi adegannya tidak ada. Tulis satu adegan nyata dari periode itu.

Output audit: daftar bernomor, urut dari **lubang fatal → struktural → voice → bahasa**. Setiap item menyebut nama bab + kutipan. Ini daftar yang dipakai user untuk memutuskan revisi, jadi jangan campur dengan pujian.

Setelah user bilang "semua terlibat" / "eksekusi semua", jangan langsung menulis. Buka `references/perbaikan-lintas-bab.md` — ada resep per jenis lubang (termasuk cara memberi pihak luar nama + bekas luka + ketidakmampuan, dan cara memberi tarif pada artefak yang tadinya gratis). Pola yang paling sering dipakai: **perbaikan lubang besar tidak butuh bab baru, cuma mengubah siapa yang tahu apa**.

---

## Langkah 9: Benahi geografi kalau user minta "lebih realistis"

Kalau user bilang *"buat lebih realistis"*, *"nama tempatnya belum ada"*, *"pergerakan tokoh makin jauh"*, atau tokoh seolah teleportasi antar adegan — itu masalah **toponimi dan jarak**, bukan masalah genre. Jangan ubah setting jadi dunia nyata sebelum bertanya.

Alur:

1. **Tanya dulu, tiga opsi.** Dunia nyata pakai nama Indonesia asli / dunia fiksi dengan atlas buatan sendiri / tanpa nama tempat sama sekali. User memilih; jangan asumsi (sesi ini user pilih atlas fiksi — kalau diasumsikan Jakarta nyata, 10 bab harus dirombak).
2. **Tulis `konsep/atlas-<judul>.md` sebelum menyentuh bab.** Peta ASCII, tabel zona dengan jarak dari pusat, sistem transportasi (termasuk apa yang sengaja tidak ada), detail sensorium 1–3 nama per zona, tabel pemetaan bab → zona, aturan penulisan.
3. **Buat skala bertingkat per arc.** Arc 1 radius ~10 km (satu sudut kota), arc 2 ~60 km (karesidenan), arc 3 ~200 km (luar sistem). Tulis tabel rute per bab: jarak tempuh + moda.
4. **Jadikan jarak sebagai taruhan, bukan hiasan.** Minimal satu aturan yang mengubah perjalanan jadi keputusan (tidur di jalan memotong sumber daya; tidak ada komunikasi cepat).
5. **Bedah kecil per bab, jangan tulis ulang.** Sisipkan jarak di kalimat pembuka, ganti placeholder generik, tambah satu klausa moda di perpindahan adegan.
6. **Verifikasi**: setiap bab minimal satu nama zona, tidak ada sisa huruf kecil.

Resep lengkap + tabel zona + snippet verifikasi: `references/atlas-geografi-naskah.md`.

---

## Pitfall umum

- **Menambah adegan baru untuk "memperbaiki" pacing.** Biasanya yang kurang bukan adegan, tapi penataan. Pakai bahan yang sudah ada dulu.
- **Menghapus semua retrospeksi.** Satu di awal, satu di akhir, itu struktur.
- **Lupa menyapu jumlah setelah mengubah taruhan.** Ini yang paling sering lolos.
- **Menulis ulang tanpa menyimpan asli.** Selalu `-revisi.md` terpisah.
- **Model berbeda per bab menghasilkan suara goyah.** Setelah menulis naskah panjang per-bab, wajib baca 3 sampel (awal, tengah, akhir) berurutan untuk cek konsistensi suara.
- **Ubah usia protagonis di tengah konsep tanpa propage ke semua bab.** Salinan pertama usia 15, awakening window 12–16, dan dinanya Raka-Nara bergantung angka ini. Usia baru berarti nulis ulang momen inciting incident dan semua referensi ke usia.
- **Bab 1 tanpa konflik nyata = bab 0, bukan bab 1.** Tanda-tandanya: tokoh datang, melakukan hal rutin (melepas, menyalin, menagih), pergi, lalu satu ancaman di ujung. Tidak ada yang gagal, tidak ada yang menolak, tidak ada pilihan sulit. Obatnya: sisipkan satu **pilihan** di tengah bab (ada yang menolak, ada yang minta yang tidak ada di daftar), bukan menambah deskripsi.
- **Sistem kekuatan yang punya angka harus punya aritmatika yang konsisten.** Kalau tokoh abadi 2.200 tahun dan tiap rilisan memotong 1 tahun, dia sudah ~2.200 rilisan — artinya sisa 0. Kalau sisa tinggal sedikit, jelaskan kenapa dulu lambat dan baru sekarang cepat (atau harga per rilisan bervariasi). Pembaca Yan akan menghitung.
- **Dunia baru cuma dideskripsikan, tidak dipertontonkan.** Dunia tanpa kematian wajib punya minimal satu adegan kecil yang menunjukkan implikasinya (rumah 5 generasi satu atap, warisan yang tak pernah pindah, lantai atas untuk yang muda). Tanpa itu, setting terasa tiga kalimat dekorasi.
- Harga yang sudah diumumkan di dalam cerita ikut berubah. Kalau narator bilang "sisa 46 tahun" lalu belakangan "sebenarnya 3", ini boleh — tapi jangan lebih dari sekali per arc, dan harus ada pihak (institusi, pencatat) yang berhak mengoreksi angka itu.
- Angka yang turun tanpa aksi = pembaca kehilangan rasa keagenan. Kalau angka turun cuma karena tokoh berjalan-jalan (bukan karena keputusan), itu terasa seperti dendam narator. Turunkan angka karena **pilihan tokoh**, atau beri pihak luar yang menagih (kantor, pencatat) supaya turunnya punya wajah.
- Tokoh yang sama diklaim dua relasi berbeda di dua bab. Sesi ini: Nara disebut adik Rukmi di bab 7 lalu adik Sira di bab 10. Hanya ketahuan kalau bab dibaca berurutan — audit Langkah 8 wajib sebelum lapor selesai.
- **Baca 10 bab sekaligus sebelum memberi masukan.** User minta "baca bersama sekarang, berikan masukan buat revisinya" — jawabannya bukan ringkasan per bab, tapi daftar revisi berprioritas. Baca semua file dulu (`read_file` per bab), jangan mengarang dari ingatan konsep.
- Semua tokoh pendukung setuju dengan protagonis. Bab 4-5 sesi ini sempat begini: Sira menolak memutuskan, lalu semua orang menerima. Kalau tidak ada yang **menyerang** keputusan protagonis dengan argumen benar, bab itu jadi rapat. Minimal satu tokoh yang menolak dan alasannya tidak bisa dibantah.
- POV narator yang pindah tanpa tanda. Bab 1 versi awal memakai "Raka" di paragraf narasi dan "aku" di dialog batin; konsisten ke satu POV orang ketiga penuh, kecuali dialog.
- **`patch` mode V4A dengan anchor `@@` longgar menaruh teks di AKHIR file.** Terjadi 4× dalam sesi 2026‑11‑25: sisipan mendarat di bawah blok `**Catatan penulis:**` karena anchor hanya menyebut kalimat unik yang ternyata tidak diikuti konteks yang dimaksud. Setelah patch multi-file, **selalu baca ekor file** (`tail -6`) dan pindahkan kalau perlu. Untuk satu-satuan, `mode=replace` dengan kalimat anchor lengkap lebih aman.
- **Nama tempat generik ("jalanan", "pelabuhan", "gudang") = tulisan belum punya koordinat.** Kalau 10 bab berjalan tanpa satu nama zona, pembaca tidak bisa membangun peta mental. Geografi masuk lewat Langkah 9, bukan lewat menambah deskripsi.
- **Harga sistem yang "dibayar tapi tidak terasa" = aturannya belum diuji.** Sesi ini Yan menemukan bahwa aturan "tiap ambilan = kehilangan satu ingatan" dan "arsenal 5 slot, ingatan aktif 24 jam" saling meniadakan: kalau ingatan yang tidak diarsipkan mati sendiri dalam sehari, maka mengarsipkan tidak menambah harga apa pun — hanya menambah daya simpan. Arsenal berubah dari "rem anti-OP" menjadi hadiah. Obatnya bukan menambah aturan baru, tapi mengubah **arah** biayanya: ingatan yang cair balik ke pemiliknya, sehingga tokoh membayar untuk sesuatu yang gagal dia pakai. Uji tiap aturan harga dengan pertanyaan: *kalau tokoh tidak memakai kekuatannya, apakah dia tetap membayar?* Kalau jawabannya tidak, harganya belum nyata.
- **Angka umur yang bisa dihitung pembaca membocorkan rahasia yang mau dibayar belakangan.** "33 tahun di kota, masuk umur 12" + "14 tahun jadi tukang cat" = pembaca tahu dia 45 di bab 1, padahal umur itu atribut bab 10. Buang satu angka, ganti dengan "sejak lama" — dan efek sampingnya bagus: tokoh yang tidak menghitung umurnya sendiri lebih menyakitkan daripada tokoh yang menyebut angka.
- **Kata kunci milik penjahat jangan dipakai narrator/staf lebih dulu.** "Slot kosong" adalah kalimat pembunuh novel itu; kalau ia muncul di kertas kurir di bab 1, waktu antagonis mengucapkannya di bab 4 pembaca cuma mengangguk. Kunci frekuensinya (2× sepanjang novel), dan tolak semua usul staf yang memakainya lebih awal — termasuk usul yang secara dramatis masuk akal.
- **Checklist verifikasi kepala divisi harus dijalankan mesin, bukan diklaim.** `grep -w "aku"` case-sensitive melaporkan 0 padahal ada 1 di awal kalimat — pakai `grep -i` atau `re.findall(r"\baku\b", teks, re.I)` sebelum menyimpulkan gagal. Verifikasi yang salah baca sama merusaknya dengan tidak verifikasi.
- **Aturan yang tidak bisa diuji mesin jangan dimasukkan ke kawalan otomatis.** "Slot kosong hanya bab 4 dan 10" bisa jadi regex dengan daftar bab sah; "target pembaca: buku bukan chapter" tidak bisa — itu ranah penilaian kepala divisi. Memaksakan penilaian ke skrip membuat skrip mengarang.
- **Arsip bisa berisi berkas byte-identik dengan nama versi berbeda.** Sesi ini `arsip/bab-01-v1.md` dan `arsip/bab-01-v2-pra-revisi.md` punya hash sama — tidak jelas mana kanonik, dan "punya versi lama" jadi bohong. Pemeriksa arsip harus membandingkan hash isi, bukan nama berkas.
- **Menulis bab baru tanpa memasang kawalan dulu = kerusakan yang tidak ketahuan.** Kepala divisi bisa menulis 40 bab dengan aturan dilanggar di bab 17 dan tidak ada yang tahu sampai user membaca. Pasang tiga lapis (skrip pemeriksa → pointer di `SOUL.md` kepala → cron dengan tiga cabang bersih/perbaiki/panggil-staf) **sebelum** bab kedua ditulis, bukan sesudah.
- **Nama berkas versi bisa berbohong tentang isinya.** Sesi ini `arsip/bab-01-v1.md` dan `arsip/bab-01-v2-pra-revisi.md` byte-identik — arsip "versi lama" yang sebenarnya salinan. Setelah menyimpan arsip, `md5sum` dan kalau kembar, sisakan satu dengan nama yang jujur (`bab-NN-pra-revisi.md`).
- **Jangan campurkan "belum dipanggil" dengan "gagal".** Saat kepala divisi melapor kemajuan, bab yang belum ditulis bukan pelanggaran aturan. Kawalan melaporkan keadaan; hanya kepala yang boleh memutuskan itu masalah atau bukan.
- **Kepala divisi harus boleh menolak usul stafnya sendiri — termasuk usul yang datang dari driver.** Sesi ini Xiaochen menolak bagian dari rekomendasi Tutu (Reza menulis di koran) karena bertentangan dengan watak tokoh, dan menolak versi "bayar dua kali" dari Yan dengan alasan yang menyangkut pembaca: *"itu bikin pembaca ngitung, bukan ngerasa"*. Kalau brief ke kepala divisi dibuat sedemikian rupa sehingga semua usulan harus diterima, yang keluar adalah penggabungan laporan, bukan kepemimpinan. Minta secara eksplisit satu bagian **"YANG DITOLAK"** di dokumen keputusannya.
- **Target pembaca adalah keputusan, bukan skor yang dikejar.** Tutu memberi dua skor (4,9 web novel / 6,7 sastra lambat) dan menyarankan "pilih". Kepala divisi memilih pembaca buku secara sadar, lalu **hanya memperbaiki pintu masuknya** — 300 kata pertama, satu adegan hampir-menimpa, penutup yang menagih — tanpa membongkar isi. Menuliskan ini sebagai keputusan ("skor 4,9 adalah konsekuensi, bukan cacat") mencegah revisi berikutnya mengejar angka yang salah.
- **Aturan dunia yang saling meniadakan harus diperbaiki dengan mengubah arah biaya, bukan menambah aturan.** Varian yang berhasil di sesi ini: ingatan yang tidak diarsipkan **cair balik ke pemiliknya** setelah 24 jam, sehingga tokoh membayar untuk sesuatu yang gagal dia pakai. Uji: *kalau tokoh tidak memakai kekuatannya, apakah dia tetap membayar?* Kalau tidak, harganya belum nyata — dan arsenal berubah dari rem menjadi hadiah.

---

## Skill terkait

- `gaya-penulis-indonesia` — referensi 8 penulis Indonesia untuk memilih jangkar suara dan menamai masalah prosa. Pakai tabel diagnosanya sebelum masuk ke resep ini.
- `publish-novel-indonesia` — setelah revisi selesai, untuk build ulang PDF/EPUB dan naik ke platform jualan.

**Support file:**
- `scripts/kawal_divisi_naskah.py` — **Langkah 10**: pemeriksa mandiri untuk kepala divisi. Tujuh cek (panjang bab, aturan yang bisa diuji mesin, berkas wajib, duplikat arsip via hash, log keputusan, proses profil macet >15 menit, progres skill) + satu baris PUTUSAN di akhir. Ubah blok `ATURAN`, `PANJANG_*`, dan `WAJIB` sesuai konsep proyek.
- `references/divisi-publisher-naskah.md` — **Langkah 0 versi permanen**: mengubah panel persona jadi divisi tetap dengan kepala divisi (profil penulis) + 3 staf, aturan wilayah, alur audit-dulu, resep brief per staf, dan resep brief "memutuskan bukan menulis" ke kepala divisi.
- `references/panel-review-persona.md` — cara menjalankan/simulasi review Tutu-Yan-Bao, format analisa yang diterima user.
- `references/arc-pendek-10-bab.md` — pola penulisan arc 10 bab berturut-turut, tabel fungsi bab, pitfall aritmatika sistem harga.
- `references/audit-lintas-bab.md` — daftar lubang hasil baca-bersama 10 bab (kontradiksi tokoh, utang tak ditagih, artefak gratis) sebagai contoh output audit Langkah 8.
- `references/perbaikan-lintas-bab.md` — **pasangan audit**: resep perbaikan per jenis lubang (relasi tokoh bentrok, aritmatika, aturan wasit, deus ex machina, utang, lompatan waktu, artefak gratis, protagonis tanpa keinginan, suara seragam, repetisi) + urutan eksekusi 7 langkah. Buka ini setelah audit selesai, sebelum menulis ulang.
- `references/atlas-geografi-naskah.md` — **Langkah 9**: membuat atlas zona (peta ASCII, tabel jarak, sensorium) + skala pergerakan bertingkat per arc, cara menanam nama tempat ke bab yang sudah ada tanpa tulis ulang, snippet verifikasi per-bab.
