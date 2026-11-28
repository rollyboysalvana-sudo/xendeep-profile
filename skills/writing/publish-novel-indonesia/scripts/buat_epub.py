#!/usr/bin/env python3
"""Bangun EPUB valid dari bab-*.md. Stdlib + ebooklib.

Pakai:
    /root/.venv-pdf/bin/pip install ebooklib
    /root/.venv-pdf/bin/python buat_epub.py

Verifikasi wajib setelah jalan (lihat blok SELESAI di bawah).
"""
import glob
import html
import re
import zipfile
from pathlib import Path

from ebooklib import epub

BASE = Path("/root/novel/naskah/sewa-jiwa")
OUT = BASE / "Sewa_Jiwa.epub"
SAMPUL = BASE / "sampul_playbooks.jpg"   # JPG, sisi terpanjang >= 1400px

JUDUL = "Sewa Jiwa"
PENULIS = "Nama Penulis"
IDENT = "sewa-jiwa-2026"
DESKRIPSI = "Satu paragraf sinopsis untuk metadata."

CSS = """
body { font-family: serif; line-height: 1.6; margin: 1em; }
h1 { font-size: 1.5em; margin: 2em 0 1.5em; text-align: center;
     page-break-before: always; }
h2 { font-size: 1.2em; margin: 1.5em 0 1em; }
p { text-indent: 1.2em; margin: 0 0 0.6em 0; }
hr { border: none; text-align: center; margin: 1.5em 0; }
hr:after { content: "* * *"; color: #666; }
"""


def md_to_html(text: str) -> str:
    """Markdown minimalis: heading, bold, italic, pemisah, paragraf."""
    out = []
    for blok in text.split("\n\n"):
        b = blok.strip()
        if not b:
            continue
        if b == "---":
            out.append("<hr/>")
            continue
        if b.startswith("# "):
            out.append(f"<h1>{html.escape(b[2:])}</h1>")
            continue
        if b.startswith("## "):
            out.append(f"<h2>{html.escape(b[3:])}</h2>")
            continue
        p = html.escape(b)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"\*(.+?)\*", r"<em>\1</em>", p)
        out.append(f"<p>{p}</p>")
    return "\n".join(out)


def main() -> None:
    files = sorted(BASE.glob("bab-*.md"))
    assert files, "tidak ada bab-*.md"
    print(f"bab ditemukan: {len(files)}")

    book = epub.EpubBook()
    book.set_identifier(IDENT)
    book.set_title(JUDUL)
    book.set_language("id")
    book.add_author(PENULIS)
    book.add_metadata("DC", "description", DESKRIPSI)
    book.add_metadata("DC", "subject", "Fiksi Spekulatif Indonesia")

    if SAMPUL.exists():
        book.set_cover("cover.jpg", SAMPUL.read_bytes())
    else:
        print(f"PERINGATAN: sampul tidak ada di {SAMPUL}")

    css = epub.EpubItem(
        uid="style", file_name="style/main.css",
        media_type="text/css", content=CSS,
    )
    book.add_item(css)

    chapters = []
    for i, f in enumerate(files, 1):
        teks = f.read_text(encoding="utf-8")
        m = re.match(r"#\s*(.+)", teks)
        judul = m.group(1).strip() if m else f"Bab {i}"
        c = epub.EpubHtml(title=judul, file_name=f"bab-{i:02d}.xhtml", lang="id")
        c.content = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml"><head>'
            f"<title>{html.escape(judul)}</title></head><body>"
            f"{md_to_html(teks)}</body></html>"
        )
        c.add_item(css)
        book.add_item(c)
        chapters.append(c)

    book.toc = tuple(chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav"] + chapters

    epub.write_epub(str(OUT), book, {})
    print(f"OK {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")

    # ── SELESAI: verifikasi, jangan asumsi ──────────────────────────
    z = zipfile.ZipFile(OUT)
    assert z.testzip() is None, "zip rusak"
    names = z.namelist()
    assert names[0] == "mimetype", "mimetype harus entri pertama"
    n_bab = len([n for n in names if re.match(r"EPUB/bab-\d+\.xhtml", n)])
    assert n_bab == len(files), f"bab di epub {n_bab} != {len(files)}"
    assert any("cover" in n.lower() for n in names), "cover hilang"
    assert any("nav" in n.lower() for n in names), "nav hilang"
    print(f"VERIFIKASI OK — {n_bab} bab, cover, nav, mimetype pertama")


if __name__ == "__main__":
    main()
