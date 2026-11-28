#!/usr/bin/env python3
"""Board drag & drop untuk `hermes kanban` — HTML mandiri, baca kanban.db langsung.

Tanpa dependency: stdlib saja. Menulis ke DB yang sama dengan CLI,
jadi `hermes kanban list` selalu setuju dengan apa yang tampil di board.

Pakai:
  python3 kanban_board.py            # tulis ~/kanban-board.html (snapshot statis)
  python3 kanban_board.py --serve    # tulis + serve di :8765 (drag tersimpan)

Ubah KOLOM kalau versi Hermes menambah status baru; cek dulu dengan
`PRAGMA table_info(tasks)` dan `hermes kanban stats`.
"""
import html
import json
import sqlite3
import sys
from pathlib import Path

DB = Path.home() / ".hermes" / "kanban.db"
OUT = Path.home() / "kanban-board.html"
PORT = 8765

KOLOM = [
    ("triage", "Triage"),
    ("todo", "Todo"),
    ("ready", "Ready"),
    ("running", "Running"),
    ("blocked", "Blocked"),
    ("done", "Done"),
]
SAH = [s for s, _ in KOLOM]


def baca(db_path=DB):
    if not db_path.exists():
        return []
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, title, body, assignee, status, priority, created_at, "
        "completed_at FROM tasks ORDER BY priority DESC, created_at DESC"
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def render(tasks):
    data = json.dumps(tasks, ensure_ascii=False)
    kolom_html = "".join(
        f'<section class="kolom" data-status="{s}">'
        f'<h2>{html.escape(label)}<span class="hitung" id="h-{s}">0</span></h2>'
        f'<div class="drop" id="kol-{s}"></div></section>'
        for s, label in KOLOM
    )
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kanban</title>
<style>
* {{ box-sizing: border-box; }}
body {{ margin:0; font-family: system-ui,-apple-system,sans-serif;
       background:#0e1518; color:#e6eeea; }}
header {{ padding:14px 18px; border-bottom:1px solid #1e2b30;
         display:flex; gap:14px; align-items:center; flex-wrap:wrap; }}
h1 {{ font-size:15px; margin:0; letter-spacing:.14em; text-transform:uppercase;
     color:#7e9188; font-weight:600; }}
#status {{ font-size:12px; color:#4c8a6e; }}
button {{ background:#1a2529; color:#c9d8d1; border:1px solid #2b3a40;
         padding:6px 12px; border-radius:6px; font-size:12px; cursor:pointer; }}
button:hover {{ background:#243036; }}
#papan {{ display:flex; gap:12px; padding:14px; overflow-x:auto;
         align-items:flex-start; min-height:calc(100vh - 60px); }}
.kolom {{ flex:0 0 260px; background:#131d21; border:1px solid #1e2b30;
         border-radius:10px; padding:10px; }}
.kolom h2 {{ font-size:11px; margin:0 0 10px; letter-spacing:.1em;
            text-transform:uppercase; color:#6e8078; font-weight:600;
            display:flex; justify-content:space-between; }}
.hitung {{ background:#1e2b30; padding:1px 7px; border-radius:9px;
          font-size:10px; }}
.drop {{ min-height:44px; display:flex; flex-direction:column; gap:8px; }}
.drop.lewat {{ outline:1.5px dashed #4c8a6e; outline-offset:3px;
              border-radius:8px; }}
.kartu {{ background:#1a2529; border:1px solid #2b3a40; border-radius:8px;
         padding:10px 11px; cursor:grab; font-size:13px; line-height:1.4; }}
.kartu:active {{ cursor:grabbing; }}
.kartu.nyeret {{ opacity:.35; }}
.kartu.judul {{ font-weight:600; }}
.meta {{ margin-top:7px; display:flex; gap:6px; flex-wrap:wrap;
        font-size:10px; color:#6e8078; }}
.tag {{ background:#243036; padding:1.5px 6px; border-radius:4px; }}
.prio {{ color:#d08b3c; }}
.kosong {{ font-size:11px; color:#3d4b50; padding:8px 4px; font-style:italic; }}
</style></head>
<body>
<header>
  <h1>Kanban</h1>
  <span id="status"></span>
  <button onclick="muat()">Muat ulang</button>
</header>
<div id="papan">{kolom_html}</div>
<script>
const DATA = {data};
const KOLOM = {json.dumps(SAH)};
let nyeret = null;

function esc(s) {{ const d = document.createElement('div');
                 d.textContent = s == null ? '' : s; return d.innerHTML; }}

function gambar() {{
  KOLOM.forEach(k => {{
    const box = document.getElementById('kol-' + k);
    box.innerHTML = '';
    const isi = DATA.filter(t => t.status === k);
    document.getElementById('h-' + k).textContent = isi.length;
    if (!isi.length) {{
      box.innerHTML = '<div class="kosong">kosong</div>';
      return;
    }}
    isi.forEach(t => {{
      const el = document.createElement('div');
      el.className = 'kartu';
      el.draggable = true;
      el.dataset.id = t.id;
      let h = '<div class="judul">' + esc(t.title) + '</div><div class="meta">';
      if (t.assignee) h += '<span class="tag">' + esc(t.assignee) + '</span>';
      if (t.priority) h += '<span class="tag prio">P' + t.priority + '</span>';
      h += '<span class="tag">' + esc(t.id) + '</span></div>';
      el.innerHTML = h;
      el.addEventListener('dragstart', e => {{
        nyeret = t; el.classList.add('nyeret');
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', t.id);
      }});
      el.addEventListener('dragend', () => {{
        el.classList.remove('nyeret'); nyeret = null;
        document.querySelectorAll('.lewat').forEach(d => d.classList.remove('lewat'));
      }});
      box.appendChild(el);
    }});
  }});
}}

KOLOM.forEach(k => {{
  const box = document.getElementById('kol-' + k);
  box.addEventListener('dragover', e => {{
    e.preventDefault(); box.classList.add('lewat');   // tanpa ini, drop tak pernah terpicu
  }});
  box.addEventListener('dragleave', () => box.classList.remove('lewat'));
  box.addEventListener('drop', e => {{
    e.preventDefault(); box.classList.remove('lewat');
    if (!nyeret) return;
    nyeret.status = k;
    gambar();
    kirim(nyeret.id, k);
  }});
}});

async function kirim(id, status) {{
  const st = document.getElementById('status');
  st.textContent = 'menyimpan ' + id + ' → ' + status + '…';
  try {{
    const r = await fetch('/api/pindah', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{id: id, status: status}})
    }});
    const j = await r.json();
    st.textContent = j.ok ? 'tersimpan' : ('gagal: ' + (j.error || '?'));
  }} catch (err) {{
    st.textContent = 'mode baca-saja (jalankan --serve untuk simpan)';
  }}
}}

async function muat() {{
  try {{
    const r = await fetch('/api/tasks');
    const j = await r.json();
    DATA.length = 0; DATA.push(...j);
    gambar();
    document.getElementById('status').textContent = j.length + ' tugas';
  }} catch (err) {{
    document.getElementById('status').textContent =
      DATA.length + ' tugas (snapshot statis)';
  }}
}}

gambar();
muat();
</script>
</body></html>
"""


def serve(port=PORT):
    import http.server
    import socketserver

    class H(http.server.SimpleHTTPRequestHandler):
        def _json(self, obj, code=200):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                b = render(baca()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            elif self.path == "/api/tasks":
                self._json(baca())
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/api/pindah":
                return self.send_error(404)
            n = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(n))
                tid, status = req["id"], req["status"]
                if status not in SAH:
                    raise ValueError(f"status tidak sah: {status}")
                con = sqlite3.connect(str(DB))
                cur = con.execute("UPDATE tasks SET status=? WHERE id=?",
                                  (status, tid))
                con.commit()
                ok = cur.rowcount > 0
                con.close()
                self._json({"ok": ok, **({} if ok else {"error": "id tak ada"})})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)

        def log_message(self, *a):
            pass

    with socketserver.TCPServer(("0.0.0.0", port), H) as s:
        print(f"http://0.0.0.0:{port}  (Ctrl+C stop)")
        s.serve_forever()


if __name__ == "__main__":
    tugas = baca()
    OUT.write_text(render(tugas), encoding="utf-8")
    print(f"OK {OUT} ({len(tugas)} tugas)")
    if "--serve" in sys.argv:
        serve()
