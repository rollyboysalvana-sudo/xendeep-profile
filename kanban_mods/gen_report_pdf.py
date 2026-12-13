#!/usr/bin/env python3
"""Generate PDF report: 6 open-source tool analyses + HyperFrames test + replica-skill install."""
import fpdf
import datetime, re

def ascii_(s):
    # Ganti karakter non-latin1 yang belum ada di font core
    repl = {"\u2014":"-","\u2013":"-","\u2192":"->","\u2026":"...","’":"'","‘":"'",
            "\u201c":'"',"\u201d":'"',"•":"*","\u2022":"*"}
    for a,b in repl.items(): s=s.replace(a,b)
    return s.encode("latin-1","replace").decode("latin-1")

OUT = "/root/kanban_mods/reports/IDE-PLAN-6repo-report-2026-12-12.pdf"
import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)

pdf = fpdf.FPDF(format="A4")
pdf.set_auto_page_break(auto=True, margin=15)

# ---- Header ----
pdf.add_page()
pdf.set_font("Helvetica", "B", 18)
pdf.cell(0, 10, "LAPORAN ANALISA 6 TOOL OPEN-SOURCE + HYPERFRAMES + REPLICA-SKILL", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 9)
pdf.set_text_color(120)
pdf.cell(0, 5, "Ekosistem Hermes Xendeep  |  12 Desember 2026  |  Single source of truth: /root/kanban_mods/IDE-PLAN.json", new_x="LMARGIN", new_y="NEXT")
pdf.set_text_color(0)
pdf.ln(4)
pdf.set_draw_color(200)
pdf.line(10, pdf.get_y(), 200, pdf.get_y())
pdf.ln(3)

def section(title):
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255)
    pdf.cell(0, 8, "  " + ascii_(title), new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_text_color(0)
    pdf.ln(1)

def row(label, val, w=60):
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(w, 5, ascii_(label) + ":")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, ascii_(val), new_x="LMARGIN", new_y="NEXT")

def gap(n=3):
    pdf.ln(n)

# ================= 1. RINGKASAN =================
section("1. RINGKASAN (1 MATA)")
pdf.set_font("Helvetica", "", 9)
summary = (
    "6 repo open-source dianalisa: 2 masuk ACTIVE (gbrain, i-have-adhd), "
    "4 DISCOVERED (planning-with-files, ponytail, hermes-agent-mission-control, "
    "replica-skill). replica-skill di-IMPLEMENTED: 11 skill + 6 Python tools "
    "(stdlib-only) ter-install dan ter-verify exit 0. HyperFrames (D-04) "
    "render GAGAL: GSAP CDN 404 di env tanpa internet langsung, perlu "
    "fix vendor lokal. Tidak ada data lama yang ditimpa — semua append."
)
pdf.multi_cell(0, 5, ascii_(summary))

# ================= 2. TABEL 6 REPO =================
section("2. ANALISA 6 REPO")
repos = [
    ("D-06", "planning-with-files", "OthmanAdi", "master",
     "Persistent file-based planning untuk AI agent: 3 file markdown "
     "(task_plan / findings / progress), crash-proof, per-turn "
     "re-injection anti context-rot, deterministic completion gate. "
     "Manus-style. 28.5k stars, Shell, MIT.",
     "Pola re-injection + completion gate → upgrade IDE-PLAN.json & "
     "skill structured-tracker (bukan tool-nya, polanya).",
     "YA — npm/npx install gampang. Tapi adopsi polanya, bukan tool-nya.",
     "discovered", "medium", "IDE-PLAN enhancement / structured-tracker"),
    ("D-07", "gbrain", "garrytan", "master",
     "Shared cited memory over plain Markdown: PGLite lokal (keyword "
     "search + typed knowledge graph dari frontmatter & wikilink), "
     "MCP/CLI, keyless. Save decision di satu agent → retrieve di "
     "agent lain. 34.2k stars, TS, MIT.",
     "Upgrade MEMORY.md (flat markdown, 95% full) jadi knowledge "
     "graph + citation, cross-agent. High effort, high value.",
     "YA tapi ribet — butuh PGLite setup + MCP config (Node ada).",
     "active", "HIGH", "MEMORY.md upgrade / AKM integration"),
    ("D-08", "i-have-adhd", "Ayghri", "main",
     "Skill output ADHD-friendly: jawaban di depan, tanpa preamble "
     "verbose, tanpa answer yang 'terkubur'. 66.1k stars, Python, "
     "MIT. Ada README Bahasa Indonesia.",
     "Convention output terse di semua skill — nyambung persis sama "
     "gaya komunikasi user (terse/telegrafis). Low effort: copy "
     "polanya ke preference-style skill.",
     "YA — skill Python, install gampang / copy pola langsung.",
     "active", "medium", "output convention / preference-style"),
    ("D-09", "ponytail", "DietrichGebert", "main",
     "'Lazy senior dev' mindset: the best code is the code you never "
     "wrote. Solusi 1 baris kalau cukup, jangan over-engineer. "
     "209k stars, JS, MIT, npm @dietrichgebert/ponytail, 20 agents.",
     "Heuristic anti over-engineer untuk coding tasks & code review. "
     "Enhancement skill clean-code / pragmatic-programmer.",
     "YA — npm install, tapi nilainya di heuristic, bukan tool.",
     "discovered", "low", "clean-code / pragmatic-programmer enhancement"),
    ("D-10", "hermes-agent-mission-control", "sharbelxyz", "main",
     "Hermy HQ: dashboard mission-control self-hostable via Postgres "
     "message bus. Dispatch work, review plans, approve side effects, "
     "browse memory, watch agent run. Next.js 16 + React 19 + Prisma "
     "+ Postgres + Tailwind v4. 498 stars.",
     "Enhancement kanban 8081 kita — tambah approve/gate untuk side "
     "effects + memory browsing. Heavy setup, low priority.",
     "YA tapi ribet — Postgres + Next.js + Prisma + env vars.",
     "discovered", "low", "kanban 8081 enhancement / ops-dashboard"),
    ("D-11", "replica-skill", "Jakeschincariol", "main",
     "11 skill clone app apa pun, clean-room style (rebuild "
     "features/flows, BUKAN code/logo/copy): recon → architect → "
     "design → build → backend → test → diff → entrepreneur → "
     "brand → launch → deploy. 12k stars, Python, MIT.",
     "Pipeline rebuild cepat + tools verifikasi (feature parity score, "
     "WCAG contrast, screenshot diff, review-mining, brand sweep).",
     "YA — git clone + copy skills. SEMUA tools stdlib-only, verified exit 0.",
     "IMPLEMENTED", "high", "repaint workflow / rebuild app template"),
]

for rid, name, owner, br, feat, pola, exec_, status, pri, adopt in repos:
    if status == "IMPLEMENTED":
        pdf.set_fill_color(22, 101, 52)
    elif status == "active":
        pdf.set_fill_color(21, 94, 117)
    else:
        pdf.set_fill_color(148, 103, 16)
    pdf.set_text_color(255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, ascii_(f"  {rid}  {owner}/{name}   [{status.upper()} | prioritas {pri}]"), new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.set_text_color(0)
    pdf.ln(0.5)
    row("Fitur", feat)
    row("Pola adopsi", pola)
    row("Executable", exec_)
    row("Adopt ke", adopt)
    pdf.ln(2)
    pdf.set_draw_color(210)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(2)

# ================= 3. HYPERFRAMES =================
section("3. TEST HYPERFRAMES (D-04) — STATUS: GAGAL RENDER")
row("Setup", "npm i -g hyperframes v0.10.35 OK. Project /root/hf-test/my-video/ "
    "(quote Sewa Jiwa, 1080x1920, 8 detik, GSAP timeline seekable).")
row("Fix bg", "file:/// absolut → assets/bg.png (relatif, headless-safe). Selesai.")
row("Render", "GAGAL — error verbatim: 'capture_streaming stalled: no progress "
    "for 300000ms (stuck at 0)' + resource 404 GSAP dari CDN jsdelivr. "
    "Env tanpa internet langsung → CDN tidak bisa di-load saat capture.")
row("Root cause", "HyperFrames render pakai headless Chrome di-lokal, tapi "
    "composition-nya masih load GSAP dari CDN eksternal → 404 → stall.")
row("Solusi", "Vendor GSAP ke lokal: download gsap.min.js ke vendor/ + "
    "referensikan relatif di index.html, lalu render ulang. "
    "Terkendala: perintah download ditolak user → belum di-eksekusi.")
row("Chromium", "HYPERFRAMES_BROWSER_PATH=/root/.cache/ms-playwright/"
    "chromium-1255/chrome-linux-arm64/chrome (snapshot berhasil, "
    "bukti headless browser jalan — yang gagal cuma CDN asset).")

# ================= 4. REPLICA-SKILL IMPLEMENTED =================
section("4. REPLICA-SKILL — IMPLEMENTED & VERIFIED")
row("Clone", "git clone → /root/replica-skill/ (depth 1)")
row("Install", "11 skill di-copy ke /root/.hermes/skills/replica-* "
    "(global, shared antar profile). Format SKILL.md kompatibel Hermes.")
row("Tools verified", "contrast.py: 9 pairs, 0 failing WCAG AA, exit 0. "
    "parity.py: feature score 0.0/100 (17 features, 9 must-haves), exit 0. "
    "Semua 6 tools: stdlib-only (zlib/struct/csv/json/argparse) — zero dependency.")
row("Pipeline", "recon → architect → design → build → backend → test → "
    "diff → entrepreneur → brand → launch → deploy")
row("Commit", "Committed ke git repo /root (11 skill + IDE-PLAN update).")
row("Catatan", "Nilai tertinggi: replica-diff (parity + screenshot diff) "
    "& replica-entrepreneur (review-mining → fix plan). Cocok untuk "
    "rebuild app apa pun tanpa menyentuh code/asli-nya (clean-room).")

# ================= 5. KEPUTUSAN YANG DIBUTUHKAN =================
section("5. KEPUTUSAN YANG DIBUTUHKAN USER")
pdf.set_font("Helvetica", "", 10)
decisions = [
    ("A. HyperFrames video (D-04)", "Izinkan download GSAP ke vendor/ lokal "
     "(1 perintah, ~50KB) → render ulang → dapat MP4 pertama. 10 menit."),
    ("B. gbrain (D-07, prioritas HIGH)", "Setup PGLite + MCP → upgrade "
     "MEMORY.md (95% full sekarang) ke knowledge graph. Effort besar, "
     "value: memory cross-agent + citation."),
    ("C. i-have-adhd (D-08)", "Copy pola output terse ke skill "
     "preference-style. 5 menit, nol dependensi."),
    ("D. planning-with-files (D-06)", "Tambah re-injection + completion "
     "gate ke IDE-PLAN.json (build_ide_plan.py). Low effort."),
]
for t, dsc in decisions:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, ascii_(t), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, ascii_("   " + dsc), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

# footer
pdf.ln(3)
pdf.set_draw_color(200)
pdf.line(10, pdf.get_y(), 200, pdf.get_y())
pdf.ln(2)
pdf.set_font("Helvetica", "I", 8)
pdf.set_text_color(120)
pdf.cell(0, 5, ascii_("Disusun: Xendeep (manajer Hermes)  |  Data: /root/kanban_mods/IDE-PLAN.json  |  Repo: /root/replica-skill/  |  Video: /root/hf-test/my-video/"), new_x="LMARGIN", new_y="NEXT")
pdf.set_text_color(0)

pdf.output(OUT)
sz = os.path.getsize(OUT)
print(f"PDF: {OUT} ({sz//1024} KB, {pdf.page_no()} halaman)")
