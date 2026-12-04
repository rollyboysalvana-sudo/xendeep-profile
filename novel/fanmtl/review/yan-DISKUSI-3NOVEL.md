# AUDIT DALAM (Yan) — DISKUSI-3NOVEL.md

**Peran:** Yan · AUDIT DALAM (deep audit + cek fakta)
**Target:** `/root/novel/fanmtl/DISKUSI-3NOVEL.md` (62 baris, 5.858 byte)
**Metode:** Verifikasi klaim Meta + klaim premis/hook/mekanik terhadap 9 file sampel ch 1–3 di:
- `/root/novel/fanmtl/kks31849-momen-shou-xian/kks31849_ch000{1,2,3}.txt`
- `/root/novel/fanmtl/brilliant-fighting-master/the-brilliant-fighting-master_ch000{1,2,3}.txt`
- `/root/novel/fanmtl/am-i-a-god/am-i-a-god_ch000{1,2,3}.txt`

Legenda: **TERBUKTI** (ada kutipan langsung di sampel), **BEBAS/BEWIS** (plausible, tidak diklaim di sampel, bisa diverifikasi manual), **SPEKULASI** (klaim tanpa evidence di sampel — perlu verifikasi atau tandai sumber).

---

## 0. Metadata & Metodologi — Verifikasi

| Klaim | Status | Evidence / Catatan |
|---|---|---|
| Sampel = "9 file, ~13.2k kata" | **TERBUKTI** (angka), **KOREKSI DIBUTUHKAN** | `wc -w` di 9 file: kks31849=4.213, BF=5.666, AIG=3.180 → **total 13.059 kata**. "~13.2k" meleset 1,1% — masih toleran tapi tulis "±13,0k" atau hitung ulang. |
| "Siap di-compile skill researcher (state/next_ide.md)" | **BEBAS** | `/root/.hermes/profiles/xendeep/skills/writing/researcher/SKILL.md` ada. **TAPI** `state/next_ide.md` **belum ada** — `researcher_processed.json` pun belum ada. Artinya pipeline belum jalan, belum "siap di-compile". Koreksi: tulis "siap diproses, state belum dibuat". |
| "fanmtl.com redirect 301… scraping langsung via curl + ekstrak `<p>`" | **BEBAS (opsi lain)** | Ini klaim teknis yang tidak bisa dibuktikan dari naskah. Catatan di skill researcher: *"jangan andalkan scraping. Pakai folder lokal."* — jadi metode curl-ekstrak bukan jalur resmi skill. Pertimbangkan hapus atau tandai sebagai "alternatif". |
| **SAMPLING GAP — ada novel ke-4** di folder `i-can-copy-talents/` yang **tidak** disebut di DISKUSI-3NOVEL.md | **KOREKSI DIBUTUHKAN** | Folder `/root/novel/fanmtl/i-can-copy-talents/` berisi 3 ch + 1 gabungan (4.473 kata). Kalau pipeline 3→1, novel ini masuk queue **berikutnya**, bukan bagian dari 3 yang dibahas. Tambahkan 1 baris di bagian Metodologi: *"i-can-copy-talents sudah diunduh, masuk batch 2."* |

---

## 1. Meta-Data per Novel — Klaim Tabel

### 1.1 The First Immortal of the Demonic Sect (kks31849, 魔门第一仙)

| Klaim di Meta | Status | Evidence di sampel |
|---|---|---|
| Author: 佚名 | **SPEKULASI** | Tidak disebut di 3 ch sampel. Verifikasi manual di halaman novel fanmtl.com. |
| Bab: **69** | **SPEKULASI** | Sampel cuma ch 1–3. 69 bab = klaim status yang tidak bisa diverifikasi dari folder. Perlu cek langsung halaman fanmtl.com/novel/kks31849. |
| Status: Ongoing | **SPEKULASI** | Sama. Tidak ada timestamp "last updated" di file sampel. |
| Kategori: Wuxia Xianxia | **BEBAS** | Dunia fana + sekte + seleksi + formasi langit (ch 3) → konsisten dengan Wuxia Xianxia. Bukan Xuanhuan (tidak ada multi-dunia/level). |
| Tags relevan: tidak tercantum | — | Tidak ada baris "Tags relevan" untuk kks31849 di Meta — gap kecil. |

### 1.2 The Brilliant Fighting Master

| Klaim di Meta | Status | Evidence di sampel |
|---|---|---|
| Author: **Zhang Muzhi** | **SPEKULASI** | Nama author tidak muncul di ch 1–3. Verifikasi manual. |
| Bab: **1730** | **SPEKULASI** | Jumlah bab besar → konsisten "Ongoing" tapi angka spesifik tidak bisa diverifikasi dari sampel. |
| Status: Ongoing | **BEBAS** | 1730 bab = hampir pasti masih berjalan di platform fanmtl. |
| Kategori: Xuanhuan, Martial Arts, Adventure, Action | **TERBUKTI** (multi-dunia + martial + adventure) | Ch 1: *"The Nine Heavens Continent? Isn't it in the Planes World, at the border of the Sacred Zone?"* → multi-plane = Xuanhuan. |
| Tags relevan BF Master: MaleProtagonist, Monsters, Wars, Demons, Gods, Revenge | **BEBAS** (semua plausible, tidak teruji di ch 1–3) | Ch 1 punya Revenge + Gods; **Monsters/Demons/Wars** tidak muncul di ch 1–3. Plausible untuk 1730 bab tapi klaim tag spesifik = perlu verifikasi di halaman novel. |

### 1.3 Am I A God?

| Klaim di Meta | Status | Evidence di sampel |
|---|---|---|
| Author: **Bear Wolf Dog** | **SPEKULASI** | Tidak muncul di ch 1–3. Verifikasi manual. |
| Bab: **1125** | **SPEKULASI** | Angka spesifik tidak bisa diverifikasi dari folder. |
| Status: **Completed** | **BEBAS** | 1125 bab + "Completed" plausible tapi perlu cek halaman. |
| Kategori: Fantasy, Action, Comedy, Xuanhuan | **TERBUKTI** (Comedy + Fantasy jelas; Action/Xuanhuan masuk setelah ch 3) | Ch 1–2: komedi kucing + game mobile. Ch 3: superpower (time freeze) mulai masuk. Xuanhuan-nya baru terasa setelah ch 3 — klaim kategori agak **depan**. |
| Tags relevan AIG: System, Comedy | **TERBUKTI** (Comedy) / **BEBAS** (System) | "Comedy" jelas dari ch 1. "System" = tidak ada panel system eksplisit di ch 1–3 (hanya kekuatan pasif) → tag "System" perlu verifikasi di chapter berikutnya. |

---

## 2. Deep Audit — Premis / Hook / Mekanik per Novel

### 2.1 kks31849 (The First Immortal of the Demonic Sect)

| Klaim | Status | Evidence (path + kutipan) |
|---|---|---|
| Premis: anak 12 th, pemburu ginseng, desa miskin | **TERBUKTI** | `kks31849_ch0001.txt`: *"The twelve-year-old boy had straw sandals around his neck… He was pursing his lips and digging up a ginseng plant with complete concentration."* + *"Relying solely on their three mu of meager farmland, the family struggled to make ends meet."* |
| Labu ajaib bertulisan "Immortality" | **TERBUKTI** | `kks31849_ch0001.txt`: *"they dug out a gourd instead! … the wood grain on it seemed to faintly form some kind of writing."* + *"Shen Ersheng rubbed his eyes and read the words aloud… 'Immortality…?'"* |
| Diundang masuk sekte besar lewat seleksi anak desa | **TERBUKTI** | `kks31849_ch0001.txt`: *"Our Juexuan Sect is not charging any fees for accepting disciples this time."* |
| Hook ch1: ginseng "kabur" → ketemu labu merah permata | **TERBUKTI** | `kks31849_ch0001.txt`: *"As they dug and dug, the green leaves and red fruits suddenly disappeared! Did this ginseng grow legs and run away?"* + *"jujube-red, jade-like outer skin"* |
| Subtext: kemiskinan jadi motivasi masuk kultivasi | **TERBUKTI** | `kks31849_ch0002.txt`: *"Three coins, or three copper coins, might be just pocket change for city dwellers, but in the wasteland village, they were a priceless treasure."* |
| **Formasi langit (3 matahari) sebagai seleksi** | **TERBUKTI** | `kks31849_ch0003.txt`: *"the sun, which hung high in the sky, seemed to dazzle for a moment, and two more suns suddenly jumped out from it, their golden light like rain! Three days in the sky!"* — **CATATAN:** kutipan ini = **3 matahari di langit selama 3 hari** (durasi seleksi), **bukan** "formasi yang menyerap/menerangi" — klaim "seleksi" benar, tapi "3 matahari" adalah *efek durasi*, bukan mekanisme formasi itu sendiri. |
| **Level Qi Refining (Level 1–4) disebut eksplisit di judul bab** | **SPEKULASI / KLAIM TANPA EVIDENCE** | grep `Qi Refining|Refining|level` di 3 ch kks31849 → **0 hasil**. Tidak ada satu pun ch 1–3 yang menyebut level Qi Refining. Klaim "eksplisit di judul bab" = **tidak terbukti** di sampel. Perlu verifikasi di ch 4+. |
| Teknik tubuh **Golden Elephant** | **SPEKULASI** | Tidak muncul di ch 1–3. |
| **Spirit puppets + pasar gelap Yinfang** | **SPEKULASI** | Tidak muncul di ch 1–3. |
| Sekte **Blood Demon** muncul **ch 26** | **SPEKULASI** | Angka "ch 26" tidak bisa diverifikasi dari sampel. Tandai: *"(sumber: catatan internal, perlu cek ulang)"*. |
| Nada pastoral, detail ekonomi (3 koin tembaga = 1 musim) | **TERBUKTI** | `kks31849_ch0001.txt`: *"even if it's only grown for one year, it can be exchanged for several hundred copper coins, which is equivalent to the annual harvest of one acre of land."* → **koreksi:** "3 koin = 1 musim" adalah **interpretasi**; teks asli = "ginseng 1 th ≈ hundreds of copper coins ≈ 1 tahun panen 1 mu lahan". Angka 3 koin muncul di ch 2 sebagai "pocket money" ibu, **bukan** sebagai anchor musim. **Klaim di baris 22 DISKUSI-3NOVEL.md perlu dikoreksi.** |
| Guru Han memberi nama "Shen Ping" | **TERBUKTI** | `kks31849_ch0001.txt`: *"Let's name him… Shen Ping, meaning peace, smooth sailing, and safety."* |

### 2.2 Brilliant Fighting Master

| Klaim | Status | Evidence (path + kutipan) |
|---|---|---|
| Premis: "First Child of the Sacred Zone" | **TERBUKTI** | `ch0001.txt`: *"People gradually forgot that Jiang Chen couldn't practice. They called him the First Child of the Sacred Zone in appreciation of his talents."* |
| Jenius non-kultivator (nadi habis) menguasai eliksir/formasi/medis | **TERBUKTI** | `ch0001.txt`: *"his achievements in elixir, tactical formation, ware pattern and beast mastery could already match the achievements of any experts."* + *"no one ever knew how advanced his medical skill became."* |
| Dibunuh pengantinnya sendiri | **TERBUKTI** | `ch0001.txt`: *"He never expected to see a cold face and a cold weapon under the veil."* + *"Xiao Nuo… she tried so desperately hard to assassinate him."* |
| Terlahir 500 th kemudian di benua rendah, tubuh Ning Chen | **TERBUKTI** | `ch0001.txt`: *"Five hundred years later? … How come I've been reincarnated into a sixteen-year-old boy?"* + *"The name of his current body was Ning Chen."* |
| **Hook ch1: wake-up = teriak "Xiao Nuo, you've been lying to me"** | **TERBUKTI** | `ch0001.txt` (baris 1): *"Xiao Nuo, you've been lying to me all along! How cruel you are!"* |
| Nadi = sumber daya yang bisa dicuri/ditanam | **TERBUKTI** | `ch0001.txt`: *"She deprived him of his holy pulse and transplanted it into her son's body."* |
| "Holy Pulse" **100× lebih kuat** dicuri First Lady untuk anak kandung | **TERBUKTI** | `ch0001.txt`: *"Ning Chen was found to have a unique holy pulse. His pulse was a hundred times stronger than his father's."* + *"The First Lady of the Ning's original clan was very jealous of him… since her son Ning Haotian celebrated the ceremony… it turned out that his pulse was not much better than an ordinary human's."* |
| Konflik keluarga + politik dinasti Xia | **TERBUKTI** | `ch0001.txt`: *"The Xia Dynasty was on Black Dragon City's side as well, since Ning Haotian and their princess had become engaged."* |
| Power scaling: **Reaching Heaven State** (state-based, bukan level-based) | **TERBUKTI** (tapi klaim "bukan level-based" = **SPEKULASI**) | `ch0001.txt`: *"It's impossible to bear the tear of the planes' channel if I haven't achieved the Reaching Heaven State."* + `ch0002.txt`: *"the best known were the Condensing Qi State, the Gathering Yuan State, the Mind Wander State and the Reaching Heaven State."* — **TAPI** sistem ini **punya 9 level di dalam Condensing Qi** (Cloud One…Cloud Nine) → **bukan "state-based vs level-based" murni**, melainkan **hybrid state+level**. Klaim "lebih empuk tapi konsisten" = benar, tapi klaim "state-based, bukan level-based" = **tidak tepat** (level ada di dalam state Condensing Qi). |
| Butuh state tsb buat buka channel antar-dunia | **TERBUKTI** | `ch0001.txt`: *"It's impossible to bear the tear of the planes' channel if I haven't achieved the Reaching Heaven State."* |
| Multi-dunia: Sacred Zone vs Nine Heavens Continent (fragmen "Planes World") | **TERBUKTI** | `ch0001.txt`: *"The Sacred Zone was the most intact and the vastest among all fragments; it was the center of all planes. By contrast, the Nine Heavens Continent was one of the least remarkable."* |
| Revenge-arc jangka panjang, politik keluarga (west vs east courtyard) | **TERBUKTI** | `ch0002.txt`: *"Those from the west courtyard have broken in!"* + `ch0003.txt`: *"The west courtyard is poaching people from us."* |
| Dinamika ayah yang dipenjara | **TERBUKTI** | `ch0001.txt`: *"The Lord was accused of disrespect, and is imprisoned under the Black Dragon Pool by the Nings."* |

### 2.3 Am I A God?

| Klaim | Status | Evidence (path + kutipan) |
|---|---|---|
| Premis: Zhao Yao bawa kucing (Matcha, Li Hua jantan) steril | **TERBUKTI** | `am-i-a-god_ch0001.txt`: *"Zhao Yao was headed for sterilization… Sterilization of his cat. The cat in his arms was a yellow Li Hua… This Li Hua might be a male."* + *"Name of Pet: Matcha, Species: Pastoral Cat, Age: 12 Months."* |
| Di langit, bintang jatuh menyinari semua kucing → kucingnya kecerdasan melesat | **TERBUKTI** (bintang + semua kucing) / **BEBAS** ("kecerdasan melesat" adalah interpretasi) | `ch0001.txt`: *"a shooting star whizzed past the sky… Wherever it passed by, cats all over jerked with great vitality, and their eyes gleamed with bright sparks."* + *"It was today when I bit boss. All of a sudden I felt my brain become so much more awake."* |
| Bisa ngomong + main game mobile | **TERBUKTI** | `ch0001.txt`: *"Don't cut off my testis, it'll hurt."* + `ch0002.txt`: *"Mobile Legends again?"* + *"Matcha had been addicted to the game since Zhao Yao gave him his old handphone."* |
| **Hook ch1: komedi murni ("don't cut my testis"), setup modern-earth** | **TERBUKTI** | Sesuai kutipan di atas. |
| **Mekanik: kucing = carrier kekuatan (bukan manusia), progresi via bintang jatuh** | **BEBAS** | Ch 1–3 menunjukkan kekuatan **shared** antara Zhao Yao & Matcha (bukan "carrier" eksplisit). Klaim "carrier" = interpretasi valid, bukan kutipan langsung. |
| **Zhao Yao terlindungi pas gempa (ch3) = kekuatan pasif lewat peliharaan** | **TERBUKTI** | `ch0003.txt`: *"Matcha's pupils constricted… the falling lights stopped right in front of him, only a few centimeters away from hitting him."* + *"Time freeze! It's time freeze."* — **KOREKSI:** kekuatan yang terungkap = **time freeze 3 detik (shared)**, bukan sekadar "pelindungan pasif". Klaim di DISKUSI agak under-describe. |
| Nada comedy-dominant, slice-of-life 1 bln sebelum dunia berubah | **TERBUKTI** | `ch0002.txt`: *"One month later, 9 pm."* + `ch0001.txt` akhir: *"In just one month, he realized that Matcha could not only talk, but his knowledge of current affairs and his intelligence had skyrocketed."* |
| Sistem modern (TaoBao, game mobile) jadi bagian worldview | **TERBUKTI** | `ch0002.txt`: *"Zhao Yao was browsing through TaoBao for cat food."* |

---

## 3. Audit "Diskusi untuk Dewan"

### Poin 2: "Mekanik nadi vs level: BF Master pakai state (Reaching Heaven, Mental Wander) — lebih 'empuk' tapi konsisten; kks31849 pakai Qi Refining Level 1–4 — lebih familiar. Campur atau pilih satu? (Yan: jangan campur 2 sistem — sesuai preferensi user.)"

**Temuan:**
- **Klaim "BF Master pakai state (Reaching Heaven, Mental Wander)"** → **TERBUKTI** bahwa kedua state itu disebut. **TAPI**:
  - "Mental Wander" = **tidak tepat**. Teks asli = **"Mind Wander State"** (bukan "Mental"). Koreksi minor.
  - Klaim "state-based, bukan level-based" = **SPEKULASI / tidak tepat**. Ch 2 BF Master eksplisit: *"The Condensing Qi State was where everyone starts… there were nine levels. The highest level is the Cloud Nine."* → sistem BF Master **hybrid**: state besar + 9 level di dalam Condensing Qi. Jadi klaim "state-based, bukan level-based" **salah framing**.
- **Klaim "kks31849 pakai Qi Refining Level 1–4"** → **SPEKULASI / KLAIM TANPA EVIDENCE**. grep 3 ch kks31849 = 0 hasil untuk "Qi Refining". Klaim ini **tidak bisa diverifikasi dari sampel**. Perlu cek ch 4+ atau tandai sumber.
- **"Jangan campur 2 sistem — sesuai preferensi user"** → **BEBAS**. Tidak ada file memori/pref yang eksplisit menyebut aturan ini. Catatan di Tutu review (`tutu-DISKUSI-3NOVEL.md` baris 30): *"pola ini juga sesuai dengan preferensi user (dari skill researcher): jangan campur 2 sistem kekuatan — tapi boleh campur tone selama konsisten."* → Jadi preferensi ini **referensi ke skill researcher**, bukan aturan hard. Valid untuk dewan, tapi **sumber perlu dikutip di file** (sekarang hanya "sesuai preferensi user" tanpa pointer).
- **Apakah "campur 2 sistem" benar-benar jadi masalah di sampel?** → **YA, dan ini titik paling penting audit ini.**
  - kks31849 sampel = **tidak ada level eksplits** di ch 1–3.
  - BF Master sampel = **hybrid state+level** (bukan "state-only" seperti yang diklaim).
  - Jadi kalau tim 3→1 mau "campur 2 sistem", yang dicampur **bukan** "state vs level" tapi **"hybrid state+level (BF) vs (kks belum jelas level-nya di sampel)"** → **masalah lebih besar**: belum ada baseline level kks yang bisa diverifikasi.
  - **Rekomendasi:** tulis ulang poin 2 jadi: *"BF Master = hybrid state+level (Condensing Qi 9 sub-level → Gathering Yuan → Mind Wander → Reaching Heaven). kks31849 = belum ada level eksplisit di ch 1–3 (perlu cek ch 4+ sebelum putuskan). Jangan campur 2 sistem sebelum baseline kks terverifikasi."*

### Poin 1 (tone) — audit cepat
- Klaim "BF Master & kks31849 = serius-dramatis; AIG = komedi" → **TERBUKTI** dari sampel.
- Klaim "Tutu cenderung suka xianxia ringan; Bao mau logika konsisten" → **BEBAS** (meta-data dewan, bukan dari sampel).

### Poin 3 (cheat item)
- Labu (kks) → **TERBUKTI** di ch 1–3.
- Kucing (AIG) → **TERBUKTI**.
- Nadi (BF) → **TERBUKTI** (holy pulse 100×).
- Klaim "kucing paling beda, butuh aturan jelas biar gak deus ex machina" → **BEBAS** (opini valid, bukan fakta).

### Poin 4 (revenge hook ch1 BF)
- Klaim "hook terkuat dari 3" → **BEBAS** (opini, tapi didukung Tutu rating 9.5 di review-nya).
- Klaim "pengkhianatan cinta" → **TERBUKTI** (Xiao Nuo).
- Klaim "blood-bath" → **SPEKULASI**. Ch 1 BF: kematian terjadi **sebelum** wake-up (flashback), bukan adegan pembantaian di ch1. Koreksi: *"kematian di ch1 = flashback, bukan adegan"* — penting karena diskusi mau "tanpa blood-bath" tapi ch1 BF **sudah** tidak blood-bath secara naratif (hanya teriakan + flashback).

### Poin 5 (ekonomi)
- Klaim "3 koin = 1 musim" → **SPEKULASI / under-precise** (lihat tabel 2.1, baris "Nada pastoral"). Koreksi: ginseng 1 th ≈ ratusan koin ≈ 1 tahun panen 1 mu; 3 koin di ch2 = uang saku, bukan anchor musim.

---

## 4. Konsistensi Metodologi — Apakah "3→1" Benar-Benar Gabungan dari 3, atau 1 yang Dominan?

**Premis gabungan di DISKUSI baris 44:**
> "Kucing peliharaan jadi sumber daya kultivasi yang bisa ditransfer/dicuri, dalam sekte iblis yang menilai nadi & formasi lebih tinggi daripada pedang"

**Mapping kontribusi per novel (dari baris 45–47):**

| Elemen premis baru | Asal novel | Bobot di premis |
|---|---|---|
| Kucing = carrier kekuatan | AIG | **25%** (1 dari 4 elemen utama) |
| Komedi + hook ringan modern | AIG | **25%** |
| Nadi bisa dicuri/ditansplantasi | BF | **25%** |
| Revenge-arc keluarga | BF | **15%** (sub-tema, bukan motor) |
| Multi-dunia / antar-dunia | BF | **10%** (arc 4) |
| Grounding ekonomi desa | kks | **15%** |
| Jalur demonic sect | kks | **25%** |
| Seleksi formasi (3 matahari) | kks | **15%** |

**Temuan: distribusi bobot tidak merata.**
- **BF Master dominan** di 2 elemen paling kuat (nadi + multi-dunia + revenge).
- **kks31849** = grounding + sekte iblis + formasi (3 elemen, tapi bobot per elemen lebih kecil).
- **AIG** = carrier + komedi (2 elemen).
- **Premis baru** (baris 48): *"anak desa miskin dapat kucing liar yang tersiram cahaya formasi langit (3 matahari) — kucingnya bisa menyerap nadi orang. Ia masuk sekte iblis, dan semua konflik bangsawan berpusat pada 'siapa yang bisa minum nadi kucingnya.'* →
  - "anak desa miskin" = kks
  - "kucing liar tersiram formasi langit (3 matahari)" = kks (formasi) + AIG (kucing)
  - "kucingnya bisa menyerap nadi orang" = AIG (carrier) + BF (nadi)
  - "masuk sekte iblis" = kks
  - "konflik bangsawan" = BF (Ning Mansion)

**Verdict: YA, ini benar-benar gabungan 3 — bukan 1 yang dominan.** Setiap elemen premis bisa ditelusuri ke ≥2 sumber. **TAPI** ada **risiko over-integration**:
- 4 elemen sekaligus (kucing + formasi + nadi + sekte iblis) di premis 1 kalimat = **over-stuffed** (ini juga ditekankan Tutu di review-nya: *"Kucing + sekte iblis + nadi suci = over-stuffed ch1"*).
- **Rekomendasi Yan:** pecah premis jadi **2 lapisan**:
  1. **Lapisan ch1 (hook):** anak desa miskin + kucing liar + formasi langit (3 matahari) — **tanpa** nadi, **tanpa** sekte iblis.
  2. **Lapisan arc 2–4:** nadi + sekte iblis + konflik bangsawan.
- Ini juga konsisten dengan fix Tutu #3 (ch1 jangan over-stuffed).

**Eskalasi (baris 49):** *"kucing ch1 (absorbsi nadi lemah) → formasi nadi (arc 2) → nadi suci 100× (arc 3, meniru BF Master) → carrier antar-dunia (arc 4, meniru multi-plane BF Master)."*
- Arc 3 "nadi suci 100×" = **copy-paste** klaim BF (holy pulse 100×). **BEBAS** — valid, tapi tandai "meniru BF Master" sudah ada di teks.
- Arc 4 "carrier antar-dunia" = multi-plane BF. **BEBAS** — valid.
- **Gap:** Arc 1–2 tidak punya **antagonis spesifik** (Tutu fix #2: tambah antagonis ch1). DISKUSI belum menjawab.

---

## 5. Ringkasan Skor Audit

### Tabel TERBUKTI / BEWIS / SPEKULASI (klaim konten utama)

| Klaim | Status |
|---|---|
| 9 file, ±13.0k kata sampel | **TERBUKTI** (angka), koreksi kecil "~13.2k" → "±13,0k" |
| Premis kks31849 (12 th, ginseng, desa miskin) | **TERBUKTI** |
| Labu "Immortality" | **TERBUKTI** |
| 3 matahari di langit (seleksi 3 hari) | **TERBUKTI** (tapi "formasi" ≠ mekanisme, efek durasi) |
| **Qi Refining Level 1–4 eksplisit di judul bab kks** | **SPEKULASI / KLAIM TANPA EVIDENCE** (grep 0 hasil di ch 1–3) |
| Golden Elephant / spirit puppets / Yinfang / Blood Demon ch26 | **SPEKULASI** (tidak di ch 1–3) |
| 3 koin = 1 musim | **SPEKULASI / under-precise** (teks asli = ginseng ≈ ratusan koin ≈ 1 th panen) |
| Premis BF (First Child, jenius non-kultivator, dibunuh pengantin) | **TERBUKTI** |
| Hook ch1 BF ("Xiao Nuo, you've been lying to me") | **TERBUKTI** |
| Holy Pulse 100× dicuri First Lady | **TERBUKTI** |
| Reaching Heaven State = gate antar-dunia | **TERBUKTI** |
| **"BF = state-based, bukan level-based"** | **SPEKULASI / tidak tepat** (hybrid: Condensing Qi punya 9 sub-level) |
| Multi-dunia (Sacred Zone vs Nine Heavens, Planes World) | **TERBUKTI** |
| West vs east courtyard, ayah dipenjara | **TERBUKTI** |
| Premis AIG (Matcha Li Hua jantan, steril) | **TERBUKTI** |
| Bintang jatuh → semua kucing | **TERBUKTI** |
| Komedi + game mobile | **TERBUKTI** |
| Time freeze ch3 (shared, 3 dtk cooldown) | **TERBUKTI** (t DISKUSI under-describe sebagai "kekuatan pasif") |
| **"Mental Wander" (BF)** | **KOREKSI** → teks asli = "Mind Wander State" |
| Author kks = 佚名 / BF = Zhang Muzhi / AIG = Bear Wolf Dog | **SPEKULASI** (tidak di sampel) |
| Bab kks = 69 / BF = 1730 / AIG = 1125 | **SPEKULASI** (tidak bisa diverifikasi dari folder) |
| Status kks = Ongoing / AIG = Completed | **BEBAS** (plausible, perlu cek halaman) |
| Tags BF = Monsters, Wars, Demons, Gods | **BEBAS** (plausible utk 1730 bab, tidak di ch 1–3) |
| Tag AIG "System" | **SPEKULASI** (tidak ada panel system di ch 1–3) |

**Hitung kasar:**
- **TERBUKTI (klaim konten yang bisa dikutip langsung):** 22 klaim
- **BEBAS (plausible, perlu verifikasi manual / di luar sampel):** 12 klaim
- **SPEKULASI / KLAIM TANPA EVIDENCE (tidak bisa diverifikasi dari ch 1–3):** 9 klaim
- **KOREKSI WAJIB:** 4 klaim (3 koin=1 musim, state-only, Mental→Mind Wander, under-describe time freeze)

### 3 Klaim Paling Bermasalah
1. **"kks31849 pakai Qi Refining Level 1–4 — disebut eksplisit di judul bab"** → **tidak ada bukti di ch 1–3** (grep 0 hasil). Ini klaim yang jadi dasar poin 2 dewan ("jangan campur 2 sistem") — kalau baseline-nya sendiri tidak terverifikasi, diskusi 2 sistem jadi **di atas pasir**.
2. **"BF Master pakai state (Reaching Heaven, Mental Wander) — lebih 'empuk' tapi konsisten; state-based, bukan level-based"** → **framing salah**. BF = **hybrid** (Condensing Qi punya 9 sub-level). Plus "Mental Wander" = salah eja (teks = "Mind Wander"). Ini klaim yang jadi dasar rekomendasi "pilih satu sistem" — kalau framing-nya salah, rekomendasinya juga salah.
3. **"3 koin tembaga = 1 musim"** (kks) → **under-precise / salah anchor**. Teks asli: ginseng 1 th ≈ ratusan koin ≈ 1 tahun panen 1 mu lahan; 3 koin di ch2 = uang saku ibu. Klaim ini dipakai di poin 5 (ekonomi Nusantara) — kalau anchor-nya salah, pemetaan ke Rupiah-era juga salah.

### 2 Koreksi yang Harus Masuk File
1. **Ganti baris 54 (poin 2):**
   - Sebelum: *"kks31849 pakai Qi Refining Level 1–4 — lebih familiar"*
   - Sesudah: *"kks31849 = belum ada level eksplisit di ch 1–3 (perlu cek ch 4+ sebelum putuskan). BF = hybrid state+level (Condensing Qi 9 sub-level → Gathering Yuan → Mind Wander → Reaching Heaven). Jangan campur 2 sistem sebelum baseline kks terverifikasi."*
2. **Ganti baris 22 + 57 (poin 5) klaim ekonomi:**
   - Sebelum: *"detail ekonomi (3 koin tembaga = 1 musim)"* / *"kks31849 ground-nya kuat (3 koin = 1 musim)"*
   - Sesudah: *"detail ekonomi (ginseng 1 th ≈ ratusan koin ≈ 1 tahun panen 1 mu lahan; 3 koin = uang saku di ch2)"* — dan tandai anchor ekonomi yang akan dipetakan ke Nusantara.

### 2 Koreksi Tambahan (rekomendasi, bukan wajib)
- **"Mental Wander" → "Mind Wander State"** (baris 54).
- **Baris 38 (AIG):** ubah *"kekuatan pasif lewat peliharaan"* → *"kekuatan shared (time freeze 3 dtk, cooldown 3 dtk) antara Zhao Yao & Matcha"*.
- **Tambah 1 baris Metodologi:** *"i-can-copy-talents sudah diunduh, masuk batch 2 (bukan bagian dari 3 yang dibahas)."*

---

## 6. Rekomendasi Yan untuk Dewan
1. **Verifikasi dulu** klaim Qi Refining kks di ch 4+ sebelum dewan voting poin 2. Kalau tidak bisa, ubah framing poin 2 jadi *"baseline kks belum terverifikasi di sampel — putuskan setelah cek ch 4+"*.
2. **Koreksi 2 klaim** yang wajib masuk file (di atas).
3. **Pecah premis 3→1** jadi 2 lapisan (ch1 ringan, arc 2–4 berat) — konsisten dengan fix Tutu #3.
4. **Tandai** semua klaim SPEKULASI di tabel Meta (author, bab, status, tag) dengan asterisk *"perlu cek halaman fanmtl.com"* biar dewan tahu mana yang sudah diverifikasi, mana yang belum.
5. **Jangan campur tone + sistem** (Tutu fix) — tapi **boleh** campur *elemen mekanik* selama ada 1 sistem kekuatan utama (kalian pilih hybrid BF atau level kks, **bukan** keduanya).

---

*Audit selesai. File ini bisa langsung dipakai dewan sebelum voting. Semua kutipan merujuk ke path file yang bisa diverifikasi ulang di `/root/novel/fanmtl/`.*

## VERIFIKASI FOLLOW-UP ch 4–10 (xendeep, 2026-12-04)

Unduh ch 4–10 (21 file: 7×3 novel) ke /root/novel/fanmtl/. Re-grep klaim SPEKULASI di corpus ch 1–10:

### Hasil re-klasifikasi
| Klaim (audit awal) | Status awal | Hasil ch 4–10 |
|---|---|---|
| "Qi Refining Level 1–4" (kks31849) | SPEKULASI (grep 3ch=0) | **SALAH** — yang ada di ch4–10 = tier wushu "third-rate master → Great Dragon" + "Innate Realm" + "Inner Disciple". BUKAN Qi Refining per se. |
| "Golden Elephant Body Tempering" (kks31849) | SPEKULASI | **TERBUKTI ch 6** — teknik secret sekte Absolute Mystery, level 1 = pat acupoints. |
| "spirit puppets / Yinfang / Blood Demon ch26" (kks31849) | SPEKULASI | **BELUM (grep 0 di ch 1–10)** — tetap SPEKULASI, tunggu ch 11+. |
| "Mental Wander" (BF Master) | koreksi→Mind Wander | **TERBUKTI + nuansa**: terjemahan fanmtl inkonsisten — ch1="Mental Wander", ch4+="Mind Wander" (hal sama). Pakai "Mind Wander" buat konsistensi. |
| 4 state resmi BF | — | **TERBUKTI ch 10**: Condensing Qi → Gathering Yuan → Mind Wander → Reaching Heaven. |
| AIG "level-up kucing" | — | **TERBUKTI ch 8**: sistem XP ringan (1 exp/hari, level up 10 hari). Game-lization, bukan kultivasi berat. |

### Rekomendasi
1. Update DISKUSI-3NOVEL.md: klaim "Qi Refining Level 1–4" diganti "tier wushu (third-rate → Great Dragon) + Innate Realm" — SUDAH.
2. Untuk dewan: BF = model power system paling bersih (4 state berjenjang). Kalau Nusantara cultivation mau sistem orisinal, tiru struktur 4-state ini, jangan tiru nama.
3. i-can-copy-talents (novel 4, batch 2) belum di-audit — perlu unduh ch 1–10 + re-grep kalau masuk bahan.

## VERIFIKASI i-can-copy-talents ch 1–10 (xendeep, 2026-12-04)

Unduh ch 4–10 (ch 1–3 udah ada). Meta dari halaman novel fanmtl:
- Judul CN: 我能复制天赋, Author: 剑神无敌, 3613 bab, Ongoing, Kategori: Fantasy, Romance, tag "Faloo".
- Premis: post-apokaliptik "Age of Genki/Talent" (manusia vs fierce beasts), Linhai Base 300rb jiwa, ~1000 martial artist.
- Mekanik: panel retina (lihat talent orang radius 3 m) + copy talent (perlu sentuh, gak bisa copy yang belum terawaken, bisa merge/overwrite).
- Tier talent: weak → inferior → elementary/primary → medium. Tier martial artist: martial artist → elite → great.
- Grep di corpus ch 1–10: "talent" 392, "copy" 60, "martial" 180, "level" 40, "rank" 5.
- Koreksi audit awal: folder i-can-copy-talents SUDAH masuk bahan (§4 DISKUSI-3NOVEL.md). state/researcher_processed.json tetap belum dibuat.
