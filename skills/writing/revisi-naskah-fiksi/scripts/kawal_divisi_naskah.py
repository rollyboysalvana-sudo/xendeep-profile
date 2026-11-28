#!/usr/bin/env python3
"""Kawalan divisi naskah — pemeriksa mandiri untuk kepala divisi.

Bukan untuk driver. Kepala divisi menjalankan ini sendiri sebelum
menyerahkan hasil ke user. Membaca keadaan dari BERKAS, bukan dari
laporan siapa pun.

Cek tujuh hal:
  1. Semua bab ada + panjang dalam target
  2. Aturan yang bisa diuji mesin tidak dilanggar
  3. Berkas wajib lengkap
  4. Arsip tidak berisi duplikat (bandingkan HASH, bukan nama)
  5. Log keputusan terisi
  6. Tidak ada proses profil yang macet >15 menit
  7. Progres skill tiap profil

Pakai:
  python3 kawal_divisi_naskah.py                     # periksa
  python3 kawal_divisi_naskah.py --json              # data mentah
  python3 kawal_divisi_naskah.py --novel /path       # direktori lain

Ubah ATURAN dan WAJIB sesuai konsep proyek.
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

NOVEL = Path("/root/novel/sang-penimpa")
HOME = Path.home() / ".hermes"
PROF = {
    "Zork": HOME,
    "Xiaochen": HOME / "profiles/webtovel",
    "Yan": HOME / "profiles/yan",
    "Bao": HOME / "profiles/bao",
    "Tutu": HOME / "profiles/tutu",
    "Novel": HOME / "profiles/novel",
}

# --- aturan yang BISA diuji mesin. Yang tidak bisa, jangan dimasukkan.
ATURAN = [
    {
        "nama": "kata-kunci-antagonis",
        "pola": r"slot\s+kosong",
        "boleh_di": {4, 10},          # hanya bab ini
        "pesan": "'slot kosong' hanya boleh di bab 4 dan 10",
    },
    {
        "nama": "frekuensi-aku",
        "pola": r"\baku\b",
        "maks_per_bab": 1,            # narasi 'dia', 'aku' hanya di dialog
        "pesan": "kata 'aku' maksimal 1x per bab",
    },
    {
        "nama": "bocor-umur",
        "pola": r"\b(14 tahun|45 tahun|umur 45)\b",
        "larang": True,
        "pesan": "angka yang membocorkan umur rahasia",
    },
]

PANJANG_MIN = 1800
PANJANG_MAKS = 2200

WAJIB = ["KONSEP.md", "OUTLINE-bab-01-10.md", "KEPUTUSAN-KEPALA.md"]


def jam(ts):
    return time.strftime("%d/%m %H:%M", time.localtime(ts))


def bab_ada(novel):
    hasil = []
    for f in sorted(novel.glob("bab-*.md")):
        m = re.search(r"bab-(\d+)", f.name)
        if not m:
            continue
        teks = f.read_text(encoding="utf-8")
        hasil.append({
            "no": int(m.group(1)),
            "berkas": f.name,
            "kata": len(teks.split()),
            "diubah": f.stat().st_mtime,
            "teks": teks,
        })
    return hasil


def cek_arsip(novel):
    arsip = novel / "arsip"
    if not arsip.exists():
        return {"ada": False, "duplikat": [], "jumlah": 0}
    # hash isi, bukan nama: nama versi berbeda bisa byte-identik
    seen, dup = {}, []
    for f in sorted(arsip.glob("*.md")):
        h = hash(f.read_bytes())
        if h in seen:
            dup.append([seen[h], f.name])
        else:
            seen[h] = f.name
    return {"ada": True, "duplikat": dup, "jumlah": len(seen)}


def cek_aturan(babs):
    temuan = []
    for b in babs:
        for a in ATURAN:
            m = re.findall(a["pola"], b["teks"], re.I)
            if not m:
                continue
            if "boleh_di" in a and b["no"] in a["boleh_di"]:
                continue
            if "maks_per_bab" in a and len(m) <= a["maks_per_bab"]:
                continue
            if a.get("larang"):
                pass                       # selalu dilanggar kalau cocok
            temuan.append({"bab": b["no"], "aturan": a["nama"],
                           "pesan": a["pesan"], "jumlah": len(m)})
    return temuan


def cek_panjang(babs):
    return [{"bab": b["no"], "kata": b["kata"],
             "selisih": b["kata"] - (PANJANG_MIN + PANJANG_MAKS) // 2}
            for b in babs
            if not (PANJANG_MIN <= b["kata"] <= PANJANG_MAKS)]


def cek_log(novel):
    f = novel / "KEPUTUSAN-KEPALA.md"
    if not f.exists():
        return {"ada": False, "keputusan": 0, "ukuran": 0}
    t = f.read_text(encoding="utf-8")
    return {"ada": True, "keputusan": len(re.findall(r"^\| [YT]\d+ ", t, re.M)),
            "ukuran": len(t)}


def cek_proses():
    """Profil yang berjalan lebih dari 15 menit = kemungkinan macet."""
    try:
        out = subprocess.run(["ps", "-eo", "pid,etime,args"],
                             capture_output=True, text=True,
                             timeout=15).stdout
    except Exception:
        return []
    macet = []
    for line in out.splitlines():
        if "hermes" not in line or "-p " not in line or "grep" in line:
            continue
        bagian = line.split()
        if len(bagian) < 3:
            continue
        angka = [int(x) for x in re.findall(r"\d+", bagian[1])]
        detik = 0
        if len(angka) == 2:
            detik = angka[0] * 60 + angka[1]
        elif len(angka) == 3:
            detik = angka[0] * 3600 + angka[1] * 60 + angka[2]
        if detik > 900:
            prof = "-"
            for i, x in enumerate(bagian):
                if x == "-p" and i + 1 < len(bagian):
                    prof = bagian[i + 1]
                    break
            macet.append({"profile": prof, "menit": round(detik / 60)})
    return macet


def cek_progres():
    hasil = {}
    for nama, p in PROF.items():
        f, s = p / "skill-progress.json", p / "swot.json"
        d = {"skill_aktif": 0, "skill_terisi": 0, "swot": 0}
        if f.exists():
            try:
                j = json.loads(f.read_text())
                # "aktif" = profil sendiri yang memilih (ada kunci target)
                d["skill_aktif"] = sum(1 for v in j["skill"].values()
                                       if "target" in v)
                d["skill_terisi"] = sum(1 for v in j["skill"].values()
                                        if v.get("persen", 0) > 0)
            except Exception:
                pass
        if s.exists():
            try:
                j = json.loads(s.read_text())
                d["swot"] = sum(len(j.get(k, [])) for k in "SWOT")
            except Exception:
                pass
        hasil[nama] = d
    return hasil


def periksa(novel=NOVEL):
    babs = bab_ada(novel)
    return {
        "waktu": time.time(),
        "bab": [{"no": b["no"], "kata": b["kata"], "diubah": b["diubah"]}
                for b in babs],
        "total_kata": sum(b["kata"] for b in babs),
        "arsip": cek_arsip(novel),
        "pelanggaran_aturan": cek_aturan(babs),
        "panjang_luar_target": cek_panjang(babs),
        "keputusan": cek_log(novel),
        "proses_macet": cek_proses(),
        "progres_staf": cek_progres(),
        "berkas_hilang": [w for w in WAJIB if not (novel / w).exists()],
    }


def cetak(d):
    print("KAWALAN DIVISI NASKAH")
    print(f"diperiksa {jam(d['waktu'])}\n")

    print(f"BAB: {len(d['bab'])} berkas, {d['total_kata']:,} kata")
    for b in d["bab"]:
        ok = PANJANG_MIN <= b["kata"] <= PANJANG_MAKS
        print(f"  bab {b['no']:02d}  {b['kata']:>5} kata  "
              f"{'OK' if ok else 'LUAR':5}  diubah {jam(b['diubah'])}")

    print(f"\nBERKAS WAJIB: "
          f"{'HILANG ' + ', '.join(d['berkas_hilang']) if d['berkas_hilang'] else 'lengkap'}")

    if d["pelanggaran_aturan"]:
        print("\nPELANGGARAN ATURAN:")
        for p in d["pelanggaran_aturan"]:
            print(f"  bab {p['bab']}: {p['pesan']} ({p['jumlah']}x)")
    else:
        print("\nATURAN: tidak ada pelanggaran")

    if d["panjang_luar_target"]:
        print("\nPANJANG DI LUAR TARGET:")
        for p in d["panjang_luar_target"]:
            print(f"  bab {p['bab']}: {p['kata']} kata ({p['selisih']:+d})")
    else:
        print(f"PANJANG: semua dalam {PANJANG_MIN}-{PANJANG_MAKS}")

    a = d["arsip"]
    if not a["ada"]:
        print("ARSIP: tidak ada")
    elif a["duplikat"]:
        print("ARSIP: ADA DUPLIKAT (isi identik, nama beda)")
        for x, y in a["duplikat"]:
            print(f"  {x} == {y}")
    else:
        print(f"ARSIP: {a['jumlah']} berkas unik, tidak ada duplikat")

    k = d["keputusan"]
    print(f"LOG KEPUTUSAN: "
          f"{k['keputusan']} keputusan ({k['ukuran']:,} karakter)"
          if k["ada"] else "LOG KEPUTUSAN: tidak ada")

    if d["proses_macet"]:
        print("PROSES LAMA (>15 menit):")
        for p in d["proses_macet"]:
            print(f"  {p['profile']}: {p['menit']} menit")
    else:
        print("PROSES: tidak ada yang macet")

    print("\nPROGRES PROFIL:")
    for nama, v in d["progres_staf"].items():
        print(f"  {nama:10} aktif {v['skill_aktif']:>2} | "
              f"terisi {v['skill_terisi']:>3}/100 | SWOT {v['swot']:>2}")

    print()
    masalah = (d["berkas_hilang"] or d["pelanggaran_aturan"]
               or d["panjang_luar_target"] or a["duplikat"]
               or d["proses_macet"])
    if masalah:
        print(f"PUTUSAN: {len(d['pelanggaran_aturan'])} pelanggaran aturan, "
              f"{len(d['panjang_luar_target'])} bab luar target, "
              f"{len(d['proses_macet'])} proses lama — PERBAIKI SENDIRI")
    else:
        print("PUTUSAN: bersih. Lanjut bab berikutnya.")


if __name__ == "__main__":
    novel = NOVEL
    if "--novel" in sys.argv:
        novel = Path(sys.argv[sys.argv.index("--novel") + 1])
    d = periksa(novel)
    print(json.dumps(d, ensure_ascii=False, indent=1, default=str)
          if "--json" in sys.argv else cetak(d))
