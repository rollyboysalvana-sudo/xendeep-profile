#!/usr/bin/env python3
"""PABRIK DIVISI — buat divisi baru dalam satu perintah singkat.

Dirancang dari pemakaian nyata: waktu membuat divisi pertama secara manual,
ada 5 titik lambat. Semua sudah diperbaiki di sini.

  1. Harus hafal 8 argumen     -> cukup 1 baris resep: "penerbitan"
  2. Isi bagian ditulis manual -> 80% boilerplate, tinggal isi yang khas
  3. Kloning divisi yang jalan -> `kloning`, ganti kepala/staf saja
  4. Mandat tidak divalidasi   -> ditolak kalau lebih dari satu kalimat
  5. Urutan baca tidak jelas   -> README.md dibuat otomatis

Pakai:
  python3 pabrik_divisi.py resep                    # lihat resep siap pakai
  python3 pabrik_divisi.py buat penerbitan          # 1 perintah, langsung jadi
  python3 pabrik_divisi.py buat penerbitan --kepala Yan
  python3 pabrik_divisi.py kloning penerbitan jadi penerbitan-teknis --kepala Bao
  python3 pabrik_divisi.py daftar
  python3 pabrik_divisi.py periksa penerbitan       # cek kelengkapan + jumlah keputusan
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path("/root")
DAFTAR = ROOT / ".hermes" / "divisi.json"

PROFIL = {"Zork": "default", "Xiaochen": "webtovel", "Yan": "yan",
          "Bao": "bao", "Tutu": "tutu", "Novel": "novel"}

# --------------------------------------------------------------- RESEP
# Resep = jawaban siap pakai untuk 7 bagian kerangka. Sebut nama, sisanya terisi.
# Tambah resep baru di sini ketika sebuah kelas divisi mulai berulang.

RESEP = {
"penerbitan": {
 "nama": "Penerbitan",
 "mandat": "Membawa naskah dari draf sampai bisa dibaca orang lain, tanpa merusak isinya.",
 "kepala": "Xiaochen",
 "staf": [("Yan", "audit logika & konsistensi"),
          ("Bao", "perkayaan mekanik & dunia"),
          ("Tutu", "daya tarik pembaca & kelayakan jual")],
 "pola": "penguji-pencipta-penilai",
 "mutu": ["naskah selesai sesuai jumlah bab yang dijanjikan",
          "tidak ada aturan dunia yang saling meniadakan",
          "setiap bab punya satu hal yang berubah di dunia luar",
          "berkas akhir bisa dibuka di perangkat pembaca",
          "layak jual dinyatakan oleh penilai pasar, bukan oleh penulisnya"],
},
"riset-pasar": {
 "nama": "Riset Pasar",
 "mandat": "Menemukan peluang yang benar-benar ada, sebelum satu kata pun ditulis.",
 "kepala": "Yan",
 "staf": [("Bao", "riset sumber & pesaing"),
          ("Tutu", "uji selera pembaca"),
          ("Xiaochen", "tulis laporan riset")],
 "pola": "riset-bangun-uji",
 "mutu": ["tiap klaim punya sumber yang bisa dibuka",
          "perbedaan fakta dan tafsiran ditandai",
          "ukuran pasar disebut angkanya, bukan 'besar'",
          "peluang yang ditolak dicatat beserta alasannya",
          "laporan bisa dipakai tanpa bertanya ke penulisnya"],
},
"teknis": {
 "nama": "Teknis",
 "mandat": "Menjaga sistem tetap hidup, aman, dan cukup ringan untuk perangkat yang dipakai.",
 "kepala": "Zork",
 "staf": [("Yan", "periksa risiko & batas sistem"),
          ("Bao", "usul cara yang lebih ringan"),
          ("Novel", "dokumentasi prosedur")],
 "pola": "riset-bangun-uji",
 "mutu": ["perubahan bisa dibatalkan",
          "ada cadangan sebelum mengubah",
          "tidak ada kredensial tertulis terbuka",
          "perubahan diuji, bukan diasumsikan",
          "prosedur bisa diikuti orang lain tanpa bertanya"],
},
"dukungan": {
 "nama": "Dukungan",
 "mandat": "Menjawab masalah pengguna dengan jujur dan mencatat polanya untuk diperbaiki.",
 "kepala": "Tutu",
 "staf": [("Xiaochen", "siapkan jawaban & penjelasan"),
          ("Yan", "periksa kebenaran jawaban"),
          ("Bao", "cari akal-akalan yang lebih sederhana")],
 "pola": "luar-dalam-jembatan",
 "mutu": ["pengguna dapat jawaban yang bisa langsung dipakai",
          "jawaban tidak menjanjikan yang belum pasti",
          "keluhan berulang dicatat, bukan dijawab satu-satu",
          "kesalahan sendiri diakui, tidak dialihkan",
          "waktu jawab pertama diukur"],
},
"kualitas": {
 "nama": "Kualitas",
 "mandat": "Menolak yang belum layak sebelum sampai ke pengguna.",
 "kepala": "Yan",
 "staf": [("Tutu", "nilai dari sisi pengguna"),
          ("Bao", "cari kasus yang belum diuji"),
          ("Novel", "catat temuan & tindak lanjut")],
 "pola": "penguji-pencipta-penilai",
 "mutu": ["tiap temuan punya langkah ulang yang bisa dijalankan",
          "temuan dipisah kritis dan kosmetik",
          "yang ditolak diberi alasan dan jalan keluar",
          "pemeriksaan ulang dilakukan setelah perbaikan",
          "lolos uji dinyatakan tertulis, bukan lisan"],
},
}

# --------------------------------------------------------------- BAGIAN TETAP
# Sama untuk semua divisi. Tidak perlu diisi ulang tiap kali.

WEWENANG_TETAP = [
    "memutuskan hasil mana yang dipakai",
    "menolak hasil staf yang belum layak",
    "menentukan urutan pengerjaan",
    "memanggil staf sesuai kebutuhan",
]

NAIK_USER_TETAP = [
    "mengubah mandat divisi",
    "mengeluarkan biaya",
    "menambah atau mengurangi staf",
    "menjanjikan sesuatu ke pihak luar",
]

ESKALASI_STAF_TETAP = [
    "tugas keluar dari wilayahnya",
    "tidak yakin apa yang diminta",
    "menemukan hal yang membatalkan rencana",
    "butuh keputusan yang bukan wewenangnya",
]

ESKALASI_KEPALA_TETAP = [
    "keputusan mengubah mandat divisi",
    "butuh biaya atau akses baru",
    "dua staf buntu dan tidak bisa didamaikan",
    "hasil menyimpang dari yang dijanjikan ke user",
]

LARANGAN_STAF_TETAP = [
    "memutuskan mutu akhir (itu wewenang kepala)",
    "bicara langsung ke user (kecuali dipanggil)",
    "mengerjakan wilayah staf lain",
    "menyembunyikan kegagalan",
]

PATOKAN_BAIK = [
    "tiap perintah punya keluaran yang bisa ditunjuk",
    "tiap pekerjaan punya nama yang mengerjakan",
    "yang gagal dicatat, bukan dihapus",
    "hasil diperiksa sebelum diserahkan",
]

POLA = {
 "penguji-pencipta-penilai": {
    "ket": "Satu menguji, satu mencipta, satu menilai dari sisi pengguna.",
    "cocok": "Divisi yang menghasilkan karya.",
    "risiko": "Pencipta dan penilai bisa buntu kalau kepala tidak memutuskan.",
    "alur_staf": "masing-masing bekerja di wilayahnya, tidak menunggu yang lain",
    "alur_periksa": "kepala mengumpulkan tiga hasil, mencari yang bertentangan, memutuskan",
 },
 "riset-bangun-uji": {
    "ket": "Satu mencari bahan, satu membangun, satu menguji hasil.",
    "cocok": "Divisi teknis dan riset.",
    "risiko": "Penguji dianggap penghalang kalau tidak diberi wewenang menolak.",
    "alur_staf": "riset dulu, hasil riset jadi bahan yang membangun",
    "alur_periksa": "penguji menguji hasil, kepala memutuskan lolos atau ulang",
 },
 "luar-dalam-jembatan": {
    "ket": "Satu membaca dunia luar, satu mengerjakan inti, satu menjembatani.",
    "cocok": "Divisi layanan.",
    "risiko": "Jembatan menyaring terlalu banyak sampai masalah tidak sampai ke inti.",
    "alur_staf": "yang membaca luar mengumpulkan, inti mengolah, jembatan menyampaikan",
    "alur_periksa": "kepala memeriksa tidak ada masalah yang hilang di tengah",
 },
}


def muat():
    if DAFTAR.exists():
        return json.loads(DAFTAR.read_text())
    return {"divisi": {}}


def simpan(d):
    DAFTAR.parent.mkdir(parents=True, exist_ok=True)
    DAFTAR.write_text(json.dumps(d, ensure_ascii=False, indent=1))


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


def validasi_mandat(m):
    """Satu kalimat. Dua kalimat = dua divisi."""
    if not m or len(m) < 20:
        return "mandat terlalu pendek — jelaskan untuk apa divisi ini ada"
    if m.count(".") > 1 or (" dan " in m.lower() and "," in m):
        return ("mandat lebih dari satu kalimat — berarti itu dua divisi. "
                "Pecah jadi dua divisi terpisah.")
    return None


def tulis(kunci, cfg):
    d = ROOT / kunci
    (d / "STAFF").mkdir(parents=True, exist_ok=True)
    nama = cfg["nama"]
    kepala = cfg["kepala"]
    staf = cfg["staf"]
    pola = POLA[cfg["pola"]]
    U = slug(nama).upper()

    alur = f"""user beri arah
  -> {kepala} susun rencana, bagi tugas, sebut tenggat
  -> {pola['alur_staf']}
  -> {pola['alur_periksa']}
  -> {kepala} catat keputusan di LOG-KEPUTUSAN.md
  -> {kepala} lapor ke user"""

    peran = ["| Asisten | Wilayah | Yang TIDAK dikerjakan |", "|---|---|---|"]
    peran.append(f"| **{kepala}** | memutuskan, periksa akhir, lapor user "
                 f"| mengerjakan semua sendiri |")
    for n, p in staf:
        peran.append(f"| {n} | {p} | keluar wilayah, memutuskan mutu akhir |")

    doc = f"""# DIVISI {U}

Kepala: **{kepala}** · Pola: **{cfg['pola']}**
Dibuat {time.strftime('%d/%m/%Y')} dari resep **{cfg.get('resep','manual')}**

---

## 1. MANDAT

> {cfg['mandat']}

Kerja yang tidak bisa masuk kalimat ini bukan kerja divisi ini.

## 2. BATAS KEWENANGAN

**{kepala} memutuskan sendiri:**
{chr(10).join('  - ' + x for x in WEWENANG_TETAP)}

**Naik ke user:**
{chr(10).join('  - ' + x for x in NAIK_USER_TETAP)}

Zork di luar rantai komando — menyediakan alat dan mengawasi, tidak menyuruh staf.

## 3. PERAN

```
        USER
          |
     [  ZORK  ]  alat & pengawasan
          |
     [ {kepala.upper()} ]  KEPALA
          |
   {' + '.join('['+n+']' for n, _ in staf)}
```

{chr(10).join(peran)}

Keluar wilayah = usulan diabaikan.

## 4. ALUR KERJA

```
{alur}
```

## 5. STANDAR MUTU

{chr(10).join('  ' + str(i+1) + '. ' + x for i, x in enumerate(cfg['mutu']))}
{chr(10).join('  ' + str(len(cfg['mutu'])+i+1) + '. ' + x for i, x in enumerate(PATOKAN_BAIK))}

Yang berwenang menolak: **{kepala}**. Kalau tidak menolak, hasil dianggap
layak — dan {kepala} yang menanggung akibatnya.

## 6. ESKALASI

**Staf berhenti dan bertanya kalau:**
{chr(10).join('  - ' + x for x in ESKALASI_STAF_TETAP)}

**{kepala} naik ke user kalau:**
{chr(10).join('  - ' + x for x in ESKALASI_KEPALA_TETAP)}

## 7. PENCATATAN

| Yang dicatat | Berkas | Pembaca |
|---|---|---|
| keputusan {kepala} | `LOG-KEPUTUSAN.md` | user, {kepala} |
| tugas & status | `PAPAN-{U}.md` | semua |
| hasil kerja staf | `STAFF/` | {kepala}, user |
| aktivitas asisten | `/root/aktivitas_asisten.py` | user |

## 8. CARA MEMANGGIL

```bash
{chr(10).join(f"/opt/hermes-agent/bin/hermes -p {PROFIL.get(n,'default')} -z \"<brief>\"" for n, _ in staf)}

# Zork memanggil kepala, bukan staf
/opt/hermes-agent/bin/hermes -p {PROFIL.get(kepala,'default')} -z "<brief>"
```

Brief wajib memuat: berkas yang dibaca (jalur persis), apa dikerjakan,
apa yang TIDAK boleh, format keluaran, tempat menulis hasil.

## 9. RISIKO

{pola['risiko']}

**Tanda divisi ini gagal:**
- {kepala} mengerjakan semua sendiri, staf jadi hiasan
- Tidak ada staf yang pernah menolak apa pun
- `LOG-KEPUTUSAN.md` kosong setelah sebulan
- User harus bertanya "sedang apa" untuk tahu keadaan
"""
    (d / f"DIVISI-{U}.md").write_text(doc, encoding="utf-8")

    papan = f"""# PAPAN — DIVISI {U}

Kepala: {kepala}

## Menunggu Keputusan

| # | Tugas | Dari | Menunggu |
|---|---|---|---|
| — | _(kosong)_ | | |

## Dikerjakan

| # | Tugas | Siapa | Mulai | Batas |
|---|---|---|---|---|
| — | _(kosong)_ | | | |

## Menunggu Periksa

| # | Tugas | Siapa | Hasil di |
|---|---|---|---|
| — | _(kosong)_ | | |

## Disetujui

| # | Tugas | Siapa | Tanggal |
|---|---|---|---|
| — | _(kosong)_ | | |

## Ditolak / Ditunda

| # | Tugas | Alasan |
|---|---|---|
| — | _(kosong)_ | |

Tugas tanpa nama tidak akan dikerjakan.
"""
    (d / f"PAPAN-{U}.md").write_text(papan, encoding="utf-8")

    (d / "LOG-KEPUTUSAN.md").write_text(f"""# LOG KEPUTUSAN — {U}

Kepala: {kepala}

## Format

```
### [tanggal] — [judul]
Masalah   : apa yang harus diputuskan
Usulan    : dari siapa, apa
Keputusan : diambil apa
Alasan    : kenapa ini, bukan yang lain
Dampak    : ke bagian mana
Ditolak   : apa yang tidak dipakai, kenapa
```

_(belum ada keputusan)_
""", encoding="utf-8")

    for n, p in staf:
        (d / "STAFF" / f"{slug(n)}.md").write_text(f"""# BRIEF — {n}

Divisi {U} · Kepala {kepala}
Wilayah: **{p}**

## Kerjakan

Hanya di wilayahmu. Keluar wilayah = tolak dan lapor ke {kepala}.

## Jangan kerjakan

{chr(10).join('  - ' + x for x in LARANGAN_STAF_TETAP)}

## Cara melapor

Ke {kepala}, bukan user. Format: temuan, bukti, usulan.
Jangan cuma bilang "ini lemah" — sebut apa, di mana, kenapa, ganti apa.

## Berhenti dan tanya kalau

{chr(10).join('  - ' + x for x in ESKALASI_STAF_TETAP)}

## Progres skill

```bash
/root/.venv-pdf/bin/python /root/katalog_skill.py catat {n} <skill> "sub:skor,sub:skor"
/root/.venv-pdf/bin/python /root/swot.py tambah {n} W "..." --bobot 5 --skill <skill> --bukti "..."
/root/.venv-pdf/bin/python /root/swot.py arah {n}
```

Catat hanya yang benar-benar dikerjakan. Nol lebih baik daripada angka bohong.
""", encoding="utf-8")

    (d / "README.md").write_text(f"""# Divisi {nama}

Kepala: {kepala} · Staf: {', '.join(n for n, _ in staf)}

## Urutan baca

1. **DIVISI-{U}.md** — mandat, batas, peran, alur, mutu. Baca ini dulu.
2. **PAPAN-{U}.md** — sedang apa sekarang.
3. **LOG-KEPUTUSAN.md** — kenapa keputusan diambil begitu.
4. **STAFF/** — brief per staf.

## Perintah cepat

```bash
/root/.venv-pdf/bin/python /root/pabrik_divisi.py periksa {slug(nama)}
cat /root/{kunci}/PAPAN-{U}.md
/opt/hermes-agent/bin/hermes -p {PROFIL.get(kepala,'default')} -z "<brief>"
```

## Kalau perlu divisi baru yang mirip

```bash
/root/.venv-pdf/bin/python /root/pabrik_divisi.py kloning {slug(nama)} jadi <nama-baru> --kepala <nama>
```
""", encoding="utf-8")
    return d


def cmd_resep():
    print("RESEP SIAP PAKAI\n")
    for k, v in RESEP.items():
        print(f"{k}")
        print(f"  nama    : {v['nama']}")
        print(f"  mandat  : {v['mandat']}")
        print(f"  kepala  : {v['kepala']}")
        print(f"  staf    : {', '.join(f'{n} ({p})' for n, p in v['staf'])}")
        print(f"  pola    : {v['pola']}")
        print()
    print("Pakai: pabrik_divisi.py buat <resep> [--kepala X]")
    return 0


def cmd_buat(resep, kepala_override=None):
    if resep not in RESEP:
        print(f"resep tidak ada: {resep}")
        print(f"pilihan: {', '.join(RESEP)}")
        return 1
    r = dict(RESEP[resep])
    if kepala_override:
        r["kepala"] = kepala_override

    salah = validasi_mandat(r["mandat"])
    if salah:
        print(f"mandat ditolak: {salah}")
        return 1

    kunci = f"divisi-{slug(r['nama'])}"
    d = muat()
    if kunci in d["divisi"]:
        print(f"sudah ada: {kunci}. Pakai kloning atau hapus dulu.")
        return 1

    r["resep"] = resep
    tulis(kunci, r)
    d["divisi"][kunci] = {
        "nama": r["nama"], "kepala": r["kepala"],
        "staf": [n for n, _ in r["staf"]], "pola": r["pola"],
        "mandat": r["mandat"], "resep": resep,
        "dibuat": time.strftime("%Y-%m-%d %H:%M"),
        "direktori": str(ROOT / kunci),
    }
    simpan(d)
    print(f"OK {kunci}  (1 perintah, {len(r['staf'])} berkas staf + 4 berkas inti)")
    print(f"  baca dulu: {ROOT/kunci}/README.md")
    return 0


def cmd_kloning(sumber, _, tujuan, kepala=None):
    d = muat()
    ks = f"divisi-{slug(sumber)}"
    if ks not in d["divisi"]:
        print(f"tidak ada: {ks}")
        return 1
    src = d["divisi"][ks]
    kt = f"divisi-{slug(tujuan)}"
    if kt in d["divisi"]:
        print(f"sudah ada: {kt}")
        return 1

    cfg = {
        "nama": tujuan.replace("-", " ").title(),
        "mandat": f"Divisi {tujuan} — ubah mandat ini dulu sebelum dipakai.",
        "kepala": kepala or src["kepala"],
        "staf": [(n, "sesuaikan wilayah") for n in src["staf"]],
        "pola": src["pola"],
        "mutu": ["sesuaikan standar mutu dengan kebutuhan divisi ini"],
        "resep": f"kloning dari {sumber}",
    }
    tulis(kt, cfg)
    d["divisi"][kt] = {
        "nama": cfg["nama"], "kepala": cfg["kepala"],
        "staf": [n for n, _ in cfg["staf"]], "pola": cfg["pola"],
        "mandat": cfg["mandat"], "resep": f"kloning:{sumber}",
        "dibuat": time.strftime("%Y-%m-%d %H:%M"),
        "direktori": str(ROOT / kt),
    }
    simpan(d)
    print(f"OK {kt} (kloning dari {ks})")
    print("  WAJIB diubah: mandat, wilayah staf, standar mutu")
    return 0


def cmd_daftar():
    d = muat()
    if not d["divisi"]:
        print("belum ada divisi. Mulai: pabrik_divisi.py buat penerbitan")
        return 0
    for k, v in d["divisi"].items():
        print(f"{k:28} kepala {v['kepala']:10} "
              f"staf {len(v['staf'])}  resep {v.get('resep','-')}")
    return 0


def cmd_periksa(nama):
    d = muat()
    k = f"divisi-{slug(nama)}"
    if k not in d["divisi"]:
        print(f"tidak ada: {k}")
        return 1
    dir_ = Path(d["divisi"][k]["direktori"])
    U = slug(d["divisi"][k]["nama"]).upper()
    wajib = [f"DIVISI-{U}.md", f"PAPAN-{U}.md", "LOG-KEPUTUSAN.md",
             "README.md", "STAFF"]
    print(f"PERIKSA {k}")
    kurang = 0
    for w in wajib:
        ok = (dir_ / w).exists()
        print(f"  {'OK    ' if ok else 'HILANG'} {w}")
        if not ok:
            kurang += 1
    log = dir_ / "LOG-KEPUTUSAN.md"
    if log.exists():
        n = log.read_text().count("### [")
        print(f"  keputusan tercatat: {n}")
        if n == 0:
            print("  -> belum ada keputusan. Divisi mungkin belum dipakai.")
    print(f"  {'LENGKAP' if kurang == 0 else f'KURANG {kurang} berkas'}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    c = sys.argv[1]
    a = sys.argv[2:]

    def opt(n, d=None):
        return a[a.index(n) + 1] if n in a else d

    if c == "resep":
        sys.exit(cmd_resep())
    elif c == "buat" and a:
        sys.exit(cmd_buat(a[0], opt("--kepala")))
    elif c == "kloning" and len(a) >= 3:
        sys.exit(cmd_kloning(a[0], a[1], a[2], opt("--kepala")))
    elif c == "daftar":
        sys.exit(cmd_daftar())
    elif c == "periksa" and a:
        sys.exit(cmd_periksa(a[0]))
    else:
        print(__doc__)
        sys.exit(1)
