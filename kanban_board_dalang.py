#!/usr/bin/env python3
"""Board 6 kolom pola Dalang — baca ~/.hermes/kanban.db asli (nol duplikasi data).

Pola dari dalang.io: satu papan, kartu = unit kerja, protokol claim anti-tabrakan.
Status Hermes 7 -> Skema Dalang 6 (Backlog = todo/triage; In Progress = running/scheduled):

  Backlog    <- todo, triage
  Ready      <- ready
  In Progress <- running, scheduled
  Blocked    <- blocked
  Review     <- (manual via board; Hermes belum punya status 'review' native)
  Done       <- done

Kartu menampilkan anatomi dari artikel: hasil, kriteria terima, batas, pemilik.
Protokol claim (satu kartu, satu pemilik) + WIP limit + audit task_events.

Pakai:
  python3 kanban_board_dalang.py            # tulis kanban-dalang.html (statik)
  python3 kanban_board_dalang.py --serve    # tulis + serve di :8766
"""
import json
import re
import sqlite3
import sys
import uuid
from pathlib import Path
from kanban_mods.json_sse import parse_json_safe

DB = Path.home() / ".hermes" / "kanban.db"
OUT = Path.home() / "kanban-dalang.html"
PORT = 8081

# (dalang_status, label, hermes_status_yang_peta_ke_ini)
KOLOM = [
    ("backlog",       "Backlog",      ["triage", "todo"]),
    ("ready",         "Ready",        ["ready"]),
    ("in_progress",   "In Progress",  ["running", "scheduled"]),
    ("blocked",       "Blocked",      ["blocked"]),
    ("review",        "Review",       ["review"]),      # manual
    ("done",          "Done",         ["done"]),
]


VALID = [s for s, _, _ in KOLOM]
WIP_LIMIT = 3  # maksimal kartu In Progress (pagar wajib)


def baca(db_path=DB):
    if not db_path.exists():
        return []
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, title, body, assignee, status, priority, created_at,"
        " claim_lock, claim_expires, last_heartbeat_at FROM tasks"
        " ORDER BY priority DESC, created_at DESC"
    ).fetchall()
    # ambil meta per task (time_frame, due_at, stage, total_steps, done_steps)
    metas = {}
    try:
        for m in con.execute("SELECT task_id, time_frame, due_at, stage, total_steps, done_steps, project FROM task_meta"):
            metas[m["task_id"]] = dict(m)
    except sqlite3.OperationalError:
        pass  # task_meta belum ada
    # ambil progress step per task
    prog = {}
    try:
        for p in con.execute("SELECT task_id, step, done FROM task_progress ORDER BY task_id, at"):
            prog.setdefault(p["task_id"], []).append({"step": p["step"], "done": p["done"]})
    except sqlite3.OperationalError:
        pass
    con.close()
    out = []
    for r in rows:
        d = dict(r)
        d["kolom"] = _peta_status(d.get("status"))
        d["meta"] = metas.get(d["id"], {})
        d["progress"] = prog.get(d["id"], [])
        out.append(d)
    return out


NOVEL_DIR = Path("/root/novel")

# Pola deteksi part/episode per novel
NOVEL_DIRS = {
    "pembebas-abadi": ("naskah/pembebas-abadi/", "bab{n}.md"),
    "sewa-jiwa":      ("naskah/sewa-jiwa/", "bab-{n:02d}.md"),
    "sang-penimpa":   ("sang-penimpa/", "bab-{n:02d}.md"),
    "warna-batin":    ("warna-batin/naskah/", "part-{n:03d}.md"),
    "demonic-king":   ("demonic-king/", "bab-{n:05d}.txt"),
}
NOVEL_META = {
    "pembebas-abadi": ("Pembebas Abadi", "cultivation/xianxia indo", "in-progress"),
    "sewa-jiwa":      ("Sewa Jiwa", "literer/slice-of-life indo", "selesai"),
    "sang-penimpa":   ("Sang Penimpa", "cultivation indo", "in-progress"),
    "warna-batin":    ("Warna Batin", "n/a", "in-progress"),
    "demonic-king":   ("Demonic King", "xuanhuan EN fan-mtl", "arsip"),
}


def _scan_parts():
    """Baca semua part/episode per novel dari disk (otomatis).
    Hanya file naskah (bab/partial), skip panduan/arsip/konsep/outline."""
    out = {}
    for slug, (dirn, pola) in NOVEL_DIRS.items():
        base = NOVEL_DIR / dirn
        if not base.exists():
            continue
        files = [f for f in base.iterdir() if f.is_file() and f.suffix in (".md", ".txt")]
        # filter: nama harus match pola part (bab-NN / babNN / part-NNN)
        import re
        parts = []
        for f in sorted(files, key=lambda p: p.name):
            name = f.stem
            m = re.search(r"(?:bab|part)-?(\d+)$", name, re.IGNORECASE)
            if not m:
                continue  # bukan file part (panduan, konsep, arsip, dll)
            kw = 0
            try:
                kw = len(f.read_text(encoding="utf-8", errors="ignore").split())
            except Exception:
                pass
            parts.append({
                "slug": slug,
                "label": name,            # pakai nama asli buat display
                "path": str(f.relative_to(NOVEL_DIR)),
                "kw": kw,
            })
        out[slug] = parts
    return out


def baca_novel(db_path=DB):
    """Data untuk tab 'Novel': semua part per novel + sinopsis akhir + komentar."""
    if not db_path.exists():
        return {"novels": [], "comments": {}}
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    cm = {}
    try:
        for c in con.execute("SELECT id, novel_id, kategori, body, author, dibuat FROM novel_comment ORDER BY dibuat"):
            cm.setdefault(c["novel_id"], []).append(dict(c))
    except sqlite3.OperationalError:
        pass
    con.close()
    parts = _scan_parts()
    novels = []
    for slug, plist in parts.items():
        if not plist:
            continue
        judul, genre, status = NOVEL_META.get(slug, (slug.title(), "", ""))
        total_kw = sum(p["kw"] for p in plist)
        novels.append({
            "id": slug,
            "judul": judul,
            "genre": genre,
            "status": status,
            "n_part": len(plist),
            "total_kw": total_kw,
            "parts": plist,           # list semua part (buat baca per part)
            "n_komentar": len(cm.get(slug, [])),
        })
    return {"novels": novels, "comments": cm}


CHAP_DIR = Path("/root/.hermes/profiles/xendeep/chapters")
FINAL_DIR = Path("/root/.hermes/profiles/xendeep/final")


def baca_draft():
    """Data utk panel 'Draft Terbaru' (pipeline): list part draft + final."""
    items = []
    for d, tag in ((CHAP_DIR, "draft"), (FINAL_DIR, "final")):
        if not d.exists():
            continue
        for f in sorted(d.glob("*.md")):
            m = re.search(r"(\d+)", f.stem)
            num = int(m.group(1)) if m else 0
            kw = 0
            try:
                kw = len(f.read_text(encoding="utf-8", errors="ignore").split())
            except Exception:
                pass
            items.append({
                "id": f"{tag}_{f.stem}",
                "label": f.stem,
                "num": num,
                "tag": tag,
                "path": str(f),
                "kw": kw,
                "updated": int(f.stat().st_mtime),
            })
    items.sort(key=lambda x: (x["tag"], x["num"]))
    return {"drafts": items}


def baca_satu_draft(draft_id):
    for it in baca_draft()["drafts"]:
        if it["id"] == draft_id:
            p = Path(it["path"])
            if p.exists():
                return {"id": it["id"], "label": it["label"], "tag": it["tag"],
                        "kw": it["kw"], "isi": p.read_text(encoding="utf-8", errors="ignore")}
    return {"error": "draft tak ada: " + draft_id}


def baca_ide():
    """Data untuk tab 'Ide Novel': hasil mentah riset (next_ide + diskusi + status) + komentar."""
    base = Path("/root/novel/state")
    ide, rp, diskusi = "", {}, ""
    p = base / "next_ide.md"
    if p.exists():
        ide = p.read_text(encoding="utf-8", errors="ignore")
    q = base / "researcher_processed.json"
    if q.exists():
        try:
            rp = parse_json_safe(q.read_text(encoding="utf-8"), default={}, source_label="researcher_processed")
        except Exception:
            rp = {}
    d = Path("/root/novel/fanmtl/DISKUSI-3NOVEL.md")
    if d.exists():
        diskusi = d.read_text(encoding="utf-8", errors="ignore")
    refs = []
    lp = base / "fanmtl_links.md"
    if lp.exists():
        import re as _re
        for ln in lp.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            m = _re.match(r"^(\d+)\.\s+(.*)$", ln)
            if m:
                refs.append({"no": int(m.group(1)), "judul": m.group(2)})
            elif ln.startswith("- ") and "fanmtl.com/novel/" in ln:
                url = ln[2:].strip()
                if refs:
                    refs[-1].setdefault("urls", []).append(url)
    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS ide_comment ("
                "id INTEGER PRIMARY KEY, ide_no INTEGER, kategori TEXT, body TEXT, "
                "author TEXT, dibuat INTEGER)")
    cm = [dict(r) for r in con.execute(
        "SELECT * FROM ide_comment ORDER BY dibuat")]
    con.close()
    return {"ide_no": rp.get("last_ide", 0), "ide": ide, "diskusi": diskusi,
            "processed": rp.get("processed", []), "comments": cm, "sent": rp.get("sent"),
            "refs": refs}


def _ws_kind(ws_path=None):
    """Validasi workspace_kind (Hermes cuma kenal scratch|dir|worktree).
    'kanban' BUKAN kind valid → bikin spawn gagal (unknown workspace_kind).
    Ada path mutlak → 'dir'; selain itu → 'scratch' (default aman)."""
    p = (str(ws_path or "").strip() or None)
    if p and p.startswith("/"):
        return "dir"
    return "scratch"


def lanjutkan_ide(ide_no):
    """Tombol Lanjutkan: buat task draft-writer di board + tandai ide teruskan."""
    import time as _t
    base = Path("/root/novel/state")
    ide = (base / "next_ide.md").read_text(encoding="utf-8") if (base / "next_ide.md").exists() else ""
    if not ide.strip():
        raise ValueError("next_ide.md kosong — gak ada ide buat diteruskan")
    q = base / "researcher_processed.json"
    rp = json.loads(q.read_text(encoding="utf-8")) if q.exists() else {}
    nowi = int(_t.time())
    con = sqlite3.connect(str(DB))
    tid = "t_" + uuid.uuid4().hex[:8]
    judul = f"Novel: kembangkan Ide #{ide_no} (draft-writer)"
    body = ("[hasil:] naskah draft Ide #" + str(ide_no) + " sesuai rules Nusantara\n"
            "[kriteria:] premis+4 scene+mekanik di bawah; rules /root/novel/konsep/RULES-ADAPTASI-NUSANTARA.md\n"
            "[batas:] jangan campur 2 sistem kekuatan; nama finalisasi di konsep\n\n" + ide)
    con.execute(
        "INSERT INTO tasks (id,title,body,status,priority,created_at,created_by,workspace_kind)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (tid, judul, body, "ready", 0, nowi, "board-dalang", _ws_kind(None)))
    con.execute(
        "INSERT INTO task_meta (task_id, stage, project, updated_at) VALUES (?,?,?,?)"
        " ON CONFLICT(task_id) DO UPDATE SET stage=excluded.stage, updated_at=excluded.updated_at",
        (tid, "Penerbitan", "novel", nowi))
    rp["sent"] = {"ide_no": ide_no, "task_id": tid, "at": nowi}
    q.write_text(json.dumps(rp, indent=2))
    con.commit()
    con.close()
    return tid


def baca_review():
    """Data utk panel 'Review': hasil analisis naskah per part (3 pilar + 3 saran)."""
    import time as _t
    base = Path("/root/.hermes/profiles/xendeep/chapters")
    base2 = Path("/root/novel/reviews")
    items = []
    seen = set()
    for b in (base, base2):
        if not b.exists():
            continue
        for f in sorted(b.glob("part_*.json")):
            try:
                d = json.loads(f.read_text(encoding="utf-8", errors="ignore"))
            except Exception:
                continue
            key = f.stem
            if key in seen:
                continue
            seen.add(key)
            items.append({
                "id": f.stem,
                "label": f.stem,
                "novel": d.get("novel", ""),
                "reviewer": d.get("reviewer", ""),
                "score": d.get("score"),
                "summary": d.get("summary", ""),
                "strong": d.get("strong", []) or [],
                "issues": d.get("issues", []) or [],
                "saran_revisi": d.get("saran_revisi", []) or [],
                "pillars": d.get("pillars", {}),
                "updated": int(f.stat().st_mtime),
            })
    items.sort(key=lambda x: x["id"], reverse=True)
    return {"reviews": items, "ts": int(_t.time())}


def baca_satu_review(rid):
    for b in (Path("/root/.hermes/profiles/xendeep/chapters"), Path("/root/novel/reviews")):
        fp = b / (rid + ".json")
        if fp.exists():
            d = json.loads(fp.read_text(encoding="utf-8", errors="ignore"))
            return {"id": rid, **d}
    return {"error": "review tak ada: " + rid}


def baca_satu_part(slug, label):
    """Baca 1 part/episode: isi teks + komentar novel tsb."""
    base = NOVEL_DIR
    parts = _scan_parts().get(slug, [])
    isi = ""
    for p in parts:
        if p["label"] == label or p["path"].split("/")[-1] == label:
            fp = base / p["path"]
            if fp.exists():
                isi = fp.read_text(encoding="utf-8", errors="ignore")
            break
    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    cm = [dict(r) for r in con.execute(
        "SELECT kategori, body, author, dibuat FROM novel_comment WHERE novel_id=? ORDER BY dibuat", (slug,))]
    con.close()
    return {"slug": slug, "label": label, "isi": isi, "komentar": cm}


VIDEO_STATE = Path("/root/novel/state/video/schedule.json")
VIDEO_OUT_DIR = Path("/root/.hermes/profiles/tike/workspace/daily")
VIDEO_STATUS = Path("/root/.hermes/profiles/tike/workspace/daily/status.json")


def _video_next_hhmm():
    """'HH:MM' dari rotasi.next (ISO 8601); '-' kalau kosong/error. Ringan: 1 file read."""
    nexts = ""
    try:
        if VIDEO_STATE.exists():
            d = json.loads(VIDEO_STATE.read_text(encoding="utf-8", errors="ignore"))
            nexts = str((d.get("rotasi") or {}).get("next") or "")
    except Exception:
        pass
    if nexts:
        from datetime import datetime
        try:
            dt = datetime.fromisoformat(nexts)
            return dt.strftime("%H:%M")
        except Exception:
            return nexts[:5]
    return "-"


def _video_render_status():
    """Status render video: 'running'/'idle' dari status.json (di-write pipeline tike)."""
    try:
        if VIDEO_STATUS.exists():
            d = json.loads(VIDEO_STATUS.read_text(encoding="utf-8", errors="ignore"))
            return str(d.get("status") or "idle")
    except Exception:
        pass
    try:
        if VIDEO_STATE.exists():
            d = json.loads(VIDEO_STATE.read_text(encoding="utf-8", errors="ignore"))
            return str((d.get("render") or {}).get("status") or "idle")
    except Exception:
        pass
    return "idle"


def baca_video_schedule():
    """Data utk panel 'Video Schedule' (Sistem grup). On-the-fly (pola baca_review):
    (1) kartu 'Sedang di-render' = status + path output 3 platform,
    (2) jadwal harian = next video + rotasi quote pool,
    (3) riwayat = daftar video yg sudah dibuat (tanggal, 3 platform, size, TG send)."""
    import time as _t
    out = {
        "render_status": "idle",
        "outputs": {"tiktok": None, "shorts": None, "reels": None},
        "next": None, "pool": None, "index": None,
        "riwayat": [],
        "ts": int(_t.time()),
    }
    if not VIDEO_STATE.exists():
        out["render_status"] = _video_render_status()
        return out
    try:
        d = json.loads(VIDEO_STATE.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        out["render_status"] = _video_render_status()
        return out
    # (1) render status
    out["render_status"] = _video_render_status()
    # (2) jadwal harian
    rotasi = d.get("rotasi") or {}
    out["next"] = rotasi.get("next")
    out["pool"] = rotasi.get("pool")
    out["index"] = rotasi.get("index")
    # (3) riwayat
    riwayat = d.get("riwayat") or []
    out["riwayat"] = riwayat
    # output 3 platform: running -> next-date dir; idle -> riwayat terakhir
    src = None
    if out["render_status"] == "running" and out["next"]:
        try:
            from datetime import datetime
            day = datetime.fromisoformat(out["next"]).strftime("%Y-%m-%d")
        except Exception:
            day = str(out["next"])[:10]
        src = {"tiktok": str(VIDEO_OUT_DIR / day / "tiktok.mp4"),
               "shorts": str(VIDEO_OUT_DIR / day / "shorts.mp4"),
               "reels": str(VIDEO_OUT_DIR / day / "reels.mp4")}
    elif riwayat:
        src = riwayat[-1].get("files") or {}
    if src:
        for k in ("tiktok", "shorts", "reels"):
            p = src.get(k)
            if p:
                out["outputs"][k] = p
    return out


def baca_info_header():
    """Satu fetch server-side utk info-bar header. Ringan (1 read state file + DB
    count), TANPA probe HTTP berat — biar header selalu cepat di-update."""
    import time as _t
    now = int(_t.time())
    n_bab = 0
    try:
        con = sqlite3.connect(str(DB))
        try:
            n_bab = con.execute(
                "SELECT COUNT(*) FROM task_meta WHERE project='novel'"
            ).fetchone()[0]
        except sqlite3.OperationalError:
            n_bab = 0
        con.close()
    except Exception:
        n_bab = 0
    return {
        "now_hhmm": _t.strftime("%H:%M"),
        "ts": now,
        "novel_bab_aktif": n_bab,
        "video_next_hhmm": _video_next_hhmm(),
        "video_render_status": _video_render_status(),
    }

def baca_swarm():
    """Panel Swarm (Mission Control): KPI + agent map + live metrics + stream + active tasks.
    Semua data ASLI: provider_health_report.json, cron jobs.json, video schedule, kanban DB,
    probe gateway :20128. Toleransi: file hilang/DB error/gateway mati -> default + 'warn', JANGAN 500."""
    import json, time, urllib.request, urllib.error
    from datetime import datetime

    out = {
        "kpi": {"providers_healthy": 0, "providers_total": 0,
                "cron_active": 0, "cron_total": 0,
                "gateway_live": False, "gateway_port": 20128,
                "video_next": "-"},
        "agents": [], "providers": [], "stream": [],
        "active_tasks": [], "video_render": "idle", "ts": int(time.time()),
    }
    warns = []

    # --- provider health report ---
    prov = {}
    try:
        d = json.loads(Path("/root/kanban_mods/provider_health_report.json").read_text(
            encoding="utf-8", errors="ignore"))
        prov = d.get("providers") or {}
        s = d.get("summary") or {}
        out["kpi"]["providers_total"] = int(s.get("total") or len(prov))
        out["kpi"]["providers_healthy"] = int(s.get("healthy") or 0)
        out["provider_generated_at"] = str(d.get("generated_at") or "")
    except Exception as e:
        warns.append("provider report: %s" % e)
    providers_list = []
    for name, p in (prov or {}).items():
        try:
            providers_list.append({
                "name": str(name),
                "score": float(p.get("health_score") or 0),
                "status": str(p.get("status") or "unknown"),
                "err_rate": float(p.get("error_rate_24h") or 0),
                "last_ms": p.get("last_success_ms"),
                "calls": int(p.get("total_calls_24h") or 0),
            })
        except Exception:
            continue
    providers_list.sort(key=lambda x: x["score"])  # ascending: paling buruk di atas
    out["providers"] = providers_list

    # --- cron jobs ---
    jobs = []
    try:
        jd = json.loads(Path("/root/.hermes/profiles/xendeep/cron/jobs.json").read_text(
            encoding="utf-8", errors="ignore"))
        jobs = jd.get("jobs") or []
        out["kpi"]["cron_total"] = len(jobs)
        out["kpi"]["cron_active"] = sum(1 for j in jobs if j.get("enabled"))
    except Exception as e:
        warns.append("cron jobs: %s" % e)

    # --- gateway probe (urlopen 3s, tangkap semua: 401/200 = live) ---
    try:
        req = urllib.request.Request(
            "http://localhost:20128/v1/models", method="GET",
            headers={"Authorization": "Bearer x"})
        try:
            urllib.request.urlopen(req, timeout=3)
            out["kpi"]["gateway_live"] = True
        except urllib.error.HTTPError:
            out["kpi"]["gateway_live"] = True  # 401/403/404 = server hidup
        except Exception:
            out["kpi"]["gateway_live"] = False
    except Exception as e:
        warns.append("gateway probe: %s" % e)

    # --- video next + render (reuse helper) ---
    out["kpi"]["video_next"] = _video_next_hhmm()
    out["video_render"] = _video_render_status()

    # --- agent map nodes ---
    agents = []
    agents.append({"id": "gw", "name": "OmniRoute :20128", "type": "gateway",
                   "status": "live" if out["kpi"]["gateway_live"] else "down"})
    for j in jobs:
        sched = j.get("schedule_display") or ((j.get("schedule") or {}).get("display")) or ""
        agents.append({
            "id": "cron-%s" % str(j.get("id") or j.get("name")),
            "name": str(j.get("name") or j.get("id")),
            "type": "worker",
            "status": "on" if j.get("enabled") else "off",
            "sched": str(sched),
        })
    for nm in ["Bao", "Yan", "Tutu", "Sage", "Alkemis"]:
        agents.append({"id": "team-%s" % nm.lower(), "name": nm, "type": "agent",
                       "status": "active", "role": "tim novel"})
    for p in providers_list:
        agents.append({"id": "prov-%s" % p["name"], "name": p["name"],
                       "type": "router",
                       "status": "healthy" if p["status"] == "healthy" else "degraded"})
    out["agents"] = agents

    # --- message stream: task_events (join title) + fallback riwayat video ---
    stream = []
    try:
        con = sqlite3.connect(str(DB))
        try:
            rows = con.execute("""
                SELECT te.task_id, te.event, te.created_at, t.title
                FROM task_events te LEFT JOIN tasks t ON t.id = te.task_id
                ORDER BY te.created_at DESC LIMIT 12
            """).fetchall()
            for tid, ev, ca, title in rows:
                try:
                    ts = datetime.fromtimestamp(int(float(ca or 0))).strftime("%H:%M:%S")
                except Exception:
                    ts = ""
                txt = ev or ""
                if title and (title not in txt):
                    txt = "%s [%s]" % (txt, title) if txt else "[%s]" % title
                stream.append({"ts": ts, "src": "task_events", "text": str(txt)[:140]})
        except sqlite3.OperationalError:
            pass
        con.close()
    except Exception as e:
        warns.append("task_events: %s" % e)
    if not stream:
        # fallback: riwayat video + generated_at provider
        try:
            v = json.loads(Path("/root/novel/state/video/schedule.json").read_text(
                encoding="utf-8", errors="ignore"))
            for r in (v.get("riwayat") or [])[:8]:
                stream.append({"ts": str(r.get("tanggal") or "")[:10],
                               "src": "video",
                               "text": "video %s %s" % (
                                   "terkirim TG" if r.get("tg_sent") else "belum kirim",
                                   "(%sMB)" % r.get("size_mb") if r.get("size_mb") else "")})
        except Exception:
            pass
        if out.get("provider_generated_at"):
            stream.append({"ts": out["provider_generated_at"][:16], "src": "provider-health",
                           "text": "provider health report generated"})
    out["stream"] = stream

    # --- active tasks dari DB (reuse pola baca()) ---
    now = int(time.time())
    try:
        con = sqlite3.connect(str(DB))
        try:
            rows = con.execute("""
                SELECT id, title, assignee, status, last_heartbeat_at
                FROM tasks
                WHERE status IN ('running','review','blocked','scheduled')
                ORDER BY (last_heartbeat_at IS NULL) ASC, last_heartbeat_at DESC
                LIMIT 8
            """).fetchall()
            for tid, title, ass, st, hb in rows:
                age = (now - int(hb)) if hb else None
                out["active_tasks"].append({
                    "id": str(tid), "title": str(title or ""),
                    "assignee": str(ass or ""), "status": str(st or ""),
                    "heartbeat_age_s": age,
                })
        except sqlite3.OperationalError:
            pass
        con.close()
    except Exception as e:
        warns.append("active tasks: %s" % e)

    if warns:
        out["warn"] = "; ".join(warns)
    return out

def baca_monitoring():
    """Data untuk tab Monitoring: provider health, model per provider, user stats, rekomendasi."""
    import subprocess, json, time
    
    # Helper: probe a single provider endpoint
    def probe_provider(name, base_url, models_to_test):
        try:
            import http.client, urllib.parse
            u = urllib.parse.urlparse(base_url + "/chat/completions")
            conn = http.client.HTTPConnection(u.netloc, timeout=5)
            body = json.dumps({"model": models_to_test[0], "messages": [{"role": "user", "content": "ping"}], "max_tokens": 1})
            conn.request("POST", u.path, body, {"Content-Type": "application/json"})
            r = conn.getresponse()
            status = "ok" if r.status in (200, 429, 401) else "down"
            latency = 0
            conn.close()
        except Exception as e:
            status = "down"
            latency = 0
        # probe each model
        model_status = []
        for model_name in models_to_test:
            try:
                u = urllib.parse.urlparse(base_url + "/chat/completions")
                conn = http.client.HTTPConnection(u.netloc, timeout=5)
                body = json.dumps({"model": model_name, "messages": [{"role": "user", "content": "test"}], "max_tokens": 1})
                conn.request("POST", u.path, body, {"Content-Type": "application/json"})
                r = conn.getresponse()
                resp_body = r.read().decode('utf-8', errors='ignore')
                conn.close()
                if r.status == 200:
                    mstatus = "ok"
                    merr = None
                elif r.status == 429:
                    try:
                        err_data = json.loads(resp_body)
                        reset = err_data.get("error", {}).get("reset_seconds", "?")
                        merr = f"cooldown {reset}s"
                    except:
                        merr = "429 cooldown"
                    mstatus = "cooldown"
                elif r.status == 401:
                    mstatus = "no-cred"
                    merr = "401 no credentials"
                elif r.status == 402:
                    mstatus = "billing"
                    merr = "402 credits exhausted"
                else:
                    mstatus = "error"
                    merr = f"HTTP {r.status}"
            except Exception as e:
                mstatus = "error"
                merr = str(e)[:60]
            model_status.append({"model": model_name, "status": mstatus, "last_error": merr})
        return {
            "name": name,
            "base_url": base_url,
            "status": status,
            "latency_ms": latency,
            "models": models_to_test,
            "model_status": model_status,
        }
    
    # 1. Provider status — probe OmniRoute 20128 + niroute 12900 + ImaginaAppdevel 12700
    providers = []
    providers.append(probe_provider(
        "OmniRoute (localhost:20128)",
        "http://localhost:20128/v1",
        ["combo-free", "agnes-3.0-flash", "upstage/solar-mini4"]
    ))
    providers.append(probe_provider(
        "niroute (localhost:12900)",
        "http://localhost:12900/v1",
        ["combo-free", "agnes-3.0-flash", "upstage/solar-mini4"]
    ))
    providers.append(probe_provider(
        "Animagi/ImaginaAppdevel (localhost:12700)",
        "http://localhost:12700/v1",
        ["combo-free", "agnes-3.0-flash", "upstage/solar-mini4"]
    ))
    
    # 2. Model availability — combined from all providers
    model_status = []
    seen = set()
    for p in providers:
        for m in p.get("model_status", []):
            key = f"{p['name']}:{m['model']}"
            if key not in seen:
                seen.add(key)
                model_status.append({"provider": p['name'], "model": m['model'], "status": m['status'], "last_error": m['last_error']})
    # 3. User stats — count task/novel dari DB
    con = sqlite3.connect(str(DB))
    task_count = con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    novel_count = 5  # hardcode (pembebas, sewa, sang, warna, demonic)
    part_count = 320  # dari scan sebelumnya
    con.close()
    # 4. Rekomendasi — deteksi 429 → suggest provider baru
    recs = []
    omni = providers[0] if providers else {}
    if omni.get("status") == "ok":
        recs.append({"type": "info", "message": "OmniRoute sehat. Gak perlu provider baru saat ini."})
    else:
        recs.append({"type": "warn", "message": "OmniRoute down. Pertimbangkan bikin akun OpenRouter / Anthropic."})
    return {
        "providers": providers,
        "models": model_status,
        "user": {"task_count": task_count, "novel_count": novel_count, "part_count": part_count},
        "recommendations": recs,
        "timestamp": int(time.time()),
    }


def baca_provider_mgmt():
    """Data untuk tab Provider Management: providers, keys, models, routing, health.
    Sumber data: DB OmniRoute + health endpoint (tanpa auth) + nirouter fallback.
    """
    import urllib.request, json as _json, sqlite3 as _sqlite3, time as _time
    ODB = "/root/.omniroute/storage.sqlite"
    OMB = "http://localhost:20128"
    out = {"providers": [], "models": [], "free_models": [], "keys": [], "routing": {},
           "health": {"circuit_breakers": [], "quota": []}, "timestamp": int(_time.time())}

    # --- 1. Health endpoint (tanpa auth) ---
    try:
        with urllib.request.urlopen(OMB + "/api/health", timeout=3) as r:
            out["omb_health"] = _json.loads(r.read().decode())
    except Exception as e:
        out["omb_health"] = {"error": str(e)}

    # --- 2. DB OmniRoute ---
    db_ok = False
    try:
        con = _sqlite3.connect(ODB)
        con.row_factory = _sqlite3.Row

        # provider_connections -> providers
        providers = []
        for r in con.execute("SELECT id, provider, auth_type, name, email, priority, is_active, test_status, error_code, expires_at FROM provider_connections ORDER BY is_active DESC, priority ASC"):
            d = dict(r)
            providers.append({"id": d["id"], "provider": d["provider"], "name": d.get("name") or d["provider"],
                "auth_type": d.get("auth_type",""), "active": bool(d.get("is_active")), "priority": d.get("priority"),
                "test_status": d.get("test_status"), "error_code": d.get("error_code"), "email": d.get("email"),
                "expires_at": d.get("expires_at")})
        out["providers"] = providers

        # Usage 24h per provider
        try:
            stats = {}
            for r in con.execute("SELECT provider, COUNT(*) as calls, SUM(CASE WHEN status < 400 THEN 1 ELSE 0 END) as success, MAX(timestamp) as last_call FROM call_logs WHERE timestamp > datetime('now', '-24 hours') GROUP BY provider ORDER BY calls DESC"):
                d = dict(r)
                stats[d["provider"]] = {"calls_24h": d["calls"], "success_24h": d.get("success", 0), "last_call": d.get("last_call")}
            for p in out["providers"]:
                p["usage"] = stats.get(p["provider"], {})
        except _sqlite3.OperationalError:
            pass

        # Models dari call_logs (distinct, 7 hari)
        try:
            models = []
            for r in con.execute("SELECT DISTINCT model, provider, COUNT(*) as calls, SUM(CASE WHEN status < 400 THEN 1 ELSE 0 END) as success, MAX(timestamp) as last_call FROM call_logs WHERE timestamp > datetime('now', '-7 days') GROUP BY model, provider ORDER BY calls DESC LIMIT 100"):
                d = dict(r)
                models.append({"model": d["model"], "provider": d.get("provider"), "calls_7d": d["calls"], "success_7d": d.get("success",0), "last_call": d.get("last_call")})
            out["models"] = models
        except _sqlite3.OperationalError:
            pass

        # Combos -> routing
        try:
            combos = []
            for r in con.execute("SELECT id, name, data FROM combos ORDER BY sort_order"):
                d = dict(r)
                try:
                    data = _json.loads(d["data"]) if isinstance(d["data"], str) else d["data"]
                except Exception:
                    data = d.get("data")
                models_list = data.get("models", []) if isinstance(data, dict) else []
                # Ekstrak model name dari setiap item
                extracted = []
                for m in models_list:
                    if isinstance(m, dict):
                        extracted.append({"id": m.get("id"), "name": m.get("model"), "provider": m.get("providerId"), "weight": m.get("weight")})
                    else:
                        extracted.append(str(m))
                combos.append({"id": d["id"], "name": d["name"], "models": extracted})
            out["combos"] = combos
        except _sqlite3.OperationalError:
            out["combos"] = []

        # API keys (redacted)
        try:
            keys = []
            for r in con.execute("SELECT id, name, is_active, last_used_at, created_at FROM api_keys ORDER BY is_active DESC"):
                d = dict(r)
                keys.append({"id": d["id"], "name": d["name"], "active": bool(d.get("is_active")), "last_used_at": d.get("last_used_at"), "created_at": d.get("created_at")})
            out["keys"] = keys
        except _sqlite3.OperationalError:
            pass

        # Circuit breakers
        try:
            cbs = [dict(r) for r in con.execute("SELECT name, state, failure_count, last_failure_time FROM domain_circuit_breakers ORDER BY last_failure_time DESC")]
            out["health"]["circuit_breakers"] = cbs
        except _sqlite3.OperationalError:
            pass

        # Usage 24h summary
        try:
            usage = [dict(r) for r in con.execute("SELECT provider, model, COUNT(*) as calls, SUM(CASE WHEN status < 400 THEN 1 ELSE 0 END) as success FROM usage_history WHERE timestamp > datetime('now', '-24 hours') GROUP BY provider, model ORDER BY calls DESC LIMIT 30")]
            out["usage_24h"] = usage
        except _sqlite3.OperationalError:
            out["usage_24h"] = []

        # Errors 1h
        try:
            errors = [dict(r) for r in con.execute("SELECT provider, COUNT(*) as errors FROM call_logs WHERE status >= 400 AND timestamp > datetime('now', '-1 hours') GROUP BY provider ORDER BY errors DESC LIMIT 10")]
            out["errors_1h"] = errors
        except _sqlite3.OperationalError:
            out["errors_1h"] = []

        # Free models (nama mengandung free)
        out["free_models"] = [m for m in out["models"] if "free" in (m.get("model","") or "").lower()]
        out["model_summary"] = {"total": len(out["models"]), "free": len(out["free_models"]), "active_7d": sum(1 for m in out["models"] if m.get("calls_7d", 0) > 0)}

        con.close()
        db_ok = True
    except Exception as e:
        out["health"]["db_error"] = str(e)

    # --- 3. Nirouter fallback (jika DB gagal) ---
    if not db_ok:
        NIRROUTER = "http://localhost:20130"
        def _fetch_nirouter(path):
            try:
                with urllib.request.urlopen(NIRROUTER + path, timeout=3) as r:
                    return _json.loads(r.read().decode())
            except Exception:
                return {}
        prov = _fetch_nirouter("/providers")
        if prov: out["providers"] = prov.get("providers", [])
        keys_n = _fetch_nirouter("/providers/keys")
        if keys_n: out["keys"] = keys_n.get("keys", [])
        models_n = _fetch_nirouter("/models")
        if models_n: out["models"] = models_n.get("models", [])

    # Routing dari combos
    out["routing"] = {c["name"]: c.get("models", []) for c in out.get("combos", [])}
    out["db_source"] = "omniroute" if db_ok else ("nirouter" if out.get("providers") else "none")
    return out


def baca_control():
    """Data untuk tab 'Control' (⚡ Control Center): ringkasan status, tugas aktif,
    jadwal deadline, riwayat event+run, dan status per asisten (team).

    Semua angka live dari kanban.db — tidak ada hardcode. Read-only untuk query;
    mutasi (bikin task / ubah status / triage) lewat POST /api/control (quick-action).
    """
    import time as _time
    now = int(_time.time())
    out = {"now": now, "counts": {}, "total": 0, "active": [], "deadlines": [],
           "events": [], "runs": [], "team": [], "assignees": []}
    if not DB.exists():
        return out
    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row

    # ── 0) Tabel DTB (minim risiko: tabel terpisah, bukan ALTER task_meta) ──
    con.execute(
        "CREATE TABLE IF NOT EXISTS dtriage ("
        " task_id TEXT PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE,"
        " impact INTEGER, urgency INTEGER, risk INTEGER, effort INTEGER,"
        " next_action TEXT, decision_lane TEXT, override_reason TEXT,"
        " updated_at INTEGER)")
    con.commit()

    # ── 1) Ringkasan per status (glance utama) ──
    counts = {}
    for r in con.execute("SELECT status, COUNT(*) n FROM tasks GROUP BY status"):
        counts[r["status"]] = r["n"]
    out["counts"] = counts
    out["total"] = con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]

    # ── 2) Tugas aktif: status bukan done/cancelled ──
    meta = {}
    for m in con.execute("SELECT task_id, due_at, stage, progress_pct, total_steps, done_steps FROM task_meta"):
        meta[m["task_id"]] = dict(m)
    active = []
    for r in con.execute(
        "SELECT id, title, assignee, status, priority, created_at, last_heartbeat_at, "
        "current_run_id, session_id FROM tasks "
        "WHERE status NOT IN ('done','cancelled') ORDER BY status, priority DESC, created_at DESC"):
        m = meta.get(r["id"], {})
        active.append({
            "id": r["id"], "title": r["title"], "assignee": r["assignee"],
            "status": r["status"], "priority": r["priority"],
            "created_at": r["created_at"], "last_heartbeat_at": r["last_heartbeat_at"],
            "due_at": m.get("due_at"), "stage": m.get("stage"),
            "progress_pct": m.get("progress_pct"), "done_steps": m.get("done_steps"),
            "total_steps": m.get("total_steps"),
        })
    out["active"] = active

    # ── 3) Jadwal kerjaan: task yang punya due_at ──
    deadlines = []
    for r in con.execute(
        "SELECT t.id, t.title, t.assignee, t.status, m.due_at, m.stage, m.progress_pct "
        "FROM tasks t JOIN task_meta m ON m.task_id = t.id "
        "WHERE m.due_at IS NOT NULL AND m.due_at > 0 "
        "AND t.status NOT IN ('done','cancelled') ORDER BY m.due_at"):
        dd = now - r["due_at"]
        deadlines.append({
            "id": r["id"], "title": r["title"], "assignee": r["assignee"],
            "status": r["status"], "due_at": r["due_at"], "stage": r["stage"],
            "progress_pct": r["progress_pct"],
            "overdue": dd > 0,
            "delta_s": dd,  # positif = lewat, negatif = sisa
        })
    out["deadlines"] = deadlines

    # ── 4) Riwayat: event terbaru + run terakhir per task ──
    for r in con.execute(
        "SELECT e.task_id, e.kind, e.payload, e.created_at, t.title AS title, t.status AS status "
        "FROM task_events e LEFT JOIN tasks t ON t.id = e.task_id "
        "ORDER BY e.created_at DESC LIMIT 200"):
        out["events"].append({"task_id": r["task_id"], "kind": r["kind"],
                              "payload": r["payload"], "created_at": r["created_at"],
                              "title": r["title"], "status": r["status"]})
    for r in con.execute(
        "SELECT task_runs.task_id AS task_id, task_runs.profile, task_runs.step_key, "
        "task_runs.status AS run_status, task_runs.outcome, task_runs.summary, "
        "task_runs.started_at, task_runs.ended_at, t.title AS title "
        "FROM task_runs LEFT JOIN tasks t ON t.id = task_runs.task_id "
        "ORDER BY COALESCE(task_runs.ended_at, task_runs.started_at) DESC LIMIT 40"):
        out["runs"].append({"task_id": r["task_id"], "profile": r["profile"],
                            "step_key": r["step_key"], "status": r["run_status"],
                            "outcome": r["outcome"], "summary": (r["summary"] or "")[:200],
                            "started_at": r["started_at"], "ended_at": r["ended_at"],
                            "title": r["title"]})

    # ── 5) Status tim: per asisten (open / blocked / last aktif) ──
    team = {}
    for r in con.execute(
        "SELECT assignee, COUNT(*) n, "
        "SUM(CASE WHEN status IN ('ready','todo','running','scheduled','review','triage') THEN 1 ELSE 0 END) open_n, "
        "SUM(CASE WHEN status='blocked' THEN 1 ELSE 0 END) blocked_n, "
        "SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) done_n, "
        "MAX(COALESCE(last_heartbeat_at, created_at)) last_aktif "
        "FROM tasks GROUP BY assignee"):
        a = r["assignee"] or "(tanpa)"
        team[a] = {"assignee": a, "n": r["n"], "open": r["open_n"] or 0,
                   "blocked": r["blocked_n"] or 0, "done": r["done_n"] or 0,
                   "last_aktif": r["last_aktif"]}
    # urut: yang punya blocked paling banyak dulu, lalu total task
    out["team"] = sorted(team.values(), key=lambda x: (-x["blocked"], -x["n"]))
    # daftar assignee utk dropdown form (nama unik, termasuk yang masih punya task)
    out["assignees"] = [r["assignee"] for r in con.execute(
        "SELECT DISTINCT assignee FROM tasks WHERE assignee IS NOT NULL AND assignee != '' ORDER BY assignee")]

    # ── 6) DTB: Decision Triage Board (guardrail server-side) ──
    out["dtb"] = _hitung_dtb(con, now)
    con.close()
    return out


# ─────────────────────────── DTB (Decision Triage Board) ───────────────────────────
DTB_LANES = ["do_now", "schedule", "delegate", "defer", "drop"]
BLOCKED_H = 2          # jam: blocker usia threshold utk top bar
APPROVAL_SLA = 86400  # detik: menunggu approval > 1 hari kerja

# fallback DTB saat task belum di-triage: skor 2.0 -> Delegate
DTB_DEFAULT = {
    "impact": 3, "urgency": 3, "risk": 3, "effort": 3,
    "next_action": None, "decision_lane": None, "override_reason": None,
}


def _hitung_priority(impact, urgency, risk, effort):
    """priority_score = 0.35*dampak + 0.30*urgensi + 0.20*risiko + 0.15*(6-effort).
    Field yang belum di-input pakai nilai default 3 (netral). Hasil 0.0-5.0, P1-P4."""
    i = _clamp15(impact, 3); u = _clamp15(urgency, 3)
    r = _clamp15(risk, 3); e = _clamp15(effort, 3)
    score = round(0.35 * i + 0.30 * u + 0.20 * r + 0.15 * (6 - e), 2)
    tier = 1 if score >= 4 else 2 if score >= 3 else 3 if score >= 2 else 4
    return score, tier


def _clamp15(v, default=3):
    try:
        v = int(v)
    except (TypeError, ValueError):
        return default
    return max(1, min(5, v))


def _hitung_dtb(con, now):
    """Susun data DTB live dari kanban.db. Guardrail otomatis (server-side):
       score>=4 ATAU (impact>=4 & urgency>=4)      -> Do Now (+notify owner & escalation)
       blocker_age>2h DAN tier P1                  -> action=Escalate (badge)
       score>=3                                    -> Schedule
       score>=2                                    -> Delegate
       selain itu                                  -> Drop/Review
       Guardrail NO-ACTION: tanpa next_action TIDAK BOLEH masuk Do Now (turun ke Delegate).
       decision_lane manual override (isi alasan) menang atas guardrail, kecuali
       Do Now yang masih terblokir guardrail NO-ACTION.
    """
    tri = {}
    for r in con.execute("SELECT task_id, impact, urgency, risk, effort, next_action, "
                        "decision_lane, override_reason FROM dtriage"):
        tri[r["task_id"]] = dict(r)
    meta = {m["task_id"]: dict(m) for m in con.execute(
        "SELECT task_id, due_at, stage, project FROM task_meta")}
    # usia blocker: event status dengan payload berisi "blocked"
    blk = {}
    for r in con.execute("SELECT task_id, MAX(created_at) bts FROM task_events "
                        "WHERE kind='status' AND payload LIKE '%blocked%' GROUP BY task_id"):
        blk[r["task_id"]] = r["bts"]
    # dependency: task yang menunggu task lain (child)
    deps = {}
    for r in con.execute("SELECT child_id, COUNT(*) n FROM task_links GROUP BY child_id"):
        deps[r["child_id"]] = r["n"]

    cards = []
    for r in con.execute(
        "SELECT id, title, assignee, status, created_at, last_heartbeat_at "
        "FROM tasks WHERE status NOT IN ('done','cancelled') "
        "ORDER BY priority DESC, created_at DESC"):
        tid = r["id"]
        t = tri.get(tid, {})
        m = meta.get(tid, {})
        impact = _clamp15(t.get("impact"), DTB_DEFAULT["impact"])
        urgency = _clamp15(t.get("urgency"), DTB_DEFAULT["urgency"])
        risk = _clamp15(t.get("risk"), DTB_DEFAULT["risk"])
        effort = _clamp15(t.get("effort"), DTB_DEFAULT["effort"])
        score, tier = _hitung_priority(impact, urgency, risk, effort)
        due = m.get("due_at")
        last_hb = r["last_heartbeat_at"]
        blocker_ts = blk.get(tid)
        blocker_age = (now - blocker_ts) if (blocker_ts and r["status"] == "blocked") else 0
        no_action = not (t.get("next_action") or "").strip()
        # guardrail otomatis
        lane = None
        if score >= 4 or (impact >= 4 and urgency >= 4):
            lane = "do_now"
        elif blocker_age > BLOCKED_H * 3600 and tier == 1:
            lane = "do_now"
        elif score >= 3:
            lane = "schedule"
        elif score >= 2:
            lane = "delegate"
        else:
            lane = "drop"
        auto = True
        override = (t.get("decision_lane") or "").strip()
        reason = (t.get("override_reason") or "").strip()
        if override in DTB_LANES and reason:
            lane, auto = override, False  # manual override menang
        escalate = bool(tier == 1 and blocker_age > BLOCKED_H * 3600)
        # guardrail keras: NO-ACTION tidak boleh Do Now
        notify = False
        if lane == "do_now" and no_action:
            lane = "delegate"
        if lane == "do_now" and (score >= 4 or (impact >= 4 and urgency >= 4)):
            notify = True  # notifikasi owner + escalation channel
        cards.append({
            "id": tid, "title": r["title"], "owner": r["assignee"] or None,
            "status": r["status"], "impact": impact, "urgency": urgency,
            "risk": risk, "effort": effort, "priority_score": score,
            "tier": tier, "sla_due": due,
            "due_delta_s": (due - now) if due else None,
            "overdue": bool(due and due < now),
            "blocker_age_s": blocker_age, "blocked": bool(blocker_age > 0),
            "dependency_n": deps.get(tid, 0),
            "next_action": (t.get("next_action") or "").strip() or None,
            "decision_lane": lane, "auto": auto,
            "escalate": escalate, "notify": notify,
            "override_reason": reason,
            "stage": m.get("stage"), "project": m.get("project"),
            "last_hb": last_hb,
            "last_heartbeat_at": r["last_heartbeat_at"],
            "created_at": r["created_at"],
        })

    lanes = {l: [c for c in cards if c["decision_lane"] == l] for l in DTB_LANES}
    for l in DTB_LANES:
        lanes[l].sort(key=lambda c: (-c["priority_score"], c.get("sla_due") or 9e15))

    # ── Top Bar: hanya angka yang memicu aksi ──
    p1 = [c for c in cards if c["tier"] == 1]
    p1_overdue = [c for c in p1 if c["overdue"]]
    due24 = [c for c in cards
             if (c["due_delta_s"] is not None and 0 <= c["due_delta_s"] <= 86400)
             or (c["overdue"] and c["due_delta_s"] < 0)]
    blocked_long = [c for c in cards if c["blocker_age_s"] > BLOCKED_H * 3600]
    # menunggu approval > SLA: task running/scheduled/review/blocked yang belum
    # heartbeat (last_heartbeat_at / created_at) melebihi 1 hari kerja
    waiting = [c for c in cards
               if c["status"] in ("running", "scheduled", "review", "blocked")
               and (now - (c.get("last_heartbeat_at") or c["created_at"] or 0)) > APPROVAL_SLA]
    no_owner = [c for c in cards if not c["owner"]]
    no_action = [c for c in cards if not c["next_action"]]

    def _ids(cs):
        return [c["id"] for c in cs]

    topbar = {
        "p1_overdue": len(p1_overdue), "p1_overdue_ids": _ids(p1_overdue),
        "due_24h": len(due24), "due_24h_ids": _ids(due24),
        "blocked_gt2h": len(blocked_long), "blocked_gt2h_ids": _ids(blocked_long),
        "wait_approval": len(waiting), "wait_approval_ids": _ids(waiting),
        "no_owner": len(no_owner), "no_owner_ids": _ids(no_owner),
        "no_action": len(no_action), "no_action_ids": _ids(no_action),
    }
    return {"lanes": lanes, "cards": cards, "topbar": topbar, "now": now}


def set_provider_key(provider, key):
    """Set API key untuk provider tertentu via nirouter."""
    import urllib.request, json as _json
    NIRROUTER = "http://localhost:20130"
    data = _json.dumps({"provider": provider, "key": key}).encode()
    req = urllib.request.Request(
        NIRROUTER + "/providers/keys/set",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return _json.loads(r.read().decode())
    except Exception as e:
        return {"error": str(e)}


def add_provider_account(provider, name, key):
    """Tambah akun baru (multi-akun) untuk provider via nirouter /providers/add-account."""
    import urllib.request, json as _json
    NIRROUTER = "http://localhost:20130"
    data = _json.dumps({"provider": provider, "name": name, "key": key}).encode()
    req = urllib.request.Request(
        NIRROUTER + "/providers/add-account",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return _json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return _json.loads(e.read().decode())
        except Exception:
            return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}


def _peta_status(hermes_status):
    for s, _, dst in KOLOM:
        if hermes_status in dst:
            return s
    return "ready"


def render(tasks):
    data = json.dumps(tasks, ensure_ascii=False)
    # kolom html + anotasi WIP
    kolom_html = ""
    for s, label, _dst in KOLOM:
        wip = ' <span class="wip">WIP ' + str(WIP_LIMIT) + '</span>' if s == "in_progress" else ""
        kolom_html += (
            f'<section class="kolom" data-status="{s}">'
            f'<h2>{label}{wip}<span class="hitung" id="h-{s}">0</span></h2>'
            f'<div class="drop" id="kol-{s}"></div></section>'
        )

    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kanban Dalang — {len(tasks)} kartu</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
* {{ box-sizing:border-box; }}
:root {{
  --bg:#0f0f10; --bg-alt:#151517; --surface:#1c1c1f; --surface-2:#232327;
  --border:#2a2a2e; --border-sub:#333338;
  --text:#f2ede8; --text-muted:#8a8580;
  --brand:#e56a4a; --brand-2:#ee8d6a; --brand-3:#f4b59c;
  --brand-100:#3a241c; --brand-200:#55352a; --accent:#f97815;
  --ok:#3fb950; --warn:#f97815; --err:#f85149; --review:#d29922; --blue:#58a6ff;
  --warm:0 2px 12px -2px #00000066;
}}
body {{ margin:0; color:var(--text); background:linear-gradient(180deg,var(--bg) 0%,var(--bg-alt) 100%);
  font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif; min-height:100vh; }}
header {{ padding:14px 18px; border-bottom:1px solid var(--border);
  display:flex; gap:14px; align-items:center; flex-wrap:wrap; position:sticky; top:0; z-index:9;
  background:color-mix(in oklab,var(--surface) 80%,transparent); backdrop-filter:blur(12px); }}
.logo {{ width:9px; height:9px; border-radius:50%; background:var(--brand);
  box-shadow:0 0 0 4px color-mix(in oklab,var(--brand) 22%,transparent); }}
h1 {{ font-size:15px; margin:0; font-weight:800; letter-spacing:.01em; }}
h1 span {{ color:var(--brand); }}
#status {{ font-size:12px; color:var(--text-muted); font-weight:500; }}
.tabs {{ display:flex; gap:6px; padding:4px 6px; background:var(--surface-2); border-radius:12px; flex-wrap:wrap; }}
.tab {{ border:none; background:transparent; color:var(--text-muted); font-size:11px; font-weight:600;
  padding:5px 10px; border-radius:8px; cursor:pointer; white-space:nowrap; transition:all .15s; }}
.tab:hover {{ color:var(--text); background:color-mix(in oklab,var(--surface) 60%,transparent); }}
.tab.active {{ background:var(--brand); color:#fff; box-shadow:0 1px 4px -1px var(--brand); }}
.tab-group {{ display:flex; gap:3px; align-items:center; padding:0 2px; }}
.tab-group + .tab-group {{ border-left:1px solid var(--border); padding-left:8px; margin-left:2px; }}
.tab-group-label {{ font-size:9px; color:var(--text-muted); text-transform:uppercase; letter-spacing:.06em;
  font-weight:700; padding:0 6px 0 2px; user-select:none; }}
.tag.proj {{ background:color-mix(in oklab,var(--blue) 10%,transparent);
  border-color:color-mix(in oklab,var(--blue) 25%,transparent); color:var(--blue); font-weight:600; }}
.tab.baca-novel {{ color:var(--brand); font-weight:700; }}
.tab.baca-novel.active {{ background:var(--brand); color:#fff; }}
.tab.ide {{ color:#ff9f43; font-weight:700; }}
.tab.ide.active {{ background:#ff9f43; color:#0f0f14; }}
.tab.monitor {{ color:var(--blue); font-weight:700; }}
.tab.monitor.active {{ background:var(--blue); color:#fff; }}
/* === monitoring view === */
#view-monitor {{ padding:14px 18px; }}
.monitor-container {{ max-width:1200px; margin:0 auto; }}
.monitor-container h2 {{ margin:0 0 18px; font-size:18px; color:var(--text); }}
.monitor-section {{ background:var(--surface); border:1px solid var(--border); border-radius:12px;
  padding:14px 18px; margin-bottom:14px; }}
.monitor-section h3 {{ margin:0 0 12px; font-size:14px; color:var(--text-muted); text-transform:uppercase;
  letter-spacing:.05em; font-weight:600; }}
.provider-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }}
.provider-card {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px; padding:12px; }}
.provider-card h4 {{ margin:0 0 6px; font-size:13px; color:var(--text); }}
.provider-card .st {{ font-size:11px; color:var(--text-muted); }}
.provider-card .meta2 {{ margin-top:8px; display:flex; gap:6px; font-size:10px; }}
.model-table {{ width:100%; border-collapse:collapse; }}
.model-table th {{ text-align:left; font-size:11px; color:var(--text-muted); padding:8px; border-bottom:1px solid var(--border); }}
.model-table td {{ padding:8px; font-size:12px; color:var(--text); border-bottom:1px solid var(--border-sub); }}
.stats-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:12px; }}
.stat-card {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px; padding:16px; text-align:center; }}
.stat-num {{ display:block; font-size:28px; font-weight:700; color:var(--brand); }}
.stat-label {{ display:block; font-size:11px; color:var(--text-muted); margin-top:4px; text-transform:uppercase; letter-spacing:.05em; }}
.rec-item {{ padding:10px 14px; margin-bottom:8px; border-radius:8px; font-size:13px; }}
.rec-info {{ background:color-mix(in oklab,var(--blue) 12%,transparent); color:var(--blue); border:1px solid var(--blue); }}
.rec-warn {{ background:color-mix(in oklab,var(--warn) 12%,transparent); color:var(--warn); border:1px solid var(--warn); }}
.monitor-footer {{ margin-top:14px; font-size:11px; color:var(--text-muted); text-align:center; }}
.tab.provmgmt {{ color:#d8ff00; font-weight:700; }}
.tab.provmgmt.active {{ background:#d8ff00; color:#0f0f14; }}

/* === provider management view === */
#view-provmgmt {{ padding:14px 18px; }}
.pm-container {{ max-width:1200px; margin:0 auto; }}
.pm-section {{ background:var(--surface); border:1px solid var(--border); border-radius:12px;
  padding:14px 18px; margin-bottom:14px; }}
.pm-section h3 {{ margin:0 0 12px; font-size:14px; color:var(--text-muted); text-transform:uppercase;
  letter-spacing:.05em; font-weight:600; }}
.pm-summary {{ display:flex; gap:12px; margin-bottom:16px; flex-wrap:wrap; }}
.pm-stat {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px;
  padding:12px 20px; text-align:center; min-width:100px; }}
.pm-stat .num {{ font-size:24px; font-weight:700; color:var(--brand); }}
.pm-stat .lbl {{ font-size:10px; color:var(--text-muted); text-transform:uppercase; margin-top:4px; }}
.pm-prov-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:10px; }}
.pm-prov-card {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px;
  padding:12px; border-left:3px solid #444; }}
.pm-prov-card.st-active {{ border-left-color:var(--ok); }}
.pm-prov-card.st-inactive {{ border-left-color:var(--err); }}
.pm-prov-card.st-banned {{ border-left-color:var(--err); }}
.pm-prov-card.st-rate-limited {{ border-left-color:var(--warn); }}
.pm-prov-card.st-backoff {{ border-left-color:var(--warn); }}
.pm-prov-name {{ font-weight:700; font-size:14px; margin-bottom:4px; }}
.pm-prov-meta {{ display:flex; gap:6px; flex-wrap:wrap; font-size:10.5px; color:var(--text-muted); }}
.pm-prov-meta .pm-badge {{ padding:2px 6px; border-radius:4px; font-weight:600; }}
.pm-prov-meta .pm-badge.free {{ background:color-mix(in oklab,#d8ff00 14%,transparent);
  color:#d8ff00; border:1px solid color-mix(in oklab,#d8ff00 35%,transparent); }}
.pm-prov-meta .pm-badge.need-key {{ background:color-mix(in oklab,var(--err) 14%,transparent);
  color:var(--err); border:1px solid color-mix(in oklab,var(--err) 35%,transparent); }}
.pm-prov-meta .pm-badge.ok-key {{ background:color-mix(in oklab,var(--ok) 14%,transparent);
  color:var(--ok); border:1px solid color-mix(in oklab,var(--ok) 35%,transparent); }}
.pm-prov-meta .pm-badge.no-key {{ background:color-mix(in oklab,var(--warn) 14%,transparent);
  color:var(--warn); border:1px solid color-mix(in oklab,var(--warn) 35%,transparent); }}
.pm-key-box {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px;
  padding:12px; margin-bottom:10px; }}
.pm-key-box .pm-key-label {{ display:flex; gap:8px; align-items:center; font-weight:700; margin-bottom:8px; }}
.pm-key-box form {{ display:flex; gap:8px; }}
.pm-key-box input[type=password] {{ flex:1; background:var(--bg); border:1px solid var(--border);
  border-radius:8px; padding:8px 12px; color:var(--text); font-size:12px; font-family:inherit; }}
.pm-key-box input[type=password]:focus {{ outline:none; border-color:var(--brand); }}
.pm-key-box button {{ background:var(--brand); color:#fff; border:none; border-radius:8px;
  padding:8px 16px; font-weight:700; cursor:pointer; font-size:12px; font-family:inherit; }}
.pm-key-box button:hover {{ background:var(--brand-2); }}
.pm-key-fb {{ font-size:11px; margin-top:6px; min-height:16px; }}
.pm-key-fb.ok {{ color:var(--ok); }}
.pm-key-fb.err {{ color:var(--err); }}
.pm-model-table {{ width:100%; border-collapse:collapse; }}
.pm-model-table th {{ text-align:left; font-size:11px; color:var(--text-muted);
  padding:8px; border-bottom:1px solid var(--border); }}
.pm-model-table td {{ padding:8px; font-size:12px; color:var(--text); border-bottom:1px solid var(--border-sub); }}
.pm-model-table .num {{ text-align:right; color:var(--text-muted); }}
.pm-model-table .ctr {{ text-align:center; }}
.pm-footer {{ margin-top:14px; font-size:11px; color:var(--text-muted); text-align:center; }}
/* === view novel (baca per part + komentar) === */
#view-novel {{ padding:14px 18px; }}
#view-draft {{ padding:14px 18px; }}
#view-draft .draft-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px 16px; margin-bottom:14px; }}
#view-draft .draft-card h3 {{ font-size:13px; color:var(--brand); margin:0 0 10px; }}
#view-draft .draft-pick {{ display:flex; gap:8px; align-items:center; margin-bottom:12px; flex-wrap:wrap; }}
#view-draft .draft-pick select {{ flex:1; min-width:220px; background:var(--surface-2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 9px; font-size:12px; }}
#view-draft .draft-reader {{ max-height:65vh; overflow:auto; }}
#view-draft .draft-reader h2 {{ font-size:15px; margin:0 0 10px; color:var(--text); }}
#view-draft .draft-reader pre {{ white-space:pre-wrap; word-wrap:break-word; font-family:inherit; font-size:13px; line-height:1.8; color:var(--text); margin:0; }}
@media (max-width:640px) {{
  #view-draft {{ padding:10px 12px; }}
  #view-draft .draft-pick select {{ min-width:100%; }}
  #view-draft .draft-reader {{ max-height:55vh; font-size:12px; }}
}}
/* === view review (analisis naskah: 3 pilar + 3 saran) === */
#view-review {{ padding:14px 18px; }}
#view-review .rev-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px 16px; margin-bottom:14px; }}
#view-review .rev-card h3 {{ font-size:13px; color:var(--brand); margin:0 0 10px; }}
#view-review .rev-pick {{ display:flex; gap:8px; align-items:center; margin-bottom:12px; flex-wrap:wrap; }}
#view-review .rev-pick select {{ flex:1; min-width:220px; background:var(--surface-2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 9px; font-size:12px; }}
#view-review .rev-body {{ max-height:70vh; overflow:auto; }}
#view-review .rev-score {{ font-size:12px; color:var(--text-muted); margin-bottom:8px; }}
#view-review .rev-score b {{ color:var(--brand); font-size:14px; }}
#view-review .rev-sum {{ font-size:12.5px; line-height:1.7; color:var(--text); background:var(--surface-2); border-left:2px solid var(--brand); border-radius:0 8px 8px 0; padding:10px 12px; margin-bottom:12px; }}
#view-review .rev-pillar {{ margin-bottom:12px; }}
#view-review .rev-pillar h4 {{ font-size:12px; color:var(--text); margin:0 0 6px; font-weight:700; }}
#view-review .rev-li {{ font-size:12px; line-height:1.6; color:var(--text); padding:5px 8px; margin-bottom:5px; background:var(--surface-2); border-radius:0 6px 6px 0; }}
#view-review .rev-li.ok {{ border-left:2px solid var(--ok, #3a8); }}
#view-review .rev-li.bad {{ border-left:2px solid var(--warn, #d80); }}
#view-review .rev-li em {{ color:var(--text-muted); }}
#view-review .rev-saran {{ margin-top:14px; padding-top:12px; border-top:1px dashed var(--border); }}
#view-review .rev-saran h4 {{ font-size:12.5px; color:var(--brand); margin:0 0 10px; }}
#view-review .saran-item {{ font-size:12px; line-height:1.65; background:var(--surface-2); border:1px solid var(--border); border-radius:8px; padding:10px 12px; margin-bottom:9px; }}
#view-review .saran-item .s-no {{ color:var(--brand); font-weight:700; margin-right:6px; }}
#view-review .saran-item .s-issue {{ font-weight:600; }}
#view-review .saran-item .s-eks {{ display:block; margin-top:6px; font-size:11.5px; color:var(--text-muted); font-style:italic; border-left:2px solid var(--brand); padding-left:8px; }}
#view-review .saran-item .s-dampak {{ display:inline-block; margin-top:6px; font-size:10.5px; color:var(--ok, #3a8); }}
@media (max-width:640px) {{
  #view-review {{ padding:10px 12px; }}
  #view-review .rev-pick select {{ min-width:100%; }}
  #view-review .rev-body {{ max-height:60vh; font-size:12px; }}
}}
/* === view ide (hasil mentah + komentar + lanjutkan) === */
#view-ide {{ padding:14px 18px; }}
#view-ide .ide-grid {{ display:grid; grid-template-columns: 1fr; gap:14px; }}
#view-ide .ide-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px; max-height:80vh; overflow:auto; }}
#view-ide .ide-card h3 {{ font-size:14px; color:var(--brand); margin:0 0 8px; }}
#view-ide .ide-card .md {{ font-size:13px; line-height:1.75; white-space:pre-wrap; color:var(--text); }}
#view-ide .ide-side {{ display:flex; flex-direction:column; gap:12px; }}
#view-ide .ide-komentar {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:12px; }}
#view-ide .ide-komentar h4 {{ font-size:12px; color:var(--text-muted); margin:0 0 8px; }}
#view-ide .ide-komentar .clist {{ max-height:200px; overflow:auto; margin-bottom:8px; }}
#view-ide .ide-komentar .citem {{ font-size:11.5px; border-left:2px solid var(--brand); padding:6px 8px; margin-bottom:6px; background:var(--surface-2); border-radius:0 6px 6px 0; }}
#view-ide .ide-komentar textarea {{ width:100%; min-height:50px; font-size:12px; background:var(--surface-2); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:6px; box-sizing:border-box; }}
#view-ide .ide-lanjut {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:12px; }}
#view-ide .ide-lanjut .btn-lanjut {{ width:100%; background:var(--brand); color:#fff; border:none; border-radius:8px; padding:9px; font-size:12.5px; font-weight:700; cursor:pointer; }}
#view-ide .ide-lanjut .btn-lanjut:disabled {{ background:var(--surface-2); color:var(--text-muted); cursor:not-allowed; }}
#view-ide .ide-lanjut .senti {{ font-size:11px; color:var(--ok, #3a8); margin-top:6px; }}
#view-ide .ide-refs {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:12px; }}
#view-ide .ide-refs h4 {{ font-size:12px; color:var(--text-muted); margin:0 0 8px; }}
#view-ide .ide-refs .ref-item {{ font-size:11.5px; border-left:2px solid var(--blue, #58a6ff); padding:6px 8px; margin-bottom:6px; background:var(--surface-2); border-radius:0 6px 6px 0; word-break:break-all; }}
#view-ide .ide-refs .ref-item a {{ color:var(--blue, #58a6ff); text-decoration:none; }}
#view-ide .ide-refs .ref-item a:hover {{ text-decoration:underline; }}
#view-ide .badge-ok {{ background:rgba(58,136,136,.2); color:#3a8; padding:2px 8px; border-radius:10px; font-size:10.5px; font-weight:700; }}
/* === view video: jadwal video harian + riwayat + status render === */
#view-video {{ padding:14px 18px; }}
#view-video .vid-wrap {{ max-width:1100px; margin:0 auto; display:flex; flex-direction:column; gap:14px; }}
#view-video .vid-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; }}
#view-video .vid-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px; }}
#view-video .vid-card h3 {{ font-size:12px; color:var(--brand); margin:0 0 10px; text-transform:uppercase; letter-spacing:.05em; }}
#view-video .vid-kv {{ display:flex; justify-content:space-between; font-size:12.5px; padding:5px 0; border-bottom:1px dashed var(--border); }}
#view-video .vid-kv:last-child {{ border-bottom:none; }}
#view-video .vid-kv .k {{ color:var(--text-muted); }}
#view-video .vid-kv .v {{ font-weight:600; color:var(--text); }}
#view-video .vid-badge {{ display:inline-block; font-size:10.5px; padding:2px 8px; border-radius:10px; font-weight:700; }}
#view-video .vid-badge.run {{ background:rgba(255,180,0,.2); color:#fb0; }}
#view-video .vid-badge.idle {{ background:rgba(100,100,100,.2); color:var(--text-muted); }}
#view-video .vid-riwayat {{ display:flex; flex-direction:column; gap:8px; max-height:55vh; overflow:auto; }}
#view-video .vid-row {{ background:var(--surface-2); border:1px solid var(--border); border-radius:10px; padding:10px 12px; }}
#view-video .vid-row .d {{ font-size:12.5px; font-weight:700; color:var(--brand); }}
#view-video .vid-row .p {{ display:flex; gap:6px; flex-wrap:wrap; margin-top:6px; font-size:11px; }}
#view-video .vid-row .p span {{ background:var(--surface); border:1px solid var(--border); border-radius:6px; padding:2px 7px; color:var(--text-muted); }}
#view-video .vid-row .meta {{ font-size:10.5px; color:var(--text-muted); margin-top:6px; }}
#view-video .vid-cta {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:12px; display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
#view-video .vid-cta button {{ background:var(--brand); color:#fff; border:none; border-radius:8px; padding:8px 14px; font-size:12px; font-weight:700; cursor:pointer; }}
#view-video .vid-cta .hint {{ font-size:11px; color:var(--text-muted); }}
#view-video .vid-path {{ font-size:11px; color:var(--text-muted); word-break:break-all; margin-top:6px; font-family:monospace; }}
#view-video .hint {{ font-size:11px; color:var(--text-muted); }}
@media (max-width:700px) {{ #view-video .vid-grid {{ grid-template-columns:1fr; }} }}
/* === view swarm: mission control (KPI + agent map + live metrics + stream + active tasks) === */
#view-swarm {{ padding:14px 18px; }}
#view-swarm .swm-wrap {{ max-width:1200px; margin:0 auto; display:flex; flex-direction:column; gap:14px; }}
#view-swarm .swm-kpi {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }}
#view-swarm .swm-kpi .stat-card {{ text-align:left; }}
#view-swarm .swm-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:12px; }}
#view-swarm .swm-panel {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px; }}
#view-swarm .swm-panel h3 {{ font-size:12px; color:var(--brand); margin:0 0 10px; text-transform:uppercase; letter-spacing:.05em; }}
#view-swarm .swm-map {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:8px; max-height:320px; overflow:auto; }}
#view-swarm .swm-node {{ background:var(--surface-2); border:1px solid var(--border); border-left:3px solid var(--text-muted); border-radius:8px; padding:8px 10px; font-size:11.5px; }}
#view-swarm .swm-node.gateway {{ border-left-color:var(--brand); }}
#view-swarm .swm-node.worker {{ border-left-color:var(--ok); }}
#view-swarm .swm-node.agent {{ border-left-color:var(--blue); }}
#view-swarm .swm-node.router {{ border-left-color:var(--warn); }}
#view-swarm .swm-node .n {{ font-weight:700; color:var(--text); display:block; }}
#view-swarm .swm-node .s {{ font-size:10px; color:var(--text-muted); display:flex; gap:6px; margin-top:3px; align-items:center; }}
#view-swarm .swm-node .st-ok {{ color:var(--ok); font-weight:700; }}
#view-swarm .swm-node .st-bad {{ color:var(--err); font-weight:700; }}
#view-swarm .swm-node .st-mid {{ color:var(--warn); font-weight:700; }}
#view-swarm .swm-metrics {{ display:flex; flex-direction:column; gap:9px; max-height:320px; overflow:auto; }}
#view-swarm .swm-prov {{ background:var(--surface-2); border-radius:8px; padding:9px 10px; }}
#view-swarm .swm-prov .h {{ display:flex; justify-content:space-between; font-size:12px; margin-bottom:5px; }}
#view-swarm .swm-prov .h b {{ color:var(--text); }}
#view-swarm .swm-bar {{ height:8px; background:var(--surface); border:1px solid var(--border); border-radius:4px; overflow:hidden; }}
#view-swarm .swm-bar i {{ display:block; height:100%; background:var(--ok); }}
#view-swarm .swm-bar i.amber {{ background:var(--warn); }}
#view-swarm .swm-bar i.red {{ background:var(--err); }}
#view-swarm .swm-prov .m {{ font-size:10.5px; color:var(--text-muted); margin-top:5px; }}
#view-swarm .swm-stream {{ max-height:260px; overflow:auto; font-family:monospace; font-size:11px; display:flex; flex-direction:column; gap:4px; }}
#view-swarm .swm-stream .row {{ background:var(--surface-2); border-radius:6px; padding:5px 8px; line-height:1.5; }}
#view-swarm .swm-stream .row .t {{ color:var(--brand); font-weight:700; }}
#view-swarm .swm-stream .row .src {{ color:var(--text-muted); }}
#view-swarm .swm-table {{ width:100%; border-collapse:collapse; font-size:12px; }}
#view-swarm .swm-table td {{ padding:6px 8px; border-bottom:1px solid var(--border); vertical-align:top; }}
#view-swarm .swm-table td.t {{ font-weight:600; color:var(--text); }}
#view-swarm .swm-table td.a {{ color:var(--text-muted); font-size:11px; }}
#view-swarm .swm-badge {{ display:inline-block; font-size:10px; font-weight:700; padding:2px 8px; border-radius:10px; }}
#view-swarm .swm-badge.running {{ background:rgba(58,136,136,.18); color:var(--ok); }}
#view-swarm .swm-badge.review {{ background:rgba(88,166,255,.18); color:var(--blue); }}
#view-swarm .swm-badge.blocked {{ background:rgba(216,128,0,.18); color:var(--warn); }}
#view-swarm .swm-badge.scheduled {{ background:rgba(100,100,100,.18); color:var(--text-muted); }}
#view-swarm .swm-hint {{ font-size:11px; color:var(--text-muted); margin-top:8px; }}
#view-swarm .swm-warn {{ font-size:11px; color:var(--warn); margin-top:8px; }}
@media (max-width:700px) {{ #view-swarm .swm-kpi {{ grid-template-columns:repeat(2,1fr); }} }}

.novel-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(230px,1fr)); gap:12px; margin-bottom:14px; }}
.novel-card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:12px;
  cursor:pointer; transition:border-color .12s,transform .12s; }}
.novel-card:hover {{ border-color:var(--brand-200); transform:translateY(-1px); }}
.novel-card.aktif {{ border-color:var(--brand); box-shadow:0 0 0 3px color-mix(in oklab,var(--brand) 22%,transparent); }}
.novel-card h3 {{ margin:0 0 4px; font-size:14px; color:var(--text); }}
.novel-card .st {{ font-size:10.5px; color:var(--text-muted); }}
.novel-card .meta2 {{ margin-top:8px; display:flex; gap:6px; flex-wrap:wrap; font-size:10px; color:var(--text-muted); }}
.novel-card .tag2 {{ background:var(--surface-2); border:1px solid var(--border-sub); padding:2px 6px; border-radius:5px; }}
.badge-ok {{ color:var(--ok); }} .badge-warn {{ color:var(--warn); }} .badge-info {{ color:var(--blue); }} .badge-err {{ color:var(--err); }}
.novel-detail {{ display:grid; grid-template-columns:220px 1fr; gap:14px; }}
@media (max-width:700px) {{ .novel-detail {{ grid-template-columns:1fr; }} }}
.part-picker {{ display:flex; align-items:center; gap:10px; margin-bottom:12px;
  background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:10px 14px; }}
.part-picker label {{ font-size:11px; color:var(--text-muted); text-transform:uppercase;
  letter-spacing:.04em; white-space:nowrap; font-weight:600; }}
.part-picker select {{ flex:1; background:var(--surface-2); color:var(--text);
  border:1px solid var(--border); border-radius:8px; padding:8px 10px; font-size:13px; font-family:inherit; }}
.novel-detail2 {{ display:flex; flex-direction:column; gap:0; }}
.part-list {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:10px; max-height:60vh; overflow:auto; }}
.part-list h4 {{ margin:0 0 8px; font-size:12px; color:var(--text-muted); text-transform:uppercase; letter-spacing:.05em; }}
.part-item {{ padding:7px 9px; border-radius:8px; cursor:pointer; font-size:12.5px; color:var(--text); }}
.part-item:hover {{ background:var(--surface-2); }}
.part-item.aktif {{ background:color-mix(in oklab,var(--brand) 16%,transparent); color:var(--brand-3); font-weight:600; }}
.part-item .kw {{ float:right; font-size:10px; color:var(--text-muted); }}
.part-reader {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:18px 22px;
  max-height:60vh; overflow:auto; line-height:1.7; font-size:14px; color:var(--text); }}
.part-reader h2 {{ font-size:16px; color:var(--brand-3); margin-top:0; }}
.part-reader pre {{ white-space:pre-wrap; word-wrap:break-word; font-family:inherit; }}
.comment-box {{ margin-top:14px; background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px; }}
.comment-box h4 {{ margin:0 0 10px; font-size:12px; color:var(--text-muted); text-transform:uppercase; }}
.comment-form {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px; }}
.comment-form select, .comment-form textarea, .comment-form input {{ background:var(--surface-2); color:var(--text);
  border:1px solid var(--border); border-radius:8px; padding:7px 9px; font-size:12.5px; font-family:inherit; }}
.comment-form textarea {{ flex:1 1 200px; min-height:44px; resize:vertical; }}
.comment-form button {{ background:var(--brand); color:#fff; border:none; border-radius:8px; padding:7px 16px;
  font-size:12.5px; font-weight:600; cursor:pointer; }}
.comment-item {{ padding:9px 0; border-top:1px solid var(--border); font-size:13px; }}
.comment-item .cat {{ display:inline-block; font-size:10px; padding:2px 6px; border-radius:5px; margin-right:6px;
  background:color-mix(in oklab,var(--blue) 14%,transparent); color:var(--blue); }}
.comment-item .cat.plot {{ background:color-mix(in oklab,var(--warn) 14%,transparent); color:var(--warn); }}
.comment-item .cat.karakter {{ background:color-mix(in oklab,var(--ok) 14%,transparent); color:var(--ok); }}
.comment-item .meta3 {{ margin-top:4px; font-size:10.5px; color:var(--text-muted); }}
.legend {{ font-size:11px; color:var(--text-muted); display:flex; gap:10px; flex-wrap:wrap; margin-left:auto; }}
.legend b {{ color:var(--text); font-weight:600; }}
button {{ background:var(--surface); color:var(--text); border:1px solid var(--border);
  padding:7px 13px; border-radius:9px; font-size:12.5px; cursor:pointer; font-family:inherit; font-weight:600; }}
button:hover {{ background:var(--brand-100); border-color:var(--brand-200); color:var(--brand); }}
#papan {{ display:flex; gap:14px; padding:18px; overflow-x:auto; align-items:flex-start; min-height:calc(100vh - 64px); }}
.kolom {{ flex:0 0 292px; background:color-mix(in oklab,var(--surface) 60%,transparent);
  border:1px solid var(--border); border-radius:14px; padding:12px; box-shadow:var(--warm); }}
.kolom h2 {{ font-size:11px; margin:0 0 11px; letter-spacing:.08em; text-transform:uppercase;
  color:var(--text-muted); font-weight:700; display:flex; align-items:center; gap:8px; }}
.kolom h2::before {{ content:''; width:8px; height:8px; border-radius:2px; background:var(--brand); }}
.kolom[data-status="done"] h2::before {{ background:var(--ok); }}
.kolom[data-status="blocked"] h2::before {{ background:var(--err); }}
.kolom[data-status="review"] h2::before {{ background:var(--review); }}
.kolom[data-status="ready"] h2::before {{ background:var(--blue); }}
.hitung {{ margin-left:auto; background:var(--brand-100); color:var(--brand);
  padding:1.5px 8px; border-radius:20px; font-size:10.5px; font-weight:700; }}
.wip {{ font-size:9.5px; color:var(--warn); border:1px solid var(--warn); border-radius:5px; padding:1px 5px; font-weight:700; }}
.drop {{ min-height:48px; display:flex; flex-direction:column; gap:9px; }}
.drop.lewat {{ outline:2px dashed var(--brand-3); outline-offset:4px; border-radius:10px;
  background:color-mix(in oklab,var(--brand) 7%,transparent); }}
.kartu {{ background:var(--surface); border:1px solid var(--border); border-radius:11px;
  padding:12px; cursor:grab; font-size:13px; line-height:1.45; transition:transform .12s,box-shadow .12s,border-color .12s; }}
.kartu:hover {{ border-color:var(--brand-200); transform:translateY(-1px); box-shadow:var(--warm); }}
.kartu:active {{ cursor:grabbing; transform:scale(.98); }}
.kartu.nyeret {{ opacity:.3; }}
.kartu.terblokir {{ border-left:3px solid var(--err); }}
.kartu.terklaim {{ border-left:3px solid var(--accent); }}
.judul {{ font-weight:600; color:var(--text); padding-right:14px; }}
.meta {{ margin-top:8px; display:flex; gap:5px; flex-wrap:wrap; font-size:10.5px; color:var(--text-muted); }}
.tag {{ background:var(--surface-2); border:1px solid var(--border-sub); padding:2px 6px;
  border-radius:6px; font-weight:500; }}
.tag.aktif {{ background:color-mix(in oklab,var(--ok) 14%,transparent);
  border-color:color-mix(in oklab,var(--ok) 40%,transparent); color:var(--ok); font-weight:700; }}
.tag.warn {{ background:color-mix(in oklab,var(--warn) 14%,transparent);
  border-color:color-mix(in oklab,var(--warn) 40%,transparent); color:var(--warn); font-weight:700; }}
.tag.blue {{ background:color-mix(in oklab,var(--blue) 14%,transparent);
  border-color:color-mix(in oklab,var(--blue) 40%,transparent); color:var(--blue); font-weight:700; }}
.tag.prio {{ background:color-mix(in oklab,var(--accent) 14%,transparent);
  border-color:color-mix(in oklab,var(--accent) 40%,transparent); color:var(--accent); font-weight:700; }}
.tag.tf {{ background:color-mix(in oklab,var(--ok) 12%,transparent);
  border-color:color-mix(in oklab,var(--ok) 30%,transparent); color:var(--ok); font-weight:700; }}
.tag.st {{ background:color-mix(in oklab,var(--brand) 14%,transparent);
  border-color:color-mix(in oklab,var(--brand) 35%,transparent); color:var(--brand); font-weight:600; }}
.prog {{ display:flex; align-items:center; gap:6px; margin-top:8px; }}
.prog .bar {{ flex:1; height:6px; background:var(--surface-2); border-radius:4px; overflow:hidden; }}
.prog .fill {{ height:100%; background:var(--ok); transition:width .3s; }}
.prog .pct {{ font-size:10px; color:var(--text-muted); font-weight:700; min-width:28px; text-align:right; }}
.langkah {{ list-style:none; margin:6px 0 0; padding:0; font-size:10.5px; color:var(--text-muted);
  display:none; }}
.kartu.open .langkah {{ display:block; }}
.langkah li {{ margin:1px 0; line-height:1.4; }}
.langkah li.slesai {{ color:var(--ok); }}
.anatomi {{ margin-top:7px; font-size:11px; color:var(--text-muted); display:none; }}
.anatomi li {{ margin:2px 0 2px 14px; }}
.kartu.open .anatomi {{ display:block; }}
.kartu.open {{ cursor:pointer; }}
.hapus {{ float:right; background:none; border:none; color:var(--text-muted); font-size:15px;
  line-height:1; padding:0 2px; cursor:pointer; opacity:0; transition:opacity .12s; }}
.kartu:hover .hapus {{ opacity:.7; }} .hapus:hover {{ color:var(--err); opacity:1; }}
.kosong {{ font-size:11.5px; color:var(--text-muted); padding:10px 4px; font-style:italic; opacity:.5; }}
.tambah {{ width:100%; margin-top:9px; text-align:left; padding:8px 11px; font-size:12.5px;
  color:var(--text-muted); background:transparent; border:1.5px dashed var(--border);
  border-radius:10px; font-weight:500; }}
.tambah:hover {{ color:var(--brand); border-color:var(--brand-3); box-shadow:none; }}
::-webkit-scrollbar {{ width:7px; height:7px; }}
::-webkit-scrollbar-thumb {{ background:color-mix(in oklab,var(--brand) 35%,transparent); border-radius:4px; }}
/* === mobile / HP: header & tabel & kartu menyesuaikan layar === */
@media (max-width:640px) {{
  header {{ padding:10px 12px; gap:8px; }}
  h1 {{ font-size:13px; }}
  #status {{ font-size:11px; }}
  .tabs {{ width:100%; overflow-x:auto; flex-wrap:nowrap; -webkit-overflow-scrolling:touch; }}
  .tab {{ font-size:11px; padding:5px 9px; flex:0 0 auto; }}
  .monitor-container, #view-monitor, #view-ide, #view-novel {{ padding:10px 12px; }}
  .provider-grid {{ grid-template-columns:1fr; }}
  .novel-grid {{ grid-template-columns:1fr; }}
  #papan {{ padding:10px; gap:10px; }}
  .kolom {{ min-width:78vw; }}
  table {{ font-size:11px; }}
  .pm-model-table td, .pm-model-table th {{ padding:5px 6px; }}
}}
</style>
<link rel="stylesheet" href="/mods/provmgmt.css">
<link rel="stylesheet" href="/mods/ptb.css">
<link rel="stylesheet" href="/mods/control.css">
<link rel="stylesheet" href="/mods/schedule.css">
</head>
<body>
<header>
  <div class="logo"></div>
  <h1>Kanban <span>Dalang</span></h1>
  <span id="status"></span>
  <div class="tabs" id="tabs">
    <div class="tab-group">
      <span class="tab-group-label">Papan</span>
      <button class="tab active" data-proj="all">Semua</button>
      <button class="tab" data-proj="novel">Novel</button>
      <button class="tab" data-proj="imagina">Imagina</button>
      <button class="tab" data-proj="umum">Proses</button>
    </div>
    <div class="tab-group">
      <span class="tab-group-label">Novel</span>
      <button class="tab baca-novel" data-proj="baca">📖 Baca</button>
      <button class="tab ide" data-proj="ide">💡 Ide</button>
      <button class="tab schedule" data-proj="jadwal">📅 Jadwal</button>
    </div>
    <div class="tab-group">
      <span class="tab-group-label">Sistem</span>
      <button class="tab monitor" data-proj="monitor">📊 Monitor</button>
      <button class="tab provmgmt" data-proj="provmgmt">⚙️ Providers</button>
      <button class="tab ptb" data-proj="ptb">🚦 PTB</button>
      <button class="tab control" data-proj="control">⚡ Control</button>
      <button class="tab video" data-proj="video">🎬 Video</button>
      <button class="tab swarm" data-proj="swarm">🐝 Swarm</button>
    </div>
  </div>
  <div class="legend">
    <span><b>satu kartu, satu pemilik</b></span>
    <span>claim atomik</span>
    <span>WIP limit</span>
    <span>audit task_events</span>
  </div>
  <div id="info-bar" style="flex:1;min-width:220px;display:flex;gap:14px;flex-wrap:wrap;align-items:center;font-size:11.5px;color:var(--text-muted);padding:0 4px">
    <span id="ib-update">update —</span>
    <span id="ib-novel">novel —</span>
    <span id="ib-video">video harian —</span>
    <span id="ib-render">render: idle</span>
    <span style="margin-left:auto;font-size:10.5px;color:var(--brand)">↻ auto 5m</span>
  </div>
  <button onclick="muat()" style="margin-left:auto">Muat ulang</button>
</header>
<div id="papan">{kolom_html}</div>

<div id="view-review" style="display:none"></div>
<div id="view-draft" style="display:none"></div>
<div id="view-novel" style="display:none"></div>
<div id="view-ide" style="display:none"></div>
<div id="view-monitor" style="display:none"></div>
<div id="view-provmgmt" style="display:none"></div>
<div id="view-ptb" style="display:none"></div>
<div id="view-control" style="display:none"></div>
<div id="view-schedule" style="display:none"></div>
<div id="view-video" style="display:none"></div>
<div id="view-swarm" style="display:none"></div>
<script>
// Modul tab opsional: di-load terpisah, update file = reload, tidak ganggu app utama
document.write('<script src="/mods/provmgmt.js">' + '</' + 'script>');
document.write('<script src="/mods/ptb.js">' + '</' + 'script>');
document.write('<script src="/mods/control.js">' + '</' + 'script>');
document.write('<script src="/mods/schedule.js">' + '</' + 'script>');
</script>
<script>
const DATA = {data};
const KOLOM = {json.dumps(VALID)};
const WIP = {WIP_LIMIT};
let nyeret = null;

function esc(s) {{ const d=document.createElement('div'); d.textContent=s==null?'':s; return d.innerHTML; }}
// parse anatomi kartu dari body: cari pola [hasil:] [kriteria:] [batas:]
function ambil(t, key) {{
  const b = t.body || '';
  const idx = b.toLowerCase().indexOf('[' + key + ']');
  if (idx < 0) return '';
  const after = b.slice(idx + key.length + 2);      // lewat dari "[key]"
  const cut = after.indexOf(String.fromCharCode(10));  // char 10 = newline
  const firstLine = cut < 0 ? after : after.slice(0, cut);
  return firstLine.trim();
}}
function anatomi(t) {{
  const h = [];
  let s;
  if (s = ambil(t, 'hasil')) h.push('<b>hasil</b> ' + esc(s));
  if (s = ambil(t, 'kriteria')) h.push('<b>kriteria</b> ' + esc(s));
  if (s = ambil(t, 'batas')) h.push('<b>batas</b> ' + esc(s));
  if (!h.length) {{
    const b = (t.body || '').trim();
    if (b) h.push('<b>deskripsi</b> ' + esc(b.slice(0,120)));
  }}
  return h;
}}

function gambar() {{
  let totalIP = 0;
  const pa = projAktif;  // 'all' | 'novel' | 'imagina' | 'umum'
  KOLOM.forEach(k => {{
    const box = document.getElementById('kol-' + k);
    box.innerHTML = '';
    const isi = DATA.filter(t => ((t.kolom || t.status) === k) && (pa === 'all' || (t.meta || {{}}).project === pa));
    document.getElementById('h-' + k).textContent = isi.length;
    if (k === 'in_progress') totalIP = isi.length;
    if (!isi.length) {{ box.innerHTML = '<div class="kosong">kosong</div>'; return; }}
    isi.forEach(t => {{
      const st = t.kolom || t.status;
      const el = document.createElement('div');
      el.className = 'kartu' + (st==='blocked'?' terblokir':'') + (t.claim_lock?' terklaam':'');
      el.draggable = true;
      el.dataset.id = t.id;
      let h = '<button class="hapus" title="hapus">&times;</button>';
      h += '<div class="judul">' + esc(t.title) + '</div><div class="meta">';
      if (t.assignee) h += '<span class="tag blue">pemilik ' + esc(t.assignee) + '</span>';
      if (t.claim_lock) h += '<span class="tag aktif">terklaim' + (t.claim_expires ? '·'+esc(new Date(t.claim_expires*1000).toLocaleTimeString('id')) : '') + '</span>';
      if (t.priority) h += '<span class="tag prio">P'+t.priority+'</span>';
      // time frame + stage (dari task_meta)
      const m = t.meta || {{}};
      if (m.project) h += '<span class="tag proj" title="project">' + esc(m.project) + '</span>';
      if (m.time_frame) h += '<span class="tag tf">⏱ ' + esc(m.time_frame) + '</span>';
      if (m.stage) h += '<span class="tag st">▸ ' + esc(m.stage) + '</span>';
      h += '<span class="tag">'+esc(t.id)+'</span></div>';
      // progress bar (dari task_progress)
      const steps = t.progress || [];
      if (steps.length) {{
        const done = steps.filter(s=>s.done).length;
        const pct = Math.round(done / steps.length * 100);
        h += '<div class="prog"><div class="bar"><div class="fill" style="width:'+pct+'%"></div></div>'
           + '<span class="pct">'+pct+'%</span></div>';
        h += '<ul class="langkah">'+ steps.map(s=>'<li class="langkah-item '+(s.done?'slesai':'')+'" data-step="'+esc(s.step)+'">'+(s.done?'✓':'○')+' '+esc(s.step)+'</li>').join('') +'</ul>';
      }}
      const an = anatomi(t);
      if (an.length) h += '<ul class="anatomi">' + an.map(x=>'<li>'+x+'</li>').join('') + '</ul>';
      el.innerHTML = h;
      el.querySelector('.hapus').addEventListener('click', e => {{
        e.stopPropagation();
        if (!confirm('Hapus "' + t.title + '"?')) return;
        DATA.splice(DATA.indexOf(t),1); gambar(); kirim('/api/hapus', {{id:t.id}});
      }});
      el.addEventListener('click', () => el.classList.toggle('open'));
      // klik step progress -> toggle done (to-the-end)
      el.addEventListener('click', e => {{
        const li = e.target.closest && e.target.closest('li.langkah-item');
        if (!li) return;
        e.stopPropagation();
        kirim('/api/progress', {{id:t.id, step: li.dataset.step}})
          .then(() => muat());
      }});
      el.addEventListener('dragstart', e => {{ nyeret=t; el.classList.add('nyeret');
        e.dataTransfer.effectAllowed='move'; e.dataTransfer.setData('text/plain',t.id); }});
      el.addEventListener('dragend', () => {{ el.classList.remove('nyeret'); nyeret=null;
        document.querySelectorAll('.lewat').forEach(d=>d.classList.remove('lewat')); }});
      box.appendChild(el);
    }});
  }});
  // pagar WIP: kelipati kolom In Progress kalau lewat
  const wip = document.querySelector('.kolom[data-status="in_progress"]');
  wip.style.boxShadow = totalIP > WIP ? '0 0 0 2px var(--err) inset' : '';
}}

KOLOM.forEach(k => {{
  const box = document.getElementById('kol-' + k);
  box.addEventListener('dragover', e => {{ e.preventDefault(); box.classList.add('lewat'); }});
  box.addEventListener('dragleave', () => box.classList.remove('lewat'));
  box.addEventListener('drop', e => {{
    e.preventDefault(); box.classList.remove('lewat');
    if (!nyeret) return;
    // satu kartu satu pemilik: kalau drop ke In Progress, set pemilik default
    const t = nyeret;
    t.kolom = k;
    // hermes status: back-map untuk API pindah
    const hermes = {{backlog:'todo',ready:'ready',in_progress:'running',
      blocked:'blocked',review:'review',done:'done'}}[k];
    t.status = hermes;
    gambar();
    kirim('/api/pindah', {{id:t.id, status:hermes}});
  }});
  const btn = document.createElement('button');
  btn.className = 'tambah'; btn.textContent = '+ tambah';
  btn.addEventListener('click', () => {{
    const judul = prompt('Judul tugas:', '');
    if (!judul || !judul.trim()) return;
    // anatomi default dari artikel
    const body = prompt('Anatomi kartu (opsional):',
      '\\n[hasil] <artefak: PR/berkas/laporan>\\n[kriteria] <gimana verifikasinya>\\n[batas] <berkas mana yang boleh disentuh>');
    DATA.unshift({{id:'baru', title:judul.trim(), status:{{backlog:'todo',ready:'ready',in_progress:'running',
      blocked:'blocked',review:'review',done:'done'}}[k], kolom:k, assignee:null, priority:0, body:body}});
    gambar();
    kirim('/api/tambah', {{title:judul.trim(), status:{{backlog:'todo',ready:'ready',in_progress:'running',
      blocked:'blocked',review:'review',done:'done'}}[k], body:body || ''}})
      .then(j => {{ if (j && j.ok) muat(); }});
  }});
  box.parentNode.appendChild(btn);
}});

async function kirim(url, payload) {{
  const st = document.getElementById('status');
  try {{
    const r = await fetch(url, {{method:'POST', headers:{{'Content-Type':'application/json'}},
      body: JSON.stringify(payload)}});
    const j = await r.json();
    st.textContent = j.ok ? 'tersimpan' : ('gagal: ' + (j.error||'?'));
    return j;
  }} catch (err) {{ st.textContent = 'mode baca-saja (jalankan --serve untuk simpan)'; return null; }}
}}

async function muat() {{
  try {{
    const r = await fetch('/api/tasks');
    const j = await r.json();
    DATA.length = 0; DATA.push(...j);
    gambar();
    document.getElementById('status').textContent = j.length + ' kartu';
  }} catch (err) {{
    document.getElementById('status').textContent = DATA.length + ' kartu (snapshot statis)';
  }}
}}
// === tab filter project + baca novel ===
let projAktif = 'all';
let novelAktif = null;
let partAktif = null;
let NOV = {{novels: [], comments: {{}}}};

// === persist state ke URL hash (refresh gak reset) ===
// format: #baca/<novel> part=<label>   atau   #proj/<all|novel|imagina|umum|ide|monitor|provmgmt>
function simpanHash() {{
  let h = '';
  if (projAktif === 'baca') {{
    h = '#baca';
    if (novelAktif) h += '/' + encodeURIComponent(novelAktif);
    if (partAktif) h += '?part=' + encodeURIComponent(partAktif);
    if (draftAktif) h += (h.includes('?') ? '&' : '?') + 'draft=' + encodeURIComponent(draftAktif);
    if (reviewAktif) h += (h.includes('?') ? '&' : '?') + 'review=' + encodeURIComponent(reviewAktif);
  }} else {{
    h = '#proj/' + projAktif;
  }}
  history.replaceState(null, '', h);
}}

// restore dari hash
function bacaHash() {{
  const h = location.hash.replace(/^#/, '');
  if (!h) return;
  const [ruta, query] = h.split('?');
  const parts = ruta.split('/');
  if (parts[0] === 'baca') {{
    projAktif = 'baca';
    novelAktif = parts[1] ? decodeURIComponent(parts[1]) : null;
    if (query) {{
      const pm = query.match(/part=([^&]+)/);
      if (pm) partAktif = decodeURIComponent(pm[1]);
      const dm = query.match(/draft=([^&]+)/);
      if (dm) draftAktif = decodeURIComponent(dm[1]);
      const rm = query.match(/review=([^&]+)/);
      if (rm) reviewAktif = decodeURIComponent(rm[1]);
    }}
  }} else if (parts[0] === 'proj') {{
    projAktif = parts[1] || 'all';
    novelAktif = null; partAktif = null;
  }}
  // aktifkan tab yang sesuai di DOM
  document.querySelectorAll('#tabs .tab').forEach(b => {{
    b.classList.toggle('active', b.dataset.proj === projAktif);
  }});
  // pakai logika view-switching yang sama dengan klik tab,
  // supaya monitor/provmgmt juga ter-restore dengan benar
  terapkanView();
}}

// satu pintu buat nge-mount/unmount view sesuai projAktif
// (dipakai klik tab + bacaHash) — biar konsislen, gak ada reset ke kanban
function terapkanView() {{
  const views = {{ 'baca':['novel','draft','review'], 'ide':['ide'], 'monitor':['monitor'],
    'provmgmt':['provmgmt'], 'ptb':['ptb'], 'control':['control'], 'jadwal':['schedule'], 'video':['video'], 'swarm':['swarm'] }};
  const all = ['novel','draft','review','ide','monitor','provmgmt','ptb','control','schedule','video','swarm'];
  const active = views[projAktif] || [];
  const papan = document.getElementById('papan');
  all.forEach(function(n){{ const el=document.getElementById('view-'+n); if(el) el.style.display = active.indexOf(n)>=0 ? '' : 'none'; }});
  papan.style.display = active.length ? 'none' : '';
  stopMonitorRefresh(); stopPMRefresh(); stopControlRefresh(); stopPTBRefresh(); stopScheduleRefresh(); stopVideoRefresh(); stopSwarmRefresh();
  if (projAktif === 'baca') {{ muatNovel(); muatDraft(); muatReview(); }}
  else if (projAktif === 'ide') muatIde();
  else if (projAktif === 'monitor') startMonitorRefresh();
  else if (projAktif === 'provmgmt') startPMRefresh();
  else if (projAktif === 'ptb') startPTBRefresh();
  else if (projAktif === 'control') startControlRefresh();
  else if (projAktif === 'jadwal') startScheduleRefresh();
  else if (projAktif === 'video') startVideoRefresh();
  else if (projAktif === 'swarm') startSwarmRefresh();
  else gambar();
}}document.querySelectorAll('#tabs .tab').forEach(b => {{
  b.addEventListener('click', () => {{
    projAktif = b.dataset.proj;
    document.querySelectorAll('#tabs .tab').forEach(x => x.classList.toggle('active', x === b));
    if (projAktif === 'baca') {{
      novelAktif = null; partAktif = null;
    }}
    terapkanView();
    simpanHash();
  }});
}});



async function muatNovel() {{
  try {{
    const r = await fetch('/api/novels');
    NOV = await r.json();
    renderNovel();
  }} catch (e) {{
    document.getElementById('view-novel').innerHTML = '<div class="kosong">gagal muat novel: ' + esc(String(e)) + '</div>';
  }}
}}

// === panel Draft Pipeline di tab Baca: ikutan baca draft/final terkinin ===
let DRAFTS = {{drafts: []}};
let draftAktif = null;
let REVIEWS = {{reviews: []}};
let reviewAktif = null;

// === panel Review: hasil analisis naskah per part (3 pilar + 3 saran) ===
async function muatReview() {{
  try {{
    const r = await fetch('/api/review');
    REVIEWS = await r.json();
    renderReviewPanel();
  }} catch (e) {{ /* quiet */ }}
}}

function renderReviewPanel() {{
  const host = document.getElementById('view-review');
  if (!host) return;
  if (!REVIEWS.reviews || !REVIEWS.reviews.length) {{
    host.style.display = 'none';
    return;
  }}
  host.style.display = '';
  if (!reviewAktif) {{
    reviewAktif = REVIEWS.reviews[0].id;
  }}
  let h = '<div class="rev-card"><h3>🔍 Review — analisis naskah (3 pilar + 3 saran)</h3>'
    + '<div class="rev-pick"><select id="review-select">'
    + REVIEWS.reviews.map(r =>
        '<option value="' + esc(r.id) + '"' + (reviewAktif === r.id ? ' selected' : '') + '>'
        + esc(r.label) + (r.novel ? ' · ' + esc(r.novel) : '') + (r.score != null ? ' · ★' + r.score : '') + '</option>'
      ).join('')
    + '</select>'
    + '<button id="review-refresh" title="Muat ulang" style="border:1px solid var(--border);background:var(--surface-2);color:var(--text);border-radius:6px;padding:5px 10px;cursor:pointer">↻</button>'
    + '</div>'
    + '<div id="review-body" class="rev-body"><em>(memuat...)</em></div>'
    + '</div>';
  host.innerHTML = h;
  const sel = document.getElementById('review-select');
  sel.addEventListener('change', () => {{ reviewAktif = sel.value; muatReviewSatu(); simpanHash(); }});
  const rf = document.getElementById('review-refresh');
  rf.addEventListener('click', () => {{ reviewAktif = null; muatReview(); }});
  muatReviewSatu();
}}

async function muatReviewSatu() {{
  const b = document.getElementById('review-body');
  if (!b || !reviewAktif) return;
  try {{
    const resp = await fetch('/api/review/' + encodeURIComponent(reviewAktif));
    const j = await resp.json();
    if (!j) {{ b.innerHTML = '<em>' + esc(j.error || 'kosong') + '</em>'; return; }}
    const p = j.pillars || {{}};
    const pillarBlock = (key, judul, strong, weak) => {{
      let s = '<div class="rev-pillar"><h4>' + esc(judul) + '</h4>';
      if (strong && strong.length) {{
        strong.forEach(x => {{ s += '<div class="rev-li ok">✓ ' + esc(x) + '</div>'; }});
      }}
      if (weak && weak.length) {{
        weak.forEach(x => {{ s += '<div class="rev-li bad">✗ ' + esc(x) + '</div>'; }});
      }}
      s += '</div>';
      return s;
    }};
    let out = '';
    if (j.score != null) out += '<div class="rev-score">★ skor <b>' + esc(j.score) + '</b> / 10 · reviewer: ' + esc(j.reviewer || '-') + '</div>';
    if (j.summary) out += '<div class="rev-sum">' + esc(j.summary) + '</div>';
    out += pillarBlock('prose_voice', '1. Gaya Bahasa & Diksi', p.prose_voice && p.prose_voice.strong, p.prose_voice && p.prose_voice.weak);
    out += pillarBlock('pacing', '2. Teknik Penulisan & Pacing', p.pacing && p.pacing.strong, p.pacing && p.pacing.weak);
    out += pillarBlock('dialog', '3. Kualitas Dialog & Subteks', p.dialog && p.dialog.strong, p.dialog && p.dialog.weak);
    if (j.saran_revisi && j.saran_revisi.length) {{
      out += '<div class="rev-saran"><h4>💡 3 Saran Revisi Paling Dampak</h4>';
      j.saran_revisi.forEach(s => {{
        out += '<div class="saran-item"><span class="s-no">' + esc(s.no) + '.</span> '
          + '<span class="s-issue">' + esc(s.issue) + '</span>'
          + (s.contoh ? '<span class="s-eks">' + esc(s.contoh) + '</span>' : '')
          + (s.dampak ? '<span class="s-dampak">Dampak: ' + esc(s.dampak) + '</span>' : '')
          + '</div>';
      }});
      out += '</div>';
    }}
    b.innerHTML = out || '<em>nggak ada data</em>';
  }} catch (e) {{
    b.innerHTML = '<em>gagal baca review: ' + esc(String(e)) + '</em>';
  }}
}}

async function muatDraft() {{
  try {{
    const r = await fetch('/api/draft');
    DRAFTS = await r.json();
    renderDraftPanel();
  }} catch (e) {{ /* quiet */ }}
}}

function renderDraftPanel() {{
  const host = document.getElementById('view-draft');
  if (!host) return;
  if (!DRAFTS.drafts || !DRAFTS.drafts.length) {{
    host.style.display = 'none';
    return;
  }}
  host.style.display = '';
  // default: draft terbaru (tag=draft, num terbesar)
  if (!draftAktif) {{
    const drafts = DRAFTS.drafts.filter(d => d.tag === 'draft');
    draftAktif = (drafts[drafts.length - 1] || DRAFTS.drafts[0]).id;
  }}
  let h = '<div class="draft-card"><h3>📝 Draft Pipeline — baca terkinin</h3>'
    + '<div class="draft-pick"><select id="draft-select">'
    + DRAFTS.drafts.map(d =>
        '<option value="' + esc(d.id) + '"' + (draftAktif === d.id ? ' selected' : '') + '>'
        + esc(d.tag.toUpperCase()) + ' · ' + esc(d.label) + ' (' + d.kw.toLocaleString('id') + ' kata)</option>'
      ).join('')
    + '</select>'
    + '<button id="draft-refresh" title="Muat ulang" style="border:1px solid var(--border);background:var(--surface-2);color:var(--text);border-radius:6px;padding:5px 10px;cursor:pointer">↻</button>'
    + '</div>'
    + '<div id="draft-reader" class="draft-reader"><em>(memuat...)</em></div>'
    + '</div>';
  host.innerHTML = h;
  const sel = document.getElementById('draft-select');
  sel.addEventListener('change', () => {{ draftAktif = sel.value; muatDraftSatu(); simpanHash(); }});
  const rf = document.getElementById('draft-refresh');
  rf.addEventListener('click', () => {{ draftAktif = null; muatDraft(); }});
  muatDraftSatu();
}}

async function muatDraftSatu() {{
  const r = document.getElementById('draft-reader');
  if (!r || !draftAktif) return;
  try {{
    const resp = await fetch('/api/draft/' + encodeURIComponent(draftAktif));
    const j = await resp.json();
    if (j.isi) {{
      const meta = DRAFTS.drafts.find(d => d.id === draftAktif);
      r.innerHTML = '<h2>' + esc(meta ? meta.label : draftAktif)
        + ' <span class="tag2">' + esc(j.tag) + '</span> <span class="tag2">' + j.kw.toLocaleString('id') + ' kata</span></h2>'
        + '<pre>' + esc(j.isi) + '</pre>';
    }} else {{
      r.innerHTML = '<em>' + esc(j.error || 'kosong') + '</em>';
    }}
  }} catch (e) {{
    r.innerHTML = '<em>gagal baca draft: ' + esc(String(e)) + '</em>';
  }}
}}

// === tab Ide Novel: hasil mentah + komentar + tombol lanjutkan ===
let IDE = {{ ide_no: 0, ide: '', diskusi: '', processed: [], comments: [], sent: null, refs: [] }};

async function muatIde() {{
  const vi = document.getElementById('view-ide');
  try {{
    const r = await fetch('/api/ide');
    IDE = await r.json();
    renderIde();
  }} catch (e) {{
    vi.innerHTML = '<div class="kosong">gagal muat ide: ' + esc(String(e)) + '</div>';
  }}
}}

function renderIde() {{
  const vi = document.getElementById('view-ide');
  const sent = IDE.sent;
  let h = '<div class="ide-grid"><div class="ide-card">'
    + '<h3>💡 Ide #' + esc(IDE.ide_no || '-') + ' — hasil mentah (belum dikembangkan)</h3>'
    + (sent ? '<span class="badge-ok">sudah diteruskan → task ' + esc(sent.task_id) + '</span><br><br>' : '')
    + '<div class="md">' + esc(IDE.ide || '(next_ide.md belum ada)') + '</div>'
    + '</div><div class="ide-side">'
    + '<div class="ide-refs"><h4>🔗 Link referensi (fanmtl.com)</h4>'
    + ((IDE.refs && IDE.refs.length)
        ? IDE.refs.map(r =>
            '<div class="ref-item"><b>#' + esc(r.no) + '</b> ' + esc(r.judul)
            + (r.urls ? '<br>' + r.urls.map(u =>
                '<a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(u) + '</a>').join('<br>') : '')
            + '</div>').join('')
        : '<div style="font-size:11px;color:var(--text-muted)">(belum ada — isi /root/novel/state/fanmtl_links.md)</div>')
    + '</div>'
    + '<div class="ide-komentar">'
    + '<h4>Komentar</h4>'
    + '<textarea id="ide-kom-body" placeholder="Tulis catatan / masukan utk Ide ini..."></textarea>'
    + '<select id="ide-kom-kat" style="flex:0 0 90px"></select>'
    + '<button id="ide-kom-kan" style="flex:1;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:6px;font-size:12px;cursor:pointer">Kirim</button>'
    + '<div style="font-size:11px;color:var(--text-muted);margin-top:4px">Setelah Kirim, tombol jadi nonaktif sampai muat ulang.</div>'
    + '<div style="margin-top:10px;font-size:11.5px;color:var(--text-muted)">Daftar komentar (' + IDE.comments.length + ') — di bawah input:</div>'
    + '<div class="clist">' + IDE.comments.map(c =>
        '<div class="citem"><b>' + esc(c.author || 'user') + '</b> [' + esc(c.kategori || 'lain') + ']<br>'
        + esc(c.body) + '</div>').join('') + '</div>'
    + '<div class="ide-lanjut">'
    + '<h4 style="font-size:12px;color:var(--text-muted);margin:0 0 8px">Lanjutkan proses</h4>'
    + (sent
      ? '<div class="senti">Ide #' + esc(IDE.ide_no) + ' sudah diteruskan ke draft-writer (task ' + esc(sent.task_id) + '). Cek tab Novel / board untuk progress.</div>'
      : '<button class="btn-lanjut" id="ide-lanjut-btn">▶ Lanjutkan → draft-writer</button>'
        + '<div style="font-size:11px;color:var(--text-muted);margin-top:6px">Membuat task "kembangkan Ide #N" di board (status ready, subdivisi Penerbitan). Ulangi kalau mau iterasi.</div>')
    + '</div></div></div>';
  vi.innerHTML = h;
  const kan = vi.querySelector('#ide-kom-kan');
  if (kan) kan.addEventListener('click', () => {{
    const body = vi.querySelector('#ide-kom-body').value.trim();
    if (!body) return;
    const kat = vi.querySelector('#ide-kom-kat').value;
    // optimis: disable tombol, input tetap tampil
    kan.disabled = true;
    kan.textContent = 'ngirim...';
    kirim('/api/ide-comment', {{ ide_no: IDE.ide_no, ide: IDE.ide_no, kategori: kat, body: body, author: 'user' }})
      .then(() => muatIde())
      .catch(() => {{ kan.disabled = false; kan.textContent = 'Kirim'; }});
  }});
  const btn = vi.querySelector('#ide-lanjut-btn');
  if (btn) btn.addEventListener('click', async () => {{
    if (!confirm('Teruskan Ide #' + IDE.ide_no + ' ke draft-writer?')) return;
    btn.disabled = true; btn.textContent = 'mengirim...';
    try {{
      const r = await kirim('/api/ide-lanjutkan', {{ ide_no: IDE.ide_no }});
      alert('Ide #' + IDE.ide_no + ' diteruskan → task ' + r.id);
      muatIde();
    }} catch (e) {{
      alert('gagal teruskan: ' + e);
      btn.disabled = false; btn.textContent = '▶ Lanjutkan → draft-writer';
    }}
  }});
}}

function renderNovel() {{
  const vn = document.getElementById('view-novel');
  let h = '<div class="novel-grid">';
  NOV.novels.forEach(n => {{
    const stBadge = n.status === 'selesai' ? '<span class="badge-ok">selesai</span>'
      : n.status === 'arsip' ? '<span class="badge-info">arsip</span>'
      : '<span class="badge-warn">in-progress</span>';
    h += '<div class="novel-card ' + (novelAktif === n.id ? 'aktif' : '') + '" data-slug="' + esc(n.id) + '">'
      + '<h3>' + esc(n.judul) + '</h3>'
      + '<div class="st">' + stBadge + ' · ' + esc(n.genre) + '</div>'
      + '<div class="meta2"><span class="tag2">' + n.n_part + ' part</span>'
      + '<span class="tag2">' + n.total_kw.toLocaleString('id') + ' kata</span>'
      + (n.n_komentar ? '<span class="tag2">' + n.n_komentar + ' komentar</span>' : '')
      + '</div></div>';
  }});
  h += '</div>';
  if (novelAktif) h += renderDetail();
  vn.innerHTML = h;
  // wire novel cards
  vn.querySelectorAll('.novel-card').forEach(c => {{
    c.addEventListener('click', () => {{
      novelAktif = c.dataset.slug;
      partAktif = null;
      renderNovel();
      muatPart();
      simpanHash();
    }});
  }});
  // wire dropdown part
  const pselect = vn.querySelector('#part-select');
  if (pselect) {{
    pselect.addEventListener('change', () => {{
      partAktif = pselect.value || null;
      muatPart();
      simpanHash();
    }});
    // kalau partAktif sudah ada (dari hash refresh), set nilai select + muat
    if (partAktif) pselect.value = partAktif;
  }}
  // wire comment submit
  const cf = vn.querySelector('.comment-form');
  if (cf) {{
    cf.addEventListener('submit', e => {{
      e.preventDefault();
      const kat = cf.querySelector('select[name="kategori"]').value;
      const body = cf.querySelector('textarea[name="body"]').value.trim();
      const author = cf.querySelector('input[name="author"]').value.trim() || 'user';
      if (!body) return;
      kirim('/api/novel-comment', {{novel_id: novelAktif, kategori: kat, body: body, author: author}})
        .then(() => muatNovel());
    }});
  }}
  // kalau partAktif sudah set (dari refresh/hash), muat part sekarang
  if (partAktif) muatPart();
}}

function renderDetail() {{
  const n = NOV.novels.find(x => x.id === novelAktif);
  if (!n) return '';
  let h = '<div class="novel-detail2">';
  // dropdown pilih part (bukan list panjang)
  h += '<div class="part-picker"><label>Pilih Part (' + n.n_part + ')</label>'
    + '<select id="part-select">'
    + '<option value="">— pilih —</option>';
  // sort numerik biar bab 2 sebelum bab 10
  const sorted = n.parts.slice().sort((a,b) => {{
    const na = parseInt((a.label.match(/(\\d+)/)||[0])[0]) || 0;
    const nb = parseInt((b.label.match(/(\\d+)/)||[0])[0]) || 0;
    return na - nb;
  }});
  sorted.forEach(p => {{
    h += '<option value="' + esc(p.label) + '"' + (partAktif === p.label ? ' selected' : '') + '>'
      + esc(p.label) + ' (' + p.kw.toLocaleString('id') + ' kata)</option>';
  }});
  h += '</select></div>';
  // reader
  h += '<div id="part-reader" class="part-reader"><em>(pilih part di atas untuk baca)</em></div>';
  // comment
  h += '<div class="comment-box"><h4>Komentar — ' + esc(n.judul) + '</h4>';
  h += '<form class="comment-form">'
    + '<select name="kategori">'
    + '<option value="plot">Perubahan Plot</option>'
    + '<option value="karakter">Penyesuaian Karakter</option>'
    + '<option value="penyesuaian">Penyesuaian Lain</option>'
    + '<option value="lain">Umum</option>'
    + '</select>'
    + '<textarea name="body" placeholder="Catatan: perubahan plot part selanjutnya, penyesuaian karakter, dll..."></textarea>'
    + '<input name="author" placeholder="nama (opsional)" style="width:130px">'
    + '<button type="submit">Kirim</button>'
    + '</form>';
  const cms = NOV.comments[n.id] || [];
  if (cms.length) {{
    cms.forEach(c => {{
      h += '<div class="comment-item"><span class="cat ' + esc(c.kategori) + '">' + esc(c.kategori) + '</span>'
        + esc(c.body)
        + '<div class="meta3">oleh ' + esc(c.author) + ' · ' + esc(new Date(c.dibuat * 1000).toLocaleString('id')) + '</div></div>';
    }});
  }} else {{
    h += '<div class="meta3" style="color:var(--text-muted)">Belum ada komentar.</div>';
  }}
  h += '</div></div>';
  return h;
}}

async function muatPart() {{
  if (!novelAktif || !partAktif) return;
  const r = document.getElementById('part-reader');
  try {{
    const resp = await fetch('/api/novel-part/' + encodeURIComponent(novelAktif) + '/' + encodeURIComponent(partAktif));
    const j = await resp.json();
    const n = NOV.novels.find(x => x.id === novelAktif);
    r.innerHTML = '<h2>' + esc(n ? n.judul : novelAktif) + ' — ' + esc(partAktif) + '</h2>'
      + '<pre>' + esc(j.isi || '(kosong)') + '</pre>';
  }} catch (e) {{
    r.innerHTML = '<em>gagal baca part: ' + esc(String(e)) + '</em>';
  }}
}}

// === monitoring tab ===
let MON = {{providers: [], models: [], user: {{}}, recommendations: [], timestamp: 0}};
let monitorInterval = null;

async function muatMonitor() {{
  try {{
    const r = await fetch('/api/monitoring');
    MON = await r.json();
    renderMonitor();
  }} catch (e) {{
    document.getElementById('view-monitor').innerHTML = '<div class="kosong">gagal muat monitoring: ' + esc(String(e)) + '</div>';
  }}
}}

function startMonitorRefresh() {{
  if (monitorInterval) clearInterval(monitorInterval);
  muatMonitor();  // load sekarang
  monitorInterval = setInterval(muatMonitor, 30000);  // refresh setiap 30 detik
}}

function stopMonitorRefresh() {{
  if (monitorInterval) {{
    clearInterval(monitorInterval);
    monitorInterval = null;
  }}
}}

function renderMonitor() {{
  const vm = document.getElementById('view-monitor');
  let h = '<div class="monitor-container">';
  h += '<h2>📊 Monitoring — Provider & Model Health</h2>';
  // 1. Provider status
  h += '<div class="monitor-section"><h3>Provider Status</h3><div class="provider-grid">';
  MON.providers.forEach(p => {{
    const statusBadge = p.status === 'ok' ? '<span class="badge-ok">OK</span>' : '<span class="badge-warn">DOWN</span>';
    h += '<div class="provider-card"><h4>' + esc(p.name) + '</h4>'
      + '<div class="st">' + statusBadge + ' · ' + esc(p.base_url) + '</div>'
      + '<div class="meta2"><span class="tag2">' + p.models.length + ' models</span></div></div>';
  }});
  h += '</div></div>';
  // 2. Model status
  h += '<div class="monitor-section"><h3>Model Availability (Top 3)</h3><table class="model-table">';
  h += '<tr><th>Model</th><th>Status</th><th>Last Error</th></tr>';
  MON.models.forEach(m => {{
    let statusBadge = '';
    if (m.status === 'ok') statusBadge = '<span class="badge-ok">OK</span>';
    else if (m.status === 'cooldown') statusBadge = '<span class="badge-warn">COOLDOWN</span>';
    else if (m.status === 'no-cred') statusBadge = '<span class="badge-err">NO CRED</span>';
    else statusBadge = '<span class="badge-err">ERROR</span>';
    h += '<tr><td>' + esc(m.model) + '</td><td>' + statusBadge + '</td><td>' + (m.last_error ? esc(m.last_error) : '—') + '</td></tr>';
  }});
  h += '</table></div>';
  // 3. User stats
  h += '<div class="monitor-section"><h3>User Stats</h3>';
  h += '<div class="stats-grid">';
  h += '<div class="stat-card"><span class="stat-num">' + MON.user.task_count + '</span><span class="stat-label">Tasks</span></div>';
  h += '<div class="stat-card"><span class="stat-num">' + MON.user.novel_count + '</span><span class="stat-label">Novels</span></div>';
  h += '<div class="stat-card"><span class="stat-num">' + MON.user.part_count + '</span><span class="stat-label">Parts</span></div>';
  h += '</div></div>';
  // 4. Rekomendasi
  h += '<div class="monitor-section"><h3>Rekomendasi Provider</h3>';
  MON.recommendations.forEach(rec => {{
    const recClass = rec.type === 'info' ? 'rec-info' : 'rec-warn';
    h += '<div class="rec-item ' + recClass + '">' + esc(rec.message) + '</div>';
  }});
  h += '</div>';
  h += '<div class="monitor-footer">Last update: ' + esc(new Date(MON.timestamp * 1000).toLocaleString('id')) + '</div>';
  h += '</div>';
  vm.innerHTML = h;
}}

// === provider management tab (delegasi ke modul eksternal /mods/provmgmt.js) ===
// startPMRefresh / stopPMRefresh dipanggil dari handler tab di atas.
// Modulnya mendaftarkan diri via window.KanbanModules.provmgmt (start, stop, load).
function startPMRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.provmgmt);
  if (m && m.start) m.start();
}}
function stopPMRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.provmgmt);
  if (m && m.stop) m.stop();
}}

// === control center tab (delegasi ke modul eksternal /mods/control.js) ===
// startControlRefresh / stopControlRefresh dipanggil dari terapkanView.
// Modul mendaftarkan diri via window.KanbanModules.control (start, stop, load).
function startControlRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.control);
  if (m && m.start) m.start();
}}
function stopControlRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.control);
  if (m && m.stop) m.stop();
}}

// === Provider Triage Board tab (delegasi ke modul eksternal /mods/ptb.js) ===
// startPTBRefresh / stopPTBRefresh dipanggil dari terapkanView.
// Modul mendaftarkan diri via window.KanbanModules.ptb (start, stop, load).
function startPTBRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.ptb);
  if (m && m.start) m.start();
}}
function stopPTBRefresh() {{
  const m = (window.KanbanModules && window.KanbanModules.ptb);
  if (m && m.stop) m.stop();
}}


// === Video Schedule panel: muat + refresh 30dtk ===
let VID = {{}};
let vidInterval = null;
async function muatVideo() {{
  try {{
    const r = await fetch('/api/video-schedule');
    VID = await r.json();
    renderVideoPanel();
  }} catch (e) {{
    document.getElementById('view-video').innerHTML = '<div class="hint">gagal muat video-schedule: ' + esc(String(e)) + '</div>';
  }}
}}
function startVideoRefresh() {{ stopVideoRefresh(); muatVideo(); vidInterval = setInterval(muatVideo, 30000); }}
function stopVideoRefresh() {{ if (vidInterval) {{ clearInterval(vidInterval); vidInterval = null; }} }}
function renderVideoPanel() {{
  const v = document.getElementById('view-video');
  const d = VID || {{}};
  let next = '—';
  if (d.next) {{ try {{ next = new Date(d.next).toLocaleString('id',{{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'short'}}); }} catch(e){{ next = String(d.next).slice(0,16); }} }}
  let h = '<div class="vid-wrap">';
  h += '<div class="vid-cta"><button onclick="muatVideo()">↻ Refresh</button><span class="hint">State /root/novel/state/video/schedule.json · auto 30dtk · KPI info-bar di header</span></div>';
  h += '<div class="vid-grid">';
  const run = d.render_status === 'running';
  h += '<div class="vid-card"><h3>Sedang di-render</h3>'
    + '<div class="vid-kv"><span class="k">Status</span><span class="vid-badge '+(run?'run':'idle')+'">'+(run?'RUNNING':'idle')+'</span></div></div>';
  h += '<div class="vid-card"><h3>Jadwal harian</h3>'
    + '<div class="vid-kv"><span class="k">Next video</span><span class="v">'+esc(next)+'</span></div>'
    + '<div class="vid-kv"><span class="k">Quote pool</span><span class="v">'+esc(d.pool||'—')+' (idx '+(d.index||0)+')</span></div></div>';
  h += '<div class="vid-card"><h3>Output terakhir</h3>';
  ['tiktok','shorts','reels'].forEach(function(pl){{
    const op=(d.outputs&&d.outputs[pl]);
    h += '<div class="vid-kv"><span class="k">'+pl+'</span><span class="v">'+(op?'✓':'—')+'</span></div>';
    if(op) h += '<div class="vid-path">'+esc(op)+'</div>';
  }});
  h += '</div></div>';
  h += '<div class="vid-card"><h3>Riwayat video harian</h3><div class="vid-riwayat">';
  const ri=(d.riwayat||[]);
  if(!ri.length) h += '<div class="hint">belum ada riwayat</div>';
  ri.slice().reverse().forEach(function(r){{
    h += '<div class="vid-row"><div class="d">'+esc(r.tanggal||'')+'</div>'
       + '<div class="p"><span>tiktok</span><span>shorts</span><span>reels</span></div>'
       + '<div class="meta">size '+(r.size_mb!=null?r.size_mb+'MB':'—')
       + ' · TG '+(r.tg_sent?'<b style="color:var(--ok)">terkirim</b>':'<b style="color:var(--warn)">belum</b>')
       + (r.font?' · '+esc(r.font):'')+'</div></div>';
  }});
  h += '</div></div></div>';
  v.innerHTML = h;
}}
// === Swarm panel: muat + refresh 30dtk (pattern muatVideo, data dari /api/swarm) ===
let SWM = {{}};
let swmInterval = null;
async function muatSwarm() {{
  try {{
    const r = await fetch('/api/swarm');
    SWM = await r.json();
    renderSwarmPanel();
  }} catch (e) {{
    const v = document.getElementById('view-swarm');
    if (v) v.innerHTML = '<div class="kosong">gagal muat swarm: ' + esc(String(e)) + '</div>';
  }}
}}
function startSwarmRefresh() {{ stopSwarmRefresh(); muatSwarm(); swmInterval = setInterval(muatSwarm, 30000); }}
function stopSwarmRefresh() {{ if (swmInterval) {{ clearInterval(swmInterval); swmInterval = null; }} }}
function swmAgeH(m) {{
  if (m == null) return '';
  const mn = Math.floor(m / 60);
  if (mn < 1) return '<' + m + ' dtk';
  if (mn < 60) return mn + ' mnt';
  return Math.floor(mn / 60) + ' jam ' + (mn % 60) + 'm';
}}
function renderSwarmPanel() {{
  const v = document.getElementById('view-swarm');
  if (!v) return;
  const d = SWM || {{}};
  const k = d.kpi || {{}};
  let h = '<div class="swm-wrap">';
  // KPI strip
  h += '<div class="swm-kpi">';
  h += '<div class="stat-card"><span class="stat-num" style="color:'+(k.providers_healthy>=k.providers_total?'var(--ok)':'var(--warn)')+'">' + (k.providers_healthy||0) + '/' + (k.providers_total||0) + '</span><span class="stat-label">Provider sehat</span></div>';
  h += '<div class="stat-card"><span class="stat-num">' + (k.cron_active||0) + '/' + (k.cron_total||0) + '</span><span class="stat-label">Cron aktif</span></div>';
  h += '<div class="stat-card"><span class="stat-num" style="color:'+(k.gateway_live?'var(--ok)':'var(--err)')+'">' + (k.gateway_live?'LIVE':'DOWN') + '</span><span class="stat-label">Gateway :'+(k.gateway_port||20128)+'</span></div>';
  h += '<div class="stat-card"><span class="stat-num">' + esc(k.video_next||'—') + '</span><span class="stat-label">Video next · render: '+esc(d.video_render||'idle')+'</span></div>';
  h += '</div>';
  if (d.warn) h += '<div class="swm-warn">⚠ ' + esc(d.warn) + '</div>';
  // 2x2 sub-panel grid
  h += '<div class="swm-grid">';
  // Agent Map
  h += '<div class="swm-panel"><h3>Agent Map</h3><div class="swm-map">';
  (d.agents||[]).forEach(function(a) {{
    let cls = 'swm-node ' + (a.type||'');
    let stcls = 'st-mid', sttxt = esc(a.status||'—');
    if (a.status === 'live' || a.status === 'on' || a.status === 'active' || a.status === 'healthy') stcls = 'st-ok';
    if (a.status === 'down' || a.status === 'off' || a.status === 'degraded' || a.status === 'error') stcls = 'st-bad';
    h += '<div class="' + cls + '"><span class="n">' + esc(a.name||'') + '</span><span class="s"><span class="' + stcls + '">' + sttxt + '</span>'
      + (a.sched ? '<span>' + esc(a.sched) + '</span>' : '')
      + (a.role ? '<span>' + esc(a.role) + '</span>' : '')
      + '</span></div>';
  }});
  h += '</div></div>';
  // Live Metrics
  h += '<div class="swm-panel"><h3>Live Metrics ' + (d.provider_generated_at ? '<span style="font-weight:400;text-transform:none;color:var(--text-muted);letter-spacing:0">(report ' + esc(String(d.provider_generated_at).slice(0,16)) + 'Z)</span>' : '') + '</h3><div class="swm-metrics">';
  if (!(d.providers||[]).length) h += '<div class="swm-hint">provider report tidak tersedia</div>';
  (d.providers||[]).forEach(function(p) {{
    const sc = p.score||0;
    const cls = sc >= 90 ? '' : (sc >= 60 ? 'amber' : 'red');
    h += '<div class="swm-prov"><div class="h"><b>' + esc(p.name||'') + '</b><span>' + (sc|0) + '% · ' + esc(p.status||'') + '</span></div>'
      + '<div class="swm-bar"><i class="' + cls + '" style="width:' + Math.max(0,Math.min(100,sc)) + '%"></i></div>'
      + '<div class="m">err ' + (p.err_rate||0) + '% · lat ' + (p.last_ms!=null?p.last_ms+'ms':'—') + ' · ' + (p.calls||0) + ' calls 24h</div></div>';
  }});
  h += '</div></div>';
  // Message Stream
  h += '<div class="swm-panel"><h3>Message Stream</h3><div class="swm-stream">';
  if (!(d.stream||[]).length) h += '<div class="swm-hint">belum ada event</div>';
  (d.stream||[]).forEach(function(s) {{
    h += '<div class="row"><span class="t">' + esc(s.ts||'') + '</span> <span class="src">[' + esc(s.src||'') + ']</span> ' + esc(s.text||'') + '</div>';
  }});
  h += '</div></div>';
  // Active Tasks
  h += '<div class="swm-panel"><h3>Active Tasks</h3>';
  if (!(d.active_tasks||[]).length) {{
    h += '<div class="swm-hint">tidak ada task running/review/blocked/scheduled</div>';
  }} else {{
    h += '<table class="swm-table"><tbody>';
    (d.active_tasks||[]).forEach(function(t) {{
      h += '<tr><td class="t">' + esc(t.title||t.id) + '</td>'
        + '<td><span class="swm-badge ' + esc(t.status||'') + '">' + esc(t.status||'') + '</span></td>'
        + '<td class="a">' + esc(t.assignee||'—')
        + (t.heartbeat_age_s != null ? ' · ' + swmAgeH(t.heartbeat_age_s) + ' lalu' : '')
        + '</td></tr>';
    }});
    h += '</tbody></table>';
  }}
  h += '<div class="swm-hint">auto refresh 30dtk · sumber: provider_health_report.json · cron jobs.json · task_events · tasks</div>';
  h += '</div>';
  h += '</div></div>';
  v.innerHTML = h;
}}

// === info-bar header + auto-refresh global 5 menit ===
let lastUpdated=null;
async function muatInfoBar() {{
  try {{
    const r=await fetch('/api/info-header');
    const d=await r.json();
    lastUpdated=new Date();
    const set=(id,val)=>{{ const e=document.getElementById(id); if(e)e.innerHTML=val; }};
    set('ib-update','update <b style="color:var(--text)">'+lastUpdated.toLocaleTimeString('id',{{hour:'2-digit',minute:'2-digit'}})+'</b>');
    set('ib-novel','novel <b style="color:var(--text)">'+(d.novel_bab_aktif!=null?d.novel_bab_aktif:'—')+' bab</b>');
    set('ib-video','video <b style="color:var(--text)">'+esc(d.video_next_hhmm||'—')+'</b>');
    const run=(d.video_render_status==='running');
    set('ib-render','render <b style="color:'+(run?'#fb0':'var(--ok)')+'">'+(run?'running':'idle')+'</b>');
  }} catch(e){{}}
}}
function startAutoRefresh() {{ stopAutoRefresh(); muatInfoBar(); window._autoRefresh=setInterval(muatInfoBar,300000); }}
function stopAutoRefresh() {{ if(window._autoRefresh){{ clearInterval(window._autoRefresh); window._autoRefresh=null; }} }}

// === init: restore dari hash (refresh gak reset) ===
if (location.hash) {{
  bacaHash();   // baca #baca/<novel>?part=  atau  #proj/<x>
}} else {{
  gambar();     // default: tab "Semua"
}}
muat();
startAutoRefresh();
muatVideo();
window._swmInit=setInterval(muatSwarm, 60000);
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
            import urllib.parse
            path = urllib.parse.urlparse(self.path).path
            if path in ("/", "/index.html"):
                b = render(baca()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store, must-revalidate")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            elif path == "/api/tasks":
                self._json(baca())
            elif path == "/api/novels":
                self._json(baca_novel())
            elif path == "/api/monitoring":
                self._json(baca_monitoring())
            elif path == "/api/control":
                self._json(baca_control())
            elif path == "/api/provider-mgmt":
                self._json(baca_provider_mgmt())
            elif path == "/api/ptb":
                # Provider Triage Board (OmniRoute) — read-only
                import ptb_module
                self._json(ptb_module.baca_ptb())
            elif path == "/api/ide":
                self._json(baca_ide())
            elif path == "/api/draft":
                self._json(baca_draft())
            elif path.startswith("/api/draft/"):
                did = urllib.parse.unquote(path[len("/api/draft/"):])
                if did and ".." not in did:
                    self._json(baca_satu_draft(did))
                else:
                    self.send_error(400)
            elif path == "/api/review":
                self._json(baca_review())
            elif path == "/api/video-schedule":
                # Panel Video Schedule (Sistem grup): rotasi + riwayat + status render
                self._json(baca_video_schedule())
            elif path == "/api/info-header":
                # Info-bar header: 1 fetch ringan (novel bab aktif + video next + render status)
                self._json(baca_info_header())
            elif path == "/api/swarm":
                # Panel Swarm (Mission Control): KPI + agent map + live metrics + stream + active tasks
                self._json(baca_swarm())
            elif path.startswith("/api/review/"):
                rid = urllib.parse.unquote(path[len("/api/review/"):])
                if rid and ".." not in rid:
                    self._json(baca_satu_review(rid))
                else:
                    self.send_error(400)
            elif path.startswith("/api/novel-part"):
                # /api/novel-part/<slug>/<label>
                seg = [s for s in path.split("/") if s]
                if len(seg) == 4 and seg[0] == "api" and seg[1] == "novel-part":
                    self._json(baca_satu_part(seg[2], seg[3]))
                else:
                    self.send_error(404)
            elif path == "/api/quota-router":
                # Quota-aware routing + exhaustion + prewarm reports
                import json as _json_mod
                base = Path("/root/kanban_mods")
                payload = {}
                for rep in ("quota_router_report.json", "exhaustion_predictor_report.json", "prewarm_report.json"):
                    fp = base / rep
                    if fp.exists():
                        payload[rep.replace("_report", "").replace(".json", "")] = parse_json_safe(
                            fp.read_text(encoding="utf-8"), default={}, source_label=rep
                        )
                if payload:
                    self._json(payload)
                else:
                    self._json({"ok": False, "error": "report belum ada"})
            elif path == "/api/schedule":
                # Jadwal per-novel (tab 'Jadwal')
                sys.path.insert(0, "/root/kanban_mods")
                import novel_schedule
                self._json(novel_schedule.baca_schedule_all())
            elif path.startswith("/api/schedule/"):
                nid = urllib.parse.unquote(path[len("/api/schedule/"):])
                if nid and ".." not in nid:
                    sys.path.insert(0, "/root/kanban_mods")
                    import novel_schedule
                    self._json(novel_schedule.baca_schedule_satu(nid))
                else:
                    self.send_error(400)
            elif path == "/api/roles-mapping":
                sys.path.insert(0, "/root/kanban_mods")
                import novel_schedule
                self._json(novel_schedule.get_role_mapping())
            elif path.startswith("/mods/"):
                # Sajikan modul JS/CSS dari /root/kanban_mods/
                fname = Path(path.split("/mods/")[-1])
                if ".." in fname.parts:
                    self.send_error(400)
                    return
                fpath = Path("/root/kanban_mods") / fname.name
                if not fpath.exists() or not fpath.is_file():
                    self.send_error(404)
                    return
                b = fpath.read_bytes()
                ctype = "application/javascript" if fname.suffix == ".js" else "text/css"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store, must-revalidate")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            else:
                self.send_error(404)

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                con = sqlite3.connect(str(DB))
                if self.path == "/api/pindah":
                    tid, status = req["id"], req["status"]
                    if status not in VALID + ["review"]:
                        raise ValueError(f"status tidak sah: {status}")
                    # hermes gak punya 'review' native -> simpan ke body flag + status ready
                    if status == "review":
                        con.execute(
                            "UPDATE tasks SET status='ready' WHERE id=?", (tid,))
                    else:
                        cur = con.execute(
                            "UPDATE tasks SET status=? WHERE id=?", (status, tid))
                        # Simpan departemen/subdivisi jika dikirim
                        subdivisi = (req.get("subdivisi") or "").strip()
                        if subdivisi:
                            import time as _t
                            con.execute(
                                "INSERT INTO task_meta (task_id, stage, project, updated_at) VALUES (?,?,?,?)"
                                " ON CONFLICT(task_id) DO UPDATE SET stage=excluded.stage, updated_at=excluded.updated_at",
                                (tid, subdivisi, "subdivisi", int(_t.time())))
                        con.commit()
                        ok = cur.rowcount > 0
                        self._json({"ok": ok, **({} if ok else {"error": "id tak ada"})})
                        return
                    con.commit()
                    self._json({"ok": True})
                elif self.path == "/api/tambah":
                    import time, uuid
                    judul = (req.get("title") or "").strip()
                    status = req.get("status", "backlog")
                    body = req.get("body") or ""
                    if not judul:
                        raise ValueError("judul kosong")
                    # back-map dalang -> hermes
                    hermes = {"backlog": "todo", "ready": "ready", "in_progress": "running",
                              "blocked": "blocked", "review": "ready", "done": "done"}[status]
                    tid = "t_" + uuid.uuid4().hex[:8]
                    con.execute(
                        "INSERT INTO tasks (id,title,body,status,priority,created_at,created_by,workspace_kind)"
                        " VALUES (?,?,?,?,?,?,?,?)",
                        (tid, judul, body, hermes, 0, int(time.time()), "board-dalang",
                         _ws_kind(req.get("workspace_path"))))
                    # Simpan subdivisi ke task_meta jika ada
                    subdivisi = (req.get("subdivisi") or "").strip()
                    if subdivisi:
                        con.execute(
                            "INSERT INTO task_meta (task_id, stage, project, updated_at) VALUES (?,?,?,?)"
                            " ON CONFLICT(task_id) DO UPDATE SET stage=excluded.stage, updated_at=excluded.updated_at",
                            (tid, subdivisi, "subdivisi", int(time.time())))
                    con.commit()
                    self._json({"ok": True, "id": tid})
                elif self.path == "/api/hapus":
                    cur = con.execute("DELETE FROM tasks WHERE id=?", (req["id"],))
                    con.commit()
                    self._json({"ok": cur.rowcount > 0})
                elif self.path == "/api/progress":
                    # toggle step: {id, step}  -> set done=1; jika sudah done -> 0
                    tid, step = req.get("id"), req.get("step")
                    import time as _t
                    nowi = int(_t.time())
                    # upsert task_progress
                    con.execute(
                        "INSERT INTO task_progress (task_id, step, done, at) VALUES (?,?,0,?)"
                        " ON CONFLICT DO NOTHING", (tid, step, nowi))
                    cur = con.execute(
                        "UPDATE task_progress SET done = CASE WHEN done=1 THEN 0 ELSE 1 END"
                        " WHERE task_id=? AND step=?", (tid, step))
                    done = con.execute(
                        "SELECT COUNT(*) FROM task_progress WHERE task_id=? AND done=1", (tid,)).fetchone()[0]
                    total = con.execute(
                        "SELECT COUNT(*) FROM task_progress WHERE task_id=?", (tid,)).fetchone()[0]
                    pct = round(done/total*100) if total else 0
                    # sinkronkan task_meta.done_steps + progress_pct
                    con.execute(
                        "INSERT INTO task_meta (task_id, done_steps, progress_pct, updated_at) VALUES (?,?,?,?)"
                        " ON CONFLICT(task_id) DO UPDATE SET done_steps=excluded.done_steps,"
                        " progress_pct=excluded.progress_pct, updated_at=excluded.updated_at",
                        (tid, done, pct, nowi))
                    con.commit()
                    self._json({"ok": True, "pct": pct, "done": done, "total": total})
                elif self.path == "/api/novel-comment":
                    # tambah komentar novel: {novel_id, kategori, body, author}
                    import time as _t
                    nowi = int(_t.time())
                    nid = (req.get("novel_id") or "").strip()
                    kat = (req.get("kategori") or "lain").strip()
                    body = (req.get("body") or "").strip()
                    author = (req.get("author") or "user").strip()
                    if not nid or not body:
                        raise ValueError("novel_id + body wajib")
                    cur = con.execute(
                        "INSERT INTO novel_comment (novel_id, kategori, body, author, dibuat) VALUES (?,?,?,?,?)",
                        (nid, kat, body, author, nowi))
                    con.commit()
                    self._json({"ok": True, "id": cur.lastrowid, "kategori": kat})
                elif self.path == "/api/ide-comment":
                    # komentar hasil ide: {ide_no, kategori, body, author}
                    import time as _t
                    nowi = int(_t.time())
                    con.execute("CREATE TABLE IF NOT EXISTS ide_comment ("
                                "id INTEGER PRIMARY KEY, ide_no INTEGER, kategori TEXT, body TEXT, "
                                "author TEXT, dibuat INTEGER)")
                    ino = int(req.get("ide_no") or 0)
                    kat = (req.get("kategori") or "lain").strip()
                    body = (req.get("body") or "").strip()
                    author = (req.get("author") or "user").strip()
                    if not body:
                        raise ValueError("body wajib")
                    cur = con.execute(
                        "INSERT INTO ide_comment (ide_no, kategori, body, author, dibuat) VALUES (?,?,?,?,?)",
                        (ino, kat, body, author, nowi))
                    con.commit()
                    self._json({"ok": True, "id": cur.lastrowid})
                elif self.path == "/api/ide-lanjutkan":
                    # teruskan ide ke draft-writer: {ide_no}
                    try:
                        tid = lanjutkan_ide(int(req.get("ide_no") or 0))
                        self._json({"ok": True, "id": tid})
                    except Exception as e:
                        self._json({"ok": False, "err": str(e)})
                    return
                elif self.path == "/api/provider-key":
                    # set key untuk provider: {provider, key}
                    provider = (req.get("provider") or "").strip()
                    key = (req.get("key") or "").strip()
                    if not provider or not key:
                        raise ValueError("provider + key wajib")
                    result = set_provider_key(provider, key)
                    if "error" in result:
                        self._json({"ok": False, "error": result["error"]}, 400)
                    else:
                        self._json({"ok": True, "provider": provider})
                elif self.path == "/api/provider-add-account":
                    # tambah akun baru (multi-akun / key pool): {provider, name, key}
                    provider = (req.get("provider") or "").strip()
                    if not provider:
                        raise ValueError("provider wajib")
                    result = add_provider_account(provider,
                                                  (req.get("name") or "").strip(),
                                                  (req.get("key") or "").strip())
                    if "error" in result:
                        self._json({"ok": False, "error": result["error"]}, 400)
                    else:
                        self._json({"ok": True, "provider": provider, "account": result.get("account")})
                elif self.path == "/api/ptb":
                    # POST: simpan triage PTB (override lane + next_action). read-only DB OmniRoute.
                    import ptb_module
                    key = (req.get("key") or "").strip()
                    if not key:
                        raise ValueError("key wajib")
                    ptb_module.simpan_triage(
                        key,
                        impact=req.get("impact"), urgency=req.get("urgency"),
                        risk=req.get("risk"), effort=req.get("effort"),
                        next_action=req.get("next_action"),
                        decision_lane=req.get("decision_lane"),
                        override_reason=req.get("override_reason"))
                    self._json({"ok": True, "key": key,
                                "lane": req.get("decision_lane") or "auto"})
                elif self.path == "/api/schedule":
                    # POST: update progress / simpan jadwal novel
                    sys.path.insert(0, "/root/kanban_mods")
                    import novel_schedule
                    act = (req.get("action") or "").strip()
                    if act == "progress":
                        nid = (req.get("novel") or "").strip()
                        tahap = (req.get("tahap") or "").strip()
                        progress = int(req.get("progress") or 0)
                        status = req.get("status")
                        note = req.get("note", "")
                        if not nid or not tahap:
                            raise ValueError("novel + tahap wajib")
                        res = novel_schedule.update_progress(nid, tahap, progress, status, note)
                        self._json(res)
                    elif act == "init":
                        # Inisialisasi jadwal semua novel dari /api/novels
                        novels = baca_novel().get("novels", [])
                        res = novel_schedule.init_schedule_semua(novels)
                        self._json(res)
                    elif act == "save":
                        nid = (req.get("novel") or "").strip()
                        data = req.get("data") or {}
                        if not nid:
                            raise ValueError("novel wajib")
                        res = novel_schedule.simpan_schedule(nid, data)
                        self._json(res)
                    else:
                        raise ValueError("action tidak dikenal: " + act)
                elif self.path == "/api/control":
                    # Control Center quick-action. Dua operasi:
                    #   {action:"create", title, assignee, due_at, priority, status, body}
                    #   {action:"set",    id, status}
                    import time as _t
                    import uuid as _uuid
                    nowi = int(_t.time())
                    act = (req.get("action") or "").strip()
                    if act == "create":
                        judul = (req.get("title") or "").strip()
                        if not judul:
                            raise ValueError("judul task wajib diisi")
                        status = (req.get("status") or "backlog").strip()
                        if status not in VALID:
                            raise ValueError("status tidak sah (pakai " + "/".join(VALID) + ")")
                        hermes = {"backlog": "todo", "ready": "ready", "in_progress": "running",
                                  "blocked": "blocked", "review": "ready", "done": "done"}[status]
                        assignee = (req.get("assignee") or "").strip()
                        prio = int(req.get("priority") or 0)
                        body = (req.get("body") or "")
                        tid = "t_" + _uuid.uuid4().hex[:8]
                        con.execute(
                            "INSERT INTO tasks (id,title,body,status,priority,created_at,created_by,"
                            "workspace_kind,assignee) VALUES (?,?,?,?,?,?,?,?,?)",
                            (tid, judul, body, hermes, prio, nowi, "control-center",
                             _ws_kind(req.get("workspace_path")),
                             assignee or None))
                        due = (req.get("due_at") or 0)
                        try:
                            due = int(due)
                        except (TypeError, ValueError):
                            due = 0
                        if due > 0:
                            con.execute(
                                "INSERT INTO task_meta (task_id, due_at, updated_at) VALUES (?,?,?)",
                                (tid, due, nowi))
                        con.execute(
                            "INSERT INTO task_events (task_id, kind, payload, created_at) "
                            "VALUES (?,?,?,?)",
                            (tid, "created", json.dumps({"by": "control-center"}, ensure_ascii=False), nowi))
                        con.commit()
                        self._json({"ok": True, "id": tid, "status": hermes, "action": "create"})
                    elif act == "set":
                        tid = (req.get("id") or "").strip()
                        status = (req.get("status") or "").strip()
                        if not tid or status not in VALID:
                            raise ValueError("id + status wajib (status valid: " + "/".join(VALID) + ")")
                        # 'review' bukan status hermes native -> simpan 'ready' + flag stage
                        hermes = {"backlog": "todo", "ready": "ready", "in_progress": "running",
                                  "blocked": "blocked", "review": "ready", "done": "done"}[status]
                        cur = con.execute("UPDATE tasks SET status=? WHERE id=?", (hermes, tid))
                        if status == "done":
                            con.execute("UPDATE tasks SET completed_at=? WHERE id=?", (nowi, tid))
                        con.execute(
                            "INSERT INTO task_events (task_id, kind, payload, created_at) VALUES (?,?,?,?)",
                            (tid, "status", json.dumps({"to": status, "by": "control-center"}, ensure_ascii=False), nowi))
                        con.commit()
                        self._json({"ok": cur.rowcount > 0, "id": tid, "status": hermes,
                                    "action": "set",
                                    **({} if cur.rowcount > 0 else {"error": "task tak ditemukan"})})
                    elif act == "triage":
                        # DTB: simpan skor triage + lane keputusan per task.
                        # {id, impact, urgency, risk, effort, next_action,
                        #  decision_lane?, override_reason?}
                        tid = (req.get("id") or "").strip()
                        if not tid:
                            raise ValueError("id task wajib")
                        lane_manual = (req.get("decision_lane") or "").strip() or None
                        reason = (req.get("override_reason") or "").strip() or None
                        if lane_manual and lane_manual not in DTB_LANES:
                            raise ValueError("decision_lane tidak valid (" + "/".join(DTB_LANES) + ")")
                        if (lane_manual or reason) and not reason:
                            raise ValueError("override lane manual wajib disertai alasan singkat")
                        # guardrail server-side: NO-ACTION tidak boleh masuk Do Now
                        na = (req.get("next_action") or "").strip()
                        if lane_manual == "do_now" and not na:
                            lane_manual = "delegate"
                            reason = (reason + " · " if reason else "") + "guardrail: tanpa next_action tidak boleh Do Now"
                        con.execute(
                            "CREATE TABLE IF NOT EXISTS dtriage ("
                            " task_id TEXT PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE,"
                            " impact INTEGER, urgency INTEGER, risk INTEGER, effort INTEGER,"
                            " next_action TEXT, decision_lane TEXT, override_reason TEXT,"
                            " updated_at INTEGER)")
                        con.execute(
                            "INSERT INTO dtriage (task_id, impact, urgency, risk, effort, next_action,"
                            " decision_lane, override_reason, updated_at) VALUES (?,?,?,?,?,?,?,?,?)"
                            " ON CONFLICT(task_id) DO UPDATE SET impact=excluded.impact,"
                            " urgency=excluded.urgency, risk=excluded.risk, effort=excluded.effort,"
                            " next_action=excluded.next_action, decision_lane=excluded.decision_lane,"
                            " override_reason=excluded.override_reason, updated_at=excluded.updated_at",
                            (tid, _clamp15(req.get("impact")), _clamp15(req.get("urgency")),
                             _clamp15(req.get("risk")), _clamp15(req.get("effort")),
                             na or None, lane_manual, reason, nowi))
                        # aksi kartu: ubah status/owner sesuai tombol yang dipencet
                        status_map = {"assign": "in_progress", "escalate": "blocked",
                                      "schedule": "in_progress", "delegate": "in_progress", "drop": "backlog"}
                        tombol = (req.get("action_btn") or "").strip()
                        if tombol in status_map:
                            hermes2 = {"in_progress": "running", "blocked": "blocked",
                                       "backlog": "todo"}[status_map[tombol]]
                            con.execute("UPDATE tasks SET status=? WHERE id=?", (hermes2, tid))
                            if tombol == "assign":
                                owner = (req.get("owner") or "").strip()
                                if owner:
                                    con.execute("UPDATE tasks SET assignee=? WHERE id=?", (owner, tid))
                            if tombol == "escalate":
                                # catatan escalation ke event (audit trail + basis usia blocker)
                                payload = json.dumps({"to": "blocked", "by": "control-center",
                                                      "note": "escalate (DTB): P1, blocker>2 jam atau manual"},
                                                     ensure_ascii=False)
                            else:
                                payload = json.dumps({"to": status_map[tombol], "by": "control-center",
                                                      "dtb_btn": tombol,
                                                      "lane": lane_manual or "auto"}, ensure_ascii=False)
                            con.execute(
                                "INSERT INTO task_events (task_id, kind, payload, created_at) VALUES (?,?,?,?)",
                                (tid, "status", payload, nowi))
                        con.commit()
                        self._json({"ok": True, "id": tid, "action": "triage",
                                    "decision_lane": lane_manual,
                                    **({"note": "guardrail NO-ACTION: dipindah ke Delegate"}
                                       if (lane_manual == "delegate" and "guardrail" in (reason or "")) else {})})
                    else:
                        raise ValueError("action tidak dikenal: " + act)
                else:
                    con.close()
                    return self.send_error(404)
                con.close()
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)

        def log_message(self, *a):
            pass

    import socket
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", port), H) as s:
        print(f"http://0.0.0.0:{port}  (Ctrl+C stop)")
        s.serve_forever()


if __name__ == "__main__":
    tugas = baca()
    OUT.write_text(render(tugas), encoding="utf-8")
    print(f"OK {OUT} ({len(tugas)} kartu)")
    if "--serve" in sys.argv:
        serve()
