#!/usr/bin/env python3
"""Template sampul ilustrasi via PIL (tanpa image generator).
Ubah konstanta di bawah, lalu jalankan:
  /root/.venv-pdf/bin/python scripts/buat_cover_pil.py
"""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ================= KONSTANTA (UBAH INI) =================
W, H = 1600, 2263
JUDUL_BARIS1 = "SEWA"
JUDUL_BARIS2 = "JIWA"
SETTING = "Jakarta, 2119"
TAGLINE = "esensi spiritual menggantikan mesiu"
QUOTE = '"aku tidak pernah suka menyentuh orang"'
FOOTER = "DUNIA DENGAN DAN TANPA KATA"
OUTPUT_PNG = "/root/novel/naskah/sewa-jiwa/cover-karsakarya.png"
OUTPUT_JPG = "/root/novel/naskah/sewa-jiwa/cover-karsakarya.jpg"
random.seed(2119)

# Warna
SKY_TOP = (4, 20, 26); SKY_BOT = (11, 42, 50)
WATER_TOP = (8, 30, 37); WATER_BOT = (4, 15, 20)
CREAM = (239, 230, 208); ORANGE = (232, 114, 44)
GRAYBLUE = (143, 163, 173)

F_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
F_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

img = Image.new("RGB", (W, H), SKY_TOP)
d = ImageDraw.Draw(img)
HORIZON = int(0.455 * H)
WATER_BOTTOM = int(0.615 * H)

# Langit gradien
for y in range(0, HORIZON):
    t = y / HORIZON
    c = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

# Bintang
for _ in range(520):
    x = random.randint(0, W); y = random.randint(0, int(HORIZON * 0.92))
    r = random.choice([1, 1, 1, 2])
    col = random.choice([(198, 118, 96), (150, 190, 210), (226, 226, 214)])
    fade = 1 - (y / HORIZON) * 0.45
    col = tuple(int(v * fade) for v in col)
    d.ellipse([x, y, x + r, y + r], fill=col)

# Glow gedung terbakar
glow = Image.new("RGB", (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([W * 0.52, HORIZON - 260, W * 0.86, HORIZON + 40], fill=(96, 26, 16))
glow = glow.filter(ImageFilter.GaussianBlur(90))
img = Image.blend(img, Image.blend(img, glow, 0.55), 0.5)
d = ImageDraw.Draw(img)

# Skyline
BLDG = [
    (0.02, 0.10, 0.115), (0.11, 0.07, 0.078), (0.17, 0.12, 0.155),
    (0.28, 0.08, 0.100), (0.35, 0.06, 0.062), (0.40, 0.10, 0.128),
    (0.49, 0.07, 0.088), (0.55, 0.11, 0.168), (0.65, 0.06, 0.070),
    (0.70, 0.09, 0.120), (0.78, 0.07, 0.095), (0.84, 0.10, 0.140),
    (0.93, 0.07, 0.085),
]
WIN_COLS = [(120, 178, 214), (232, 236, 228), (238, 150, 62), (176, 62, 48), (86, 138, 168)]
for xf, wf, hf in BLDG:
    x0 = int(xf * W); bw = int(wf * W); bh = int(hf * H)
    x1 = min(x0 + bw, W)
    body = (5, 17, 21) if random.random() > 0.25 else (26, 13, 12)
    d.rectangle([x0, HORIZON - bh, x1, HORIZON], fill=body)
    for wy in range(HORIZON - bh + 14, HORIZON - 12, 17):
        for wx in range(x0 + 9, x1 - 12, 17):
            if random.random() < 0.42:
                col = random.choice(WIN_COLS)
                if random.random() < 0.30:
                    col = tuple(int(v * 0.5) for v in col)
                d.rectangle([wx, wy, wx + 6, wy + 8], fill=col)

# Air
for y in range(HORIZON, WATER_BOTTOM):
    t = (y - HORIZON) / max(1, WATER_BOTTOM - HORIZON)
    c = tuple(int(WATER_TOP[i] + (WATER_BOT[i] - WATER_TOP[i]) * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)
for _ in range(240):
    y = random.randint(HORIZON + 6, WATER_BOTTOM - 4)
    x = random.randint(0, W)
    d.line([(x, y), (min(x + random.randint(12, 90), W), y)], fill=(20, 58, 66))
for _ in range(160):
    d.point((random.randint(0, W), random.randint(HORIZON + 6, WATER_BOTTOM - 4)), fill=(38, 88, 98))

# Bilah menancap
BX = W // 2
BLADE_TOP = int(0.470 * H); BLADE_BASE = int(0.604 * H)
d.polygon([(BX - 2, BLADE_TOP), (BX + 2, BLADE_TOP + 14),
           (BX + 13, BLADE_BASE), (BX - 13, BLADE_BASE)], fill=(222, 212, 188))
d.line([(BX, BLADE_TOP + 16), (BX, BLADE_BASE - 2)], fill=(246, 240, 224), width=3)
for _ in range(26):
    y = random.randint(BLADE_BASE - 120, BLADE_BASE - 6)
    x = BX + random.randint(-11, 11)
    d.ellipse([x, y, x + random.randint(1, 4), y + random.randint(1, 4)], fill=(104, 40, 26))
d.rectangle([BX - 15, BLADE_BASE, BX + 15, BLADE_BASE + 26], fill=(58, 42, 30))
for i in range(9):
    ry = int(10 + i * 9); rx = int(52 + i * 62)
    col = (44, 104, 116) if i % 2 == 0 else (26, 68, 80)
    d.ellipse([BX - rx, BLADE_BASE + 12 - ry, BX + rx, BLADE_BASE + 12 + ry], outline=col, width=2)

# Transisi ke panel teks
fade_top = WATER_BOTTOM - 90
for y in range(fade_top, H):
    t = min(1.0, (y - fade_top) / 150)
    c = tuple(int(WATER_BOT[i] * (1 - t) + 3 * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

# Teks
def center(txt, font, y, fill, tracking=0):
    if tracking:
        widths = [d.textbbox((0, 0), ch, font=font)[2] for ch in txt]
        total = sum(widths) + tracking * (len(txt) - 1)
        x = (W - total) / 2
        for ch, cw in zip(txt, widths):
            d.text((x, y), ch, font=font, fill=fill); x += cw + tracking
    else:
        bb = d.textbbox((0, 0), txt, font=font)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), txt, font=font, fill=fill)

def accent_line(y, half=250, gap=26):
    d.line([(W / 2 - half, y), (W / 2 - gap, y)], fill=ORANGE, width=3)
    d.line([(W / 2 + gap, y), (W / 2 + half, y)], fill=ORANGE, width=3)
    d.ellipse([W / 2 - 7, y - 7, W / 2 + 7, y + 7], fill=ORANGE)

f_title = ImageFont.truetype(F_SERIF_B, 148)
center(JUDUL_BARIS1, f_title, int(0.655 * H), CREAM, tracking=26)
center(JUDUL_BARIS2, f_title, int(0.725 * H), CREAM, tracking=26)
accent_line(int(0.792 * H))
center(SETTING, ImageFont.truetype(F_SANS, 44), int(0.807 * H), CREAM, tracking=6)
center(TAGLINE, ImageFont.truetype(F_SANS, 36), int(0.852 * H), GRAYBLUE)
center(QUOTE, ImageFont.truetype(F_SANS, 34), int(0.888 * H), (196, 190, 174))
accent_line(int(0.930 * H), half=200)
center(FOOTER, ImageFont.truetype(F_SANS_B, 46), int(0.946 * H), ORANGE, tracking=3)

img.save(OUTPUT_PNG, optimize=True)
img.save(OUTPUT_JPG, quality=92, optimize=True)
print("OK", img.size, OUTPUT_PNG, OUTPUT_JPG)