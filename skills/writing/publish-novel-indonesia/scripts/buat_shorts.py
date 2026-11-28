#!/usr/bin/env python3
"""Generator YouTube Shorts — dari teks jadi mp4 9:16 siap unggah.

Tanpa TTS. Tanpa image_gen. Cuma tipografi + warna + transisi.
Alasannya: Shorts ditonton tanpa suara lebih sering daripada dengan suara,
dan tipografi yang konsisten lebih baik daripada gambar AI yang tidak nyambung.

Butuh: reportlab, pdftoppm (poppler-utils), ffmpeg.
Install ffmpeg: `apt-get install -y ffmpeg` (~100 MB).

Pakai:
  python3 buat_shorts.py contoh              # bikin 1 contoh uji
  python3 buat_shorts.py render <berkas.json>

Format JSON:
{
  "slug": "sewa-jiwa-01",
  "label_bawah": "Sewa Jiwa",
  "latar": "#0E1F22",
  "aksen": "#E07B3C",
  "frames": [
    {"teks": "aku tidak pernah", "detik": 2, "ukuran": 110},
    {"teks": "suka menyentuh orang", "detik": 3, "ukuran": 110}
  ]
}
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# 1080x1920 = 9:16, ukuran standar Shorts
W, H = 1080, 1920
FPS = 30
SKALA_TEKS = 1.12   # kalibrasi: 96pt terlalu kecil di layar HP

FONT_JALUR = {
    "bebas": "/system/fonts/Bebas-Regular.ttf",     # KAPITAL ONLY
    "judul": "/system/fonts/NotoSerif-Bold.ttf",    # kapital + huruf kecil
}
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

KELUAR = Path("/root/konten/shorts")


def daftar_font():
    terpasang = {}
    for nama, jalur in FONT_JALUR.items():
        sumber = jalur if Path(jalur).exists() else FALLBACK
        pdfmetrics.registerFont(TTFont(nama.upper(), sumber))
        terpasang[nama] = sumber
    pdfmetrics.registerFont(
        TTFont("MONO", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
    return terpasang


def pecah_baris(c, teks, font, ukuran, lebar_maks):
    """Pecah teks jadi baris yang muat."""
    baris, kini = [], ""
    for k in teks.split():
        coba = (kini + " " + k).strip()
        if c.stringWidth(coba, font, ukuran) <= lebar_maks:
            kini = coba
        else:
            if kini:
                baris.append(kini)
            kini = k
    if kini:
        baris.append(kini)
    return baris


def gambar_frame(path, spec, cfg):
    """Render satu frame jadi PDF lalu PNG."""
    tmp_pdf = path.with_suffix(".pdf")

    c = canvas.Canvas(str(tmp_pdf), pagesize=(W, H))
    c.setFillColor(HexColor(cfg.get("latar", "#0E1F22")))
    c.rect(0, 0, W, H, stroke=0, fill=1)
    aksen = HexColor(cfg.get("aksen", "#E07B3C"))

    teks = spec.get("teks", "")
    ukuran = int(spec.get("ukuran", 96) * SKALA_TEKS)
    font = spec.get("font", "bebas").upper()

    # PITFALL: font Bebas hanya punya glyph KAPITAL — huruf kecil jadi tofu.
    if font == "BEBAS":
        teks = teks.upper()

    # batas aman: UI Shorts menutupi bawah ~15%, sisi ~8%
    margin_x = 90
    lebar_maks = W - margin_x * 2

    while ukuran > 40:
        baris = pecah_baris(c, teks, font, ukuran, lebar_maks)
        if len(baris) <= 5:
            break
        ukuran -= 6

    tinggi_baris = ukuran * 1.18
    total = len(baris) * tinggi_baris
    y = H / 2 + total / 2 - tinggi_baris * 0.75

    c.setFillColor(HexColor("#F2EDE8"))
    c.setFont(font, ukuran)
    for b in baris:
        c.drawCentredString(W / 2, y, b)
        y -= tinggi_baris

    # PITFALL: label di dasar frame ketutup UI YouTube.
    # Taruh sebagai kicker menempel di atas blok teks.
    puncak = H / 2 + total / 2 + 50
    c.setStrokeColor(aksen)
    c.setLineWidth(3)
    c.line(W / 2 - 60, puncak, W / 2 + 60, puncak)

    label = cfg.get("label_bawah", "")
    if label:
        c.setFillColor(aksen)
        c.setFont("BEBAS", 44)
        c.drawCentredString(W / 2, puncak + 14, label.upper())

    c.showPage()
    c.save()

    # 72 dpi = 1 pt = 1 px, jadi kanvas 1080x1920 pt = 1080x1920 px
    subprocess.run(
        ["pdftoppm", "-png", "-r", "72", "-singlefile",
         str(tmp_pdf), str(path.with_suffix(""))],
        check=True, capture_output=True)
    tmp_pdf.unlink(missing_ok=True)

    hasil = path.with_suffix(".png")
    if not hasil.exists():
        raise RuntimeError(f"gagal render {path}")
    return hasil


def render(cfg, nama=None):
    nama = nama or cfg.get("slug", "shorts")
    krj = KELUAR / nama
    if krj.exists():
        shutil.rmtree(krj)
    krj.mkdir(parents=True, exist_ok=True)

    frames = cfg.get("frames", [])
    if not frames:
        raise ValueError("frames kosong")

    print(f"render {len(frames)} frame...")
    daftar = []
    for i, spec in enumerate(frames, 1):
        hasil = gambar_frame(krj / f"f{i:03d}.png", spec, cfg)
        daftar.append((hasil, spec.get("detik", 3)))
        print(f"  frame {i}/{len(frames)}  {spec['detik']}s  "
              f"{spec['teks'][:40]}")

    daftar_txt = krj / "daftar.txt"
    with open(daftar_txt, "w") as f:
        for png, detik in daftar:
            f.write(f"file '{png}'\n")
            f.write(f"duration {detik}\n")
        # frame terakhir diulang supaya durasinya terpakai
        f.write(f"file '{daftar[-1][0]}'\n")

    out = krj / f"{nama}.mp4"
    print("gabung jadi mp4...")
    r = subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(daftar_txt),
        "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-movflags", "+faststart",
        str(out),
    ], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ffmpeg gagal: {r.stderr[:400]}")
        return None

    total = sum(d for _, d in daftar)
    print(f"\nOK {out}")
    print(f"   {total} detik, {out.stat().st_size/1048576:.1f} MB, "
          f"{W}x{H} @{FPS}fps")
    print("\nVERIFIKASI (render sukses != hasil benar):")
    print(f"   ffmpeg -y -loglevel error -ss {max(1, total//2)} -i {out} "
          f"-frames:v 1 /tmp/cek.png")
    print("   lalu periksa /tmp/cek.png — teks terbaca? bukan tofu?")
    return out


CONTOH = {
    "slug": "uji-sewa-jiwa-01",
    "label_bawah": "Sewa Jiwa",
    "latar": "#0E1F22",
    "aksen": "#E07B3C",
    "frames": [
        {"teks": "aku tidak pernah", "detik": 2, "ukuran": 110},
        {"teks": "suka menyentuh orang", "detik": 3, "ukuran": 110},
        {"teks": "bukan karena aku", "detik": 2, "ukuran": 80},
        {"teks": "takut kotor", "detik": 2, "ukuran": 80},
        {"teks": "karena aku tidak bisa", "detik": 3, "ukuran": 80},
        {"teks": "berhenti", "detik": 4, "ukuran": 130},
    ],
}


if __name__ == "__main__":
    KELUAR.mkdir(parents=True, exist_ok=True)
    terpasang = daftar_font()
    print("font:", ", ".join(f"{k}={Path(v).name}" for k, v in terpasang.items()))
    print()

    if len(sys.argv) < 2 or sys.argv[1] == "contoh":
        render(CONTOH, CONTOH["slug"])
    elif sys.argv[1] == "render" and len(sys.argv) > 2:
        f = Path(sys.argv[2])
        cfg = json.loads(f.read_text())
        render(cfg, cfg.get("slug", f.stem))
    else:
        print(__doc__)
