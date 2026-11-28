#!/usr/bin/env python3
"""Board drag & drop untuk hermes kanban — HTML mandiri, baca kanban.db langsung.

Pakai:
  python3 kanban_board.py            # tulis kanban-board.html
  python3 kanban_board.py --serve    # tulis + serve di :8765
"""
import html
import json
import sqlite3
import sys
from pathlib import Path

DB = Path.home() / ".hermes" / "kanban.db"
OUT = Path.home() / "kanban-board.html"

KOLOM = [
    ("triage", "Triage"),
    ("todo", "Todo"),
    ("ready", "Ready"),
    ("running", "Running"),
    ("blocked", "Blocked"),
    ("scheduled", "Scheduled"),
    ("done", "Done"),
]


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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
* {{ box-sizing: border-box; }}
:root {{
  --bg:#fdfaf6; --bg-alt:#f7f3ee; --surface:#ffffff; --surface-2:#faf8f5;
  --border:#e5e7eb; --border-sub:#f1f1f3;
  --text:#23180f; --text-muted:#8a8177;
  --brand:#e56a4a; --brand-2:#ea7855; --brand-3:#ee8d6a;
  --brand-100:#fadccf; --brand-200:#f4b59c; --accent:#f97815;
  --warm:0 2px 12px -2px #e56a4a2e; --warm-lg:0 6px 24px -6px #e56a4a3d;
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    --bg:#1a1a1a; --bg-alt:#1f1f1e; --surface:#212121; --surface-2:#262626;
    --border:#333; --border-sub:#2a2a2a;
    --text:#f2ede8; --text-muted:#8a8580;
    --brand:#e56a4a; --brand-2:#ee8d6a; --brand-3:#f4b59c;
    --brand-100:#3a241c; --brand-200:#55352a; --accent:#f97815;
    --warm:0 2px 12px -2px #00000066; --warm-lg:0 6px 24px -6px #00000080;
  }}
}}
body {{ margin:0; color:var(--text);
       font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
       background:linear-gradient(180deg,var(--bg) 0%,var(--bg-alt) 100%);
       min-height:100vh; -webkit-font-smoothing:antialiased; }}
header {{ padding:16px 20px; border-bottom:1px solid var(--border);
         display:flex; gap:14px; align-items:center; flex-wrap:wrap;
         background:color-mix(in oklab,var(--surface) 70%,transparent);
         backdrop-filter:blur(12px); position:sticky; top:0; z-index:9; }}
.logo {{ width:9px; height:9px; border-radius:50%; background:var(--brand);
        box-shadow:0 0 0 4px color-mix(in oklab,var(--brand) 18%,transparent); }}
h1 {{ font-size:15px; margin:0; letter-spacing:.02em; font-weight:700;
     color:var(--text); }}
h1 span {{ color:var(--brand); }}
#status {{ font-size:12px; color:var(--text-muted); font-weight:500; }}
button {{ background:var(--surface); color:var(--text); border:1px solid var(--border);
         padding:7px 14px; border-radius:9px; font-size:12.5px; cursor:pointer;
         font-family:inherit; font-weight:600; transition:all .14s; }}
button:hover {{ background:var(--brand-100); border-color:var(--brand-200);
               color:var(--brand); box-shadow:var(--warm); }}
#papan {{ display:flex; gap:14px; padding:18px; overflow-x:auto;
         align-items:flex-start; min-height:calc(100vh - 70px); }}
.kolom {{ flex:0 0 272px; background:color-mix(in oklab,var(--surface) 55%,transparent);
         border:1px solid var(--border); border-radius:14px; padding:12px;
         box-shadow:var(--warm); }}
.kolom h2 {{ font-size:11px; margin:0 0 11px; letter-spacing:.09em;
            text-transform:uppercase; color:var(--text-muted); font-weight:700;
            display:flex; justify-content:space-between; align-items:center; }}
.kolom h2::before {{ content:''; width:7px; height:7px; border-radius:50%;
                     background:var(--brand); margin-right:7px; flex:1 0 7px;
                     max-width:7px; }}
.kolom h2 {{ justify-content:flex-start; gap:0; }}
.hitung {{ margin-left:auto; background:var(--brand-100); color:var(--brand);
          padding:1.5px 8px; border-radius:20px; font-size:10.5px; font-weight:700; }}
.drop {{ min-height:48px; display:flex; flex-direction:column; gap:9px; }}
.drop.lewat {{ outline:2px dashed var(--brand-3); outline-offset:4px;
              border-radius:10px; background:color-mix(in oklab,var(--brand) 6%,transparent); }}
.kartu {{ background:var(--surface); border:1px solid var(--border); border-radius:11px;
         padding:12px 13px; cursor:grab; font-size:13.5px; line-height:1.45;
         transition:transform .12s, box-shadow .12s, border-color .12s; }}
.kartu:hover {{ border-color:var(--brand-200); box-shadow:var(--warm-lg);
               transform:translateY(-1px); }}
.kartu:active {{ cursor:grabbing; transform:scale(.98); }}
.kartu.nyeret {{ opacity:.3; }}
.judul {{ font-weight:600; color:var(--text); padding-right:16px; }}
.meta {{ margin-top:9px; display:flex; gap:6px; flex-wrap:wrap;
        font-size:10.5px; color:var(--text-muted); }}
.tag {{ background:var(--surface-2); border:1px solid var(--border-sub);
       padding:2px 7px; border-radius:6px; font-weight:500; }}
.prio {{ background:color-mix(in oklab,var(--accent) 12%,transparent);
        border-color:color-mix(in oklab,var(--accent) 30%,transparent);
        color:var(--accent); font-weight:700; }}
.kosong {{ font-size:11.5px; color:var(--text-muted); padding:10px 4px;
          font-style:italic; opacity:.6; }}
.tambah {{ width:100%; margin-top:9px; text-align:left; padding:8px 11px;
          font-size:12.5px; color:var(--text-muted); background:transparent;
          border:1.5px dashed var(--border); border-radius:10px; font-weight:500; }}
.tambah:hover {{ color:var(--brand); border-color:var(--brand-3);
               background:color-mix(in oklab,var(--brand) 5%,transparent);
               box-shadow:none; }}
.hapus {{ float:right; background:none; border:none; color:var(--text-muted);
         font-size:15px; line-height:1; padding:0 2px; cursor:pointer;
         opacity:0; transition:opacity .12s; }}
.kartu:hover .hapus {{ opacity:.7; }}
.hapus:hover {{ color:#dc2626; opacity:1; }}
::-webkit-scrollbar {{ width:7px; height:7px; }}
::-webkit-scrollbar-thumb {{ background:color-mix(in oklab,var(--brand) 35%,transparent);
                            border-radius:4px; }}
::selection {{ background:var(--brand-100); color:var(--brand); }}
</style></head>
<body>
<header>
  <div class="logo"></div>
  <h1>Kanban <span>Hermes</span></h1>
  <span id="status"></span>
  <button onclick="muat()" style="margin-left:auto">Muat ulang</button>
</header>
<div id="papan">{kolom_html}</div>
<script>
const DATA = {data};
const KOLOM = {json.dumps([s for s, _ in KOLOM])};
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
      let h = '<button class="hapus" title="hapus">&times;</button>';
      h += '<div class="judul">' + esc(t.title) + '</div><div class="meta">';
      if (t.assignee) h += '<span class="tag">' + esc(t.assignee) + '</span>';
      if (t.priority) h += '<span class="tag prio">P' + t.priority + '</span>';
      h += '<span class="tag">' + esc(t.id) + '</span></div>';
      el.innerHTML = h;
      el.querySelector('.hapus').addEventListener('click', e => {{
        e.stopPropagation();
        if (!confirm('Hapus "' + t.title + '"?')) return;
        DATA.splice(DATA.indexOf(t), 1);
        gambar();
        kirim('/api/hapus', {{id: t.id}});
      }});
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
    e.preventDefault(); box.classList.add('lewat');
  }});
  box.addEventListener('dragleave', () => box.classList.remove('lewat'));
  box.addEventListener('drop', e => {{
    e.preventDefault(); box.classList.remove('lewat');
    if (!nyeret) return;
    nyeret.status = k;
    gambar();
    kirim('/api/pindah', {{id: nyeret.id, status: k}});
  }});
  const btn = document.createElement('button');
  btn.className = 'tambah';
  btn.textContent = '+ tambah';
  btn.addEventListener('click', () => {{
    const judul = prompt('Judul tugas:');
    if (!judul || !judul.trim()) return;
    const baru = {{id: 'baru', title: judul.trim(), status: k,
                   assignee: null, priority: 0}};
    DATA.unshift(baru);
    gambar();
    kirim('/api/tambah', {{title: judul.trim(), status: k}})
      .then(j => {{ if (j && j.ok) muat(); }});
  }});
  box.parentNode.appendChild(btn);
}});

async function kirim(url, payload) {{
  const st = document.getElementById('status');
  try {{
    const r = await fetch(url, {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify(payload)
    }});
    const j = await r.json();
    st.textContent = j.ok ? 'tersimpan' : ('gagal: ' + (j.error || '?'));
    return j;
  }} catch (err) {{
    st.textContent = 'mode baca-saja (jalankan --serve untuk simpan)';
    return null;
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


def serve(port=8765):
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
            n = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                con = sqlite3.connect(str(DB))

                if self.path == "/api/pindah":
                    tid, status = req["id"], req["status"]
                    if status not in [s for s, _ in KOLOM]:
                        raise ValueError(f"status tidak sah: {status}")
                    cur = con.execute("UPDATE tasks SET status=? WHERE id=?",
                                      (status, tid))
                    con.commit()
                    ok = cur.rowcount > 0
                    out = {"ok": ok, **({} if ok else {"error": "id tak ada"})}

                elif self.path == "/api/tambah":
                    import time
                    import uuid
                    judul = (req.get("title") or "").strip()
                    status = req.get("status", "todo")
                    if not judul:
                        raise ValueError("judul kosong")
                    if status not in [s for s, _ in KOLOM]:
                        raise ValueError(f"status tidak sah: {status}")
                    tid = "t_" + uuid.uuid4().hex[:8]
                    con.execute(
                        "INSERT INTO tasks (id, title, status, priority, "
                        "created_at, created_by) VALUES (?,?,?,?,?,?)",
                        (tid, judul, status, 0, int(time.time()), "board"))
                    con.commit()
                    out = {"ok": True, "id": tid}

                elif self.path == "/api/hapus":
                    cur = con.execute("DELETE FROM tasks WHERE id=?", (req["id"],))
                    con.commit()
                    ok = cur.rowcount > 0
                    out = {"ok": ok, **({} if ok else {"error": "id tak ada"})}

                else:
                    con.close()
                    return self.send_error(404)

                con.close()
                self._json(out)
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
