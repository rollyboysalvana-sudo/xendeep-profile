# Atlas Geografi Naskah: Peta Besar + Pergerakan Melebar

Sesi 2026‑11‑25, *Pembebas Abadi*. User: *"agar lebih realistis, nama tempat dan situasi buat dalam satu map besar tapi detail di kejadian bergerak di daerah yang luas"* lalu *"pergerakan tokoh juga akan semakin jauh dan luas"*.

Dua permintaan ini satu paket: **peta statis** (nama zona konsisten) + **skala yang membesar per arc** (jarak jadi taruhan).

---

## Kapan dipakai

- Naskah sudah 10+ bab tapi tempat masih disebut generik ("jalanan", "pelabuhan", "gudang").
- User minta "lebih realistis" — jawabannya biasanya **toponimi**, bukan ubah genre. Tanya dulu: dunia nyata, dunia fiksi ber-atlas, atau tanpa nama tempat. Jangan asumsi.
- Bab-bab mulai saling bertabrakan karena tokoh seolah teleportasi.
- Arc berikutnya harus lebih besar dari arc sebelumnya.

---

## Langkah 1: Tulis atlas SEBELUM menyentuh bab

File: `/root/novel/konsep/atlas-<judul>.md`. Isi minimal:

1. **Peta ASCII kasar** — laut, kanal, zona, arah mata angin.
2. **Tabel zona** dengan kolom: kode (Z1, Z2…), nama, isi, **jarak dari pusat**.
3. **Sistem transportasi** — apa yang ada dan apa yang sengaja tidak ada. (Di sesi ini: hanya perahu dayung & kaki, karena bensin tak menyala. Batasan ini yang membuat jarak terasa.)
4. **Detail per zona** — 1–3 nama tempat konkret per zona (Gang Lampu Kuning, Parit Tua, Jembatan Besi Mati) + satu sensorium tiap zona (bau, suara, cahaya).
5. **Institusi & fenomena** — di mana markasnya, atau apakah markasnya sengaja tidak ada. ("Kantor Pajak Jiwa tidak punya kantor karena kantor butuh alamat, dan alamat butuh nama." Ini detail murah yang menaikkan realisme banyak.)
6. **Tabel pemetaan bab → zona.**
7. **Aturan penulisan** (lihat bawah).

---

## Langkah 2: Skala pergerakan bertingkat per arc

Ini bagian yang user minta eksplisit. Jangan buat peta yang sama untuk seluruh novel — buat **tiga peta bersarang**:

| Arc | Radius | Cakupan | Fungsi |
|---|---|---|---|
| 1 | ~10 km | satu sudut kota | tokoh dikenal sebagai individu |
| 2 | ~60 km | satu karesidenan | tokoh dipanggil dari luar, tak bisa bolak-balik |
| 3 | ~200 km | luar karesidenan | tokoh keluar dari sistem |

Untuk tiap arc, tulis **tabel rute per bab**: bab → rute → jarak tempuh → moda. Total jarak arc 1 di sesi ini ~30–40 km; itu terasa luas tanpa keluar dari satu kota.

Aturan tambahan yang membuat jarak jadi taruhan, bukan hiasan:

- **Tidur di jalan = kehilangan sumber daya.** Di sesi ini: tidur di jalan memotong satu tahun umur. Satu kalimat aturan ini mengubah semua perjalanan jadi keputusan.
- **Tidak ada komunikasi cepat.** Kabar datang lewat orang yang berjalan; "kantor sudah tahu" berarti sudah ada yang jalan tiga hari.
- **Zona rahasia tidak punya koordinat.** Gudang Rak & Gudang Asal tidak di peta besar — hanya bisa ditemukan lewat orang yang pernah ke sana.

---

## Langkah 3: Tanam nama ke bab — jangan tulis ulang bab

Revisi toponimi itu **bedah kecil**, bukan tulis ulang. Di sesi ini 10 bab / 10.766 kata diubah tanpa menambah satu adegan.

Pola yang dipakai, urut kemunculan:

1. **Kalimat pertama bab** → sisipkan asal + jarak. `"Sira kembali ke rumah Sukma"` → `"Sira mendayung empat jam dari Kanal Besar ke Pelabuhan Timur, dengan tabut kosong diikat di buritan."`
2. **Placeholder generik** → ganti jadi nama zona. `"jalanan"` → `"Gang Lampu Kuning"`, `"gudang"` → `"Gudang Utara"`.
3. **Perpindahan antar adegan** → tambah satu klausa moda + jam. `"Pagi berikutnya, Sira naik ke lantai empat"` → `"Pagi berikutnya, dia berjalan enam kilometer balik ke Kota Atas. Kakinya sudah kapalan."`
4. **Ekor bab** → satu kalimat tentang air atau lampu berkedip (penanda kota tenggelam).

Yang **jangan** dilakukan: jangan menulis paragraf eksposisi geografi. Nama tempat dibaca sekali, pembaca paham. Kalau perlu dijelaskan, satu klausa cukup.

---

## Verifikasi wajib

Setiap bab harus punya minimal satu nama tempat, dan tidak boleh ada sisa huruf kecil yang lolos:

```bash
cd /root/novel/naskah/<judul>
for f in bab*.md; do
  printf "%-10s %5s kata  " "$f" "$(wc -w < $f)"
  n=$(grep -o "Kota Atas\|Kota Bawah\|Pelabuhan Timur\|Pelabuhan Selatan\|Kanal Besar\|Parit Tua\|Danau Lambak\|Jembatan Besi Mati\|Gudang Utara\|Gudang Rak\|Pasar Bawah\|Gang Lampu Kuning" "$f" | sort -u | tr '\n' ',')
  echo "${n:-TANPA NAMA}"
done
echo "TOTAL $(cat bab*.md | wc -w)"

# sisa versi huruf kecil setelah sed -i global
grep -n "gudang utara\|pelabuhan timur\|gudang rak\|pelabuhan selatan" bab*.md
```

Kalau ada baris `TANPA NAMA`, baca bab itu dan cari adegan pertama — biasanya kalimat pembuka yang cuma bilang "Sira kembali ke gudang".

---

## Pitfall

- **`patch` mode V4A menaruh teks di AKHIR file kalau anchor `@@` tidak persis.** Terjadi 4× dalam satu sesi: teks sisipan mendarat di bawah blok `**Catatan penulis:**`. Selalu baca ulang ekor file setelah patch multi-file; kalau nyasar, pindahkan dengan `patch` replace biasa. Untuk satu-satuan, `mode=replace` dengan kalimat anchor lengkap lebih aman daripada patch multi-file.
- **`sed -i` global untuk mengganti kapitalisasi** jalan untuk "pelabuhan timur" → "Pelabuhan Timur", tapi sisa bentuk lain (mis. "di gudang rak" vs "ke gudang rak") lolos. Sapu dengan `grep` dua arah: bentuk kecil DAN bentuk besar.
- **Nama tempat berlebihan di satu bab.** Kalau satu bab menyebut enam zona dalam satu adegan, pembaca kehilangan koordinat. Satu bab = satu sampai tiga nama.
- **Atlas tanpa table pemetaan bab** = nama dipakai tidak konsisten dengan konsep. Tulis tabelnya di atlas, bukan di kepala.
- **Jangan ubah genre untuk "realistis."** User minta nama tempat, bukan pindah ke dunia nyata. Tanya dulu dengan tiga opsi (nyata / fiksi ber-atlas / tanpa toponimi). Sesi ini user pilih dunia fiksi ber-atlas — kalau diasumsikan "Jakarta nyata", 10 bab harus dirombak.
