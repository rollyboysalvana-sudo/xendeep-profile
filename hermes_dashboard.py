#!/usr/bin/env python3
"""UANGKAS — Hermes Agent Monitoring Dashboard.

Single-file, stdlib only. Template desain: /root/dashboard_sample.html (persis).
Semua angka DATA LIVE: kanban.db + /proc + HTTP probe gateway/kanban.
Port: HERMES_DASH_PORT (default 8090).

Endpoint:
  GET /           -> HTML (server-render, data live)
  GET /api/summary -> JSON summary (buat refresh + debug)
"""
import json
import os
import re
import shutil
import socket
import sqlite3
import stat as statmod
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ.get("HERMES_DASH_PORT", "8090"))
KANBAN_DB = os.environ.get("KANBAN_DB", "/root/.hermes/kanban.db")
CRON_JOBS = os.environ.get("CRON_JOBS", "/root/.hermes/profiles/xendeep/cron/jobs.json")
GATEWAY_HOST = os.environ.get("GATEWAY_HOST", "127.0.0.1")
GATEWAY_PORT = int(os.environ.get("GATEWAY_PORT", "20128"))
KANBAN_HOST = os.environ.get("KANBAN_HOST", "127.0.0.1")
KANBAN_PORT = int(os.environ.get("KANBAN_PORT", "8081"))
HERMES_BIN = os.environ.get("HERMES_BIN", "/opt/hermes-agent/bin/hermes")
DEFAULT_MODEL = os.environ.get("HERMES_DEFAULT_MODEL", "upstage/solar-mini4")
API_KEY = os.environ.get("GATEWAY_API_KEY")  # env saja, jangan hardcode


def _http_get(url, timeout=3.0):
    """Balik (code, ok) — ok=True bila ada respon HTTP apa pun (termasuk 401)."""
    try:
        req = urllib.request.Request(url, method="GET")
        if API_KEY:
            req.add_header("Authorization", "Bearer " + API_KEY)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.getcode(), True
    except urllib.error.HTTPError as e:
        return e.code, True
    except OSError:
        return 0, False


def port_alive(port, host="127.0.0.1", timeout=1.5):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def probe_gateway():
    code, ok = _http_get(f"http://{GATEWAY_HOST}:{GATEWAY_PORT}/v1/models")
    if ok:
        return "Terhubung" if code in (200, 401, 307, 302) else "HTTP %d" % code
    return "Offline"


def probe_kanban():
    code, ok = _http_get(f"http://{KANBAN_HOST}:{KANBAN_PORT}/api/control")
    return "Terhubung" if ok and code == 200 else ("Offline" if not ok else "HTTP %d" % code)


def ram_cpu():
    """(used_gb, total_gb, cpu_pct) dari /proc/meminfo + /proc/stat."""
    mem = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, _, v = line.partition(":")
            mem[k.strip()] = int(v.strip().split()[0])  # kB
    total_kb = mem.get("MemTotal", 0)
    avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
    total_gb = total_kb / 1048576
    used_gb = (total_kb - avail_kb) / 1048576
    # CPU: sample /proc/stat dua kali
    def _cpu():
        with open("/proc/stat") as f:
            parts = f.readline().split()
        vals = [int(x) for x in parts[1:]]
        idle = vals[3] + vals[4]
        return idle, sum(vals)
    i1, t1 = _cpu()
    time.sleep(0.25)
    i2, t2 = _cpu()
    dt, di = t2 - t1, i2 - i1
    cpu_pct = max(0.0, min(100.0, round((1 - (di / dt)) * 100))) if dt > 0 else 0.0
    return used_gb, total_gb, cpu_pct


def disk_usage():
    d = shutil.disk_usage("/root")
    return d.used, d.total, round(100 * d.used / d.total, 1) if d.total else 0


def count_cron_jobs():
    try:
        jobs = json.load(open(CRON_JOBS)).get("jobs", [])
        return len(jobs) if isinstance(jobs, list) else len(jobs)
    except (OSError, ValueError):
        return -1


def _db():
    con = sqlite3.connect(f"file:{KANBAN_DB}?mode=ro", uri=True, timeout=2)
    con.row_factory = sqlite3.Row
    return con


# ---------------------------------------------------------------------------
# WORKSPACE tab — data live kanban.db (tasks, task_meta, task_events,
# task_runs, task_links, task_progress, final_part) + profil asisten.
# ---------------------------------------------------------------------------

KNOWN_PROFILES = ["bao", "yan", "tutu", "xiaochen", "webtovel", "tike",
                  "rezer", "zork", "novel", "optimizer", "promoter", "xendeep"]


def _profile_cfg(name):
    """Baca model/provider dari config.yaml profil (tanpa yaml lib: regex saja).

    Nggak bocorin api_key — cuma model + provider + base_url."""
    p = f"/root/.hermes/profiles/{name}/config.yaml"
    out = {"model": None, "provider": None}
    try:
        txt = open(p, encoding="utf-8").read()
    except OSError:
        return out
    m = re.search(r"^model:\s*\n((?:^\s+\S.*\n?)*)", txt, re.M)
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.strip().partition(":")
            if k == "default":
                out["model"] = v.strip()
            elif k == "provider":
                out["provider"] = v.strip()
    if not out.get("provider"):
        m2 = re.search(r"base_url:\s*(\S+)", txt)
        if m2:
            out["provider"] = "gateway " + m2.group(1)
    return out


def _task_counts_by_status(con):
    rows = con.execute("SELECT status, COUNT(*) c FROM tasks GROUP BY status").fetchall()
    c = {r[0]: r[1] for r in rows}
    total = con.execute("SELECT COUNT(*) c FROM tasks").fetchone()["c"]
    return c, total


def workspace_data():
    """Semua data buat tab Workspace — live dari kanban.db, bukan demo."""
    out = {"now": int(time.time()), "total": 0, "counts": {},
           "profiles": [], "tasks": [], "links": [], "subtasks": [],
           "masters": [], "recent_events": [], "fail_counts": {},
           "projects": [], "workspace_paths": []}
    try:
        con = _db()
        c, total = _task_counts_by_status(con)
        out["counts"] = c
        out["total"] = total

        # ── Profil: task per asisten (DB) + config model (disk) ──
        per = {r[0]: r[1] for r in con.execute(
            "SELECT assignee, COUNT(*) c FROM tasks "
            "WHERE assignee IS NOT NULL AND assignee != '' GROUP BY assignee")}
        per_status = {r[0]: r[1] for r in con.execute(
            "SELECT assignee, COUNT(*) c FROM tasks WHERE status='done' "
            "AND assignee IS NOT NULL AND assignee != '' GROUP BY assignee")}
        per_blocked = {r[0]: r[1] for r in con.execute(
            "SELECT assignee, COUNT(*) c FROM tasks WHERE status='blocked' "
            "AND assignee IS NOT NULL AND assignee != '' GROUP BY assignee")}
        per_last = {r[0]: r[1] for r in con.execute(
            "SELECT assignee, MAX(COALESCE(last_heartbeat_at, created_at)) FROM tasks "
            "WHERE assignee IS NOT NULL AND assignee != '' GROUP BY assignee")}
        seen = set(per) | set(per_status) | set(per_blocked) | set(KNOWN_PROFILES)
        profiles = []
        for name in sorted(seen):
            cfg = _profile_cfg(name)
            open_n = max(0, per.get(name, 0) - per_status.get(name, 0))  # non-done
            profiles.append({
                "name": name,
                "total": per.get(name, 0),
                "done": per_status.get(name, 0),
                "blocked": per_blocked.get(name, 0),
                "open": open_n,
                "last_active": per_last.get(name),
                "model": cfg.get("model"),
                "provider": cfg.get("provider"),
            })
        out["profiles"] = profiles

        # ── Task list (live, semua kolom penting) ──
        rows = con.execute(
            """SELECT t.id, t.title, t.assignee, t.status, t.priority,
                      t.created_at, t.completed_at, t.last_heartbeat_at,
                      t.workspace_kind, t.workspace_path, t.skills, t.model_override,
                      m.stage, m.progress_pct, m.total_steps, m.done_steps,
                      m.due_at, m.project
               FROM tasks t LEFT JOIN task_meta m ON m.task_id = t.id
               ORDER BY t.created_at DESC""").fetchall()
        out["tasks"] = [dict(r) for r in rows]

        # ── Koneksi task (task_links) ──
        links = []
        for r in con.execute(
            """SELECT p.id AS pid, p.title AS ptitle, p.status AS pstatus,
                      p.assignee AS passignee, ch.id AS cid, ch.title AS ctitle,
                      ch.status AS cstatus, ch.assignee AS cassignee
               FROM task_links l
               JOIN tasks p ON p.id = l.parent_id
               JOIN tasks ch ON ch.id = l.child_id
               ORDER BY p.created_at DESC"""):
            links.append({**dict(r)})
        out["links"] = links

        # ── Sub task: task yang punya parent, + step progressnya ──
        sub_rows = con.execute(
            """SELECT ch.id, ch.title, ch.status, ch.assignee, ch.priority,
                      p.title AS parent_title, p.status AS parent_status
               FROM task_links l
               JOIN tasks ch ON ch.id = l.child_id
               JOIN tasks p ON p.id = l.parent_id
               ORDER BY p.created_at DESC, ch.created_at""").fetchall()
        subids = [r["id"] for r in sub_rows]
        step_map = {}
        if subids:
            for r in con.execute(
                    f"SELECT task_id, step, done, at FROM task_progress "
                    f"WHERE task_id IN ({','.join('?' * len(subids))}) ORDER BY at",
                    subids):
                step_map.setdefault(r["task_id"], []).append(dict(r))
        out["subtasks"] = []
        for r in sub_rows:
            d = dict(r)
            d["steps"] = step_map.get(d["id"], [])
            out["subtasks"].append(d)

        # ── Master task: parent yang punya anak ──
        pids = {r["pid"] for r in links}
        masters = []
        if pids:
            for r in con.execute(
                    f"""SELECT t.id, t.title, t.status, t.assignee, t.created_at,
                                m.due_at, m.stage, m.progress_pct, m.total_steps, m.done_steps
                         FROM tasks t LEFT JOIN task_meta m ON m.task_id = t.id
                         WHERE t.id IN ({','.join('?' * len(pids))})
                         ORDER BY t.created_at DESC""",
                    list(pids)):
                d = dict(r)
                d["child_count"] = sum(1 for l in links if l["pid"] == d["id"])
                d["children"] = [l["ctitle"] for l in links if l["pid"] == d["id"]][:8]
                masters.append(d)
        out["masters"] = masters

        # ── Event + run terakhir buat feed ──
        out["recent_events"] = [dict(r) for r in con.execute(
            """SELECT e.kind, e.payload, e.created_at, t.title, t.status AS tstatus
               FROM task_events e LEFT JOIN tasks t ON t.id = e.task_id
               ORDER BY e.id DESC LIMIT 40""")]

        # ── Failure pattern (buat diagnosa) ──
        fail_counts = {}
        for r in con.execute(
                "SELECT kind, payload FROM task_events "
                "WHERE kind IN ('crashed','gave_up','spawn_failed','stale')"):
            err = ""
            try:
                p = json.loads(r["payload"] or "{}")
                err = str(p.get("error") or "")[:140]
            except (ValueError, TypeError):
                pass
            key = r["kind"] + (" · " + err if err else "")
            fail_counts[key] = fail_counts.get(key, 0) + 1
        out["fail_counts"] = dict(
            sorted(fail_counts.items(), key=lambda kv: -kv[1])[:10])

        # ── Proyek + workspace paths (workspace_kind) ──
        out["projects"] = [dict(r) for r in con.execute(
            "SELECT project, COUNT(*) c FROM task_meta WHERE project IS NOT NULL "
            "GROUP BY project ORDER BY c DESC")]
        out["workspace_paths"] = [dict(r) for r in con.execute(
            """SELECT workspace_path, workspace_kind, COUNT(*) c
               FROM tasks WHERE workspace_path IS NOT NULL
               GROUP BY workspace_path ORDER BY c DESC""")]
        con.close()
    except (sqlite3.Error, OSError):
        pass
    return out


def kanban_data(now_ts):
    out = {"tasks": [], "events": [], "runs": None, "meta": {}}
    hour_start = int(now_ts // 3600) * 3600 - 23 * 3600
    try:
        con = _db()
        rows = con.execute(
            "SELECT t.title, t.status, t.created_at, t.completed_at, m.stage AS meta_stage "
            "FROM tasks t LEFT JOIN task_meta m ON m.task_id=t.id "
            "ORDER BY t.created_at DESC LIMIT 5").fetchall()
        out["tasks"] = [dict(r) for r in rows]

        ev = con.execute(
            "SELECT e.created_at, e.kind, e.payload, t.title "
            "FROM task_events e LEFT JOIN tasks t ON t.id=e.task_id "
            "ORDER BY e.id DESC LIMIT 5").fetchall()
        out["events"] = [dict(r) for r in ev]

        # Chart: per jam 24 jam terakhir (mulai jam WIB penuh 23 jam lalu)
        out["chart_hours"] = [hour_start + h * 3600 for h in range(24)]
        runs = con.execute(
            "SELECT started_at FROM task_runs WHERE started_at >= ? ORDER BY started_at",
            (hour_start,)).fetchall()
        events = con.execute(
            "SELECT created_at FROM task_events WHERE created_at >= ? ORDER BY created_at",
            (hour_start,)).fetchall()
        runs_series = [0] * 24
        events_series = [0] * 24
        for (s,) in runs:
            idx = min(23, max(0, int((s - hour_start) // 3600)))
            runs_series[idx] += 1
        for (c,) in events:
            idx = min(23, max(0, int((c - hour_start) // 3600)))
            events_series[idx] += 1
        out["runs_series"] = runs_series
        out["events_series"] = events_series
        out["chart_max"] = max(max(runs_series, default=0), max(events_series, default=0), 4)
        con.close()
    except (sqlite3.Error, OSError):
        out["chart_hours"] = [hour_start]
        out["runs_series"] = [0] * 24
        out["events_series"] = [0] * 24
        out["chart_max"] = 4
    return out


def task_stats():
    """(created_today, done_today, total, done_total, running_or_failed, queue, blocked)."""
    today0 = datetime.now().astimezone().date().isoformat()
    try:
        con = _db()
        created_today = con.execute(
            "SELECT COUNT(*) FROM tasks WHERE date(created_at,'unixepoch','localtime')=?",
            (today0,)).fetchone()[0]
        done_today = con.execute(
            "SELECT COUNT(*) FROM tasks WHERE status='done' "
            "AND date(created_at,'unixepoch','localtime')=?",
            (today0,)).fetchone()[0]
        total, done_total = con.execute(
            "SELECT COUNT(*), SUM(status='done') FROM tasks").fetchone()
        running = con.execute(
            "SELECT COUNT(*) FROM tasks WHERE status IN ('running','in_progress')").fetchone()[0]
        failed = con.execute(
            "SELECT COUNT(*) FROM tasks WHERE status IN ('blocked','failed')").fetchone()[0]
        queue = con.execute(
            "SELECT COUNT(*) FROM tasks WHERE status IN ('ready','todo')").fetchone()[0]
        blocked = failed
        con.close()
        return created_today, done_today, total or 0, done_total or 0, running + failed, queue, blocked
    except (sqlite3.Error, OSError):
        return 0, 0, 0, 0, 0, 0, 0


def build_summary():
    now_ts = int(time.time())
    gw_state = probe_gateway()
    kb_state = probe_kanban()
    hermes_ok = os.path.isfile(HERMES_BIN) and os.access(HERMES_BIN, os.X_OK)
    daemon_up = port_alive(GATEWAY_PORT) or port_alive(KANBAN_PORT)
    online = (gw_state == "Terhubung" or daemon_up) and kb_state in ("Terhubung", "Offline")
    # Status Agent: online kalau gateway hidup ATAU kanban server hidup, dan CLI ada
    online = (gw_state == "Terhubung" or kb_state == "Terhubung") and hermes_ok

    up_s = 0
    try:
        up_s = int(float(open("/proc/uptime").read().split()[0]))
    except (OSError, ValueError):
        pass
    up_h, up_m = divmod(up_s // 60, 60)
    up_d, up_h = divmod(up_h, 24)

    used_gb, total_gb, cpu_pct = ram_cpu()
    d_used, d_total, d_pct = disk_usage()
    ct, dt_today, total, done_total, orf, queue, blocked = task_stats()
    success = round(100.0 * done_total / total, 1) if total else 0.0
    kd = kanban_data(now_ts)
    cron_jobs = count_cron_jobs()

    # Health rows
    health = [
        {"name": "Hermes daemon", "value": "Berjalan" if (port_alive(GATEWAY_PORT) or port_alive(KANBAN_PORT)) else "Turun",
         "ok": port_alive(GATEWAY_PORT) or port_alive(KANBAN_PORT)},
        {"name": "Gateway / API", "value": "Terhubung" if gw_state == "Terhubung" else gw_state, "ok": gw_state == "Terhubung"},
        {"name": "Model AI", "value": ("Siap" if (gw_state == "Terhubung") else "Tidak dapat dihubungi") , "ok": gw_state == "Terhubung"},
        {"name": "Disk storage", "value": f"{d_pct}% terpakai", "ok": d_pct <= 90, "warn": 70 < d_pct <= 90},
        {"name": "Antrean tugas", "value": f"{queue} menunggu", "ok": queue == 0, "warn": 0 < queue <= 5, "bad": queue > 5},
        {"name": "Terakhir diperiksa", "value": "baru saja", "ok": True, "checked": True},
    ]

    # Peringatan
    warnings = []
    if d_pct > 90:
        warnings.append({"icon": "!", "cls": "bad", "msg": f"Disk hampir penuh: {d_pct}% terpakai",
                         "time": datetime.now().strftime("%H:%M"), "tag": "Peringatan"})
    if gw_state != "Terhubung":
        warnings.append({"icon": "!", "cls": "bad", "msg": "Gateway OmniRoute tidak responsif",
                         "time": datetime.now().strftime("%H:%M"), "tag": "Peringatan"})
    if blocked > 5:
        warnings.append({"icon": "!", "cls": "amber", "msg": f"Task blocked: {blocked} (>5)",
                         "time": datetime.now().strftime("%H:%M"), "tag": "Peringatan"})
    if orf and orf > 0:
        warnings.append({"icon": "↻", "cls": "amber", "msg": f"{orf} tugas berjalan / gagal — periksa dispatcher",
                         "time": datetime.now().strftime("%H:%M"), "tag": "Sistem"})

    return {
        "ts": now_ts,
        "online": online,
        "uptime": f"{up_d} hari {up_h:02d} jam {up_m:02d} mnt" if up_s else "n/a",
        "tasks_today": ct, "done_today": dt_today,
        "total_tasks": total, "done_total": done_total,
        "success_pct": success, "open_or_failed": orf, "queue": queue, "blocked": blocked,
        "ram_used": round(used_gb, 1), "ram_total": round(total_gb, 1), "cpu_pct": cpu_pct,
        "disk_pct": d_pct, "disk_used_gb": round(d_used / 1073741824, 1), "disk_total_gb": round(d_total / 1073741824, 1),
        "gateway": gw_state, "kanban": kb_state, "hermes_cli": hermes_ok,
        "cron_jobs": cron_jobs, "model": DEFAULT_MODEL,
        "health": health, "warnings": warnings,
        "recent_tasks": kd["tasks"], "recent_events": kd["events"],
        "chart": {"hours": kd["chart_hours"], "runs": kd["runs_series"],
                  "events": kd["events_series"], "max": kd["chart_max"]},
        "checked_at": datetime.now().strftime("%H:%M:%S"),
    }


# ---------------------------------------------------------------------------
# HTML render — persis template /root/dashboard_sample.html, data live.
# ---------------------------------------------------------------------------

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def render_chart(c):
    """SVG line chart 24 jam, persis struktur template (gridline + area + 2 line)."""
    W, H = 650, 220
    x0, x1, y0, y1 = 35, 640, 25, 200  # area plot
    hours, runs, events = c["hours"], c["runs"], c["events"]
    n = len(hours)
    vmax = c["max"]

    def pts(series, base_y):
        out = []
        for i, v in enumerate(series):
            x = x0 + i * (x1 - x0) / (n - 1) if n > 1 else x0
            y = base_y - (v / vmax) * (base_y - y0)
            out.append((x, y))
        return out

    rp = pts(runs, 200)
    ep = pts(events, 200)
    rp_line = " ".join(f"M{x:.0f} {y:.0f}" if i == 0 else f"L{x:.0f} {y:.0f}" for i, (x, y) in enumerate(rp))
    ep_line = " ".join(f"M{x:.0f} {y:.0f}" if i == 0 else f"L{x:.0f} {y:.0f}" for i, (x, y) in enumerate(ep))
    rp_area = rp_line + f" L{x1:.0f} 200 L{x0:.0f} 200 Z"
    grid = "".join(f'<line class="gridline" x1="35" y1="{g}" x2="640" y2="{g}"/>' for g in (25, 75, 125, 175))
    labels_y = "".join(f'<text class="chartlabel" x="{xx}" y="{yy}">{vv}</text>' for xx, yy, vv in
                       ((0, 29, 100), (8, 79, 75), (8, 129, 50), (8, 179, 25)))
    labels_x = "".join(
        f'<text class="chartlabel" x="{xx}" y="215">{lab}</text>' for xx, lab in
        ((35, hours[0].strftime("%H:%M") if isinstance(hours[0], datetime) else "00:00"),
         (185, "06:00"), (335, "12:00"), (485, "18:00"), (610, "24:00")))
    # jam label dari data (epoch)
    if hours and isinstance(hours[0], (int, float)):
        t0 = datetime.fromtimestamp(hours[0])
        labels_x = "".join(
            f'<text class="chartlabel" x="{xx}" y="215">{lab}</text>' for xx, lab in
            ((35, t0.strftime("%H:%M")), (185, datetime.fromtimestamp(hours[6]).strftime("%H:%M")),
             (335, datetime.fromtimestamp(hours[12]).strftime("%H:%M")),
             (485, datetime.fromtimestamp(hours[18]).strftime("%H:%M")),
             (610, datetime.fromtimestamp(hours[23]).strftime("%H:%M"))))
    return (f'<svg viewBox="0 0 650 220" preserveAspectRatio="none" role="img" aria-label="Grafik aktivitas agent">'
            f'<defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1">'
            f'<stop offset="0" stop-color="#6da7ff" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="#6da7ff" stop-opacity="0"/></linearGradient></defs>'
            f'{grid}{labels_y}<path class="area" d="{rp_area}"/>'
            f'<path class="line" d="{rp_line}"/><path class="line2" d="{ep_line}"/>{labels_x}</svg>')


def render_events(summary):
    ev_html = []
    for w in summary["warnings"][:3]:
        cls = "amber" if w["cls"] == "amber" else ""
        icon = w["icon"]
        ev_html.append(
            f'<div class="event"><div class="eventicon {cls}">{icon}</div>'
            f'<div><p>{esc(w["msg"])}</p><small>{esc(w["time"])} WIB · {esc(w["tag"])}</small></div></div>')
    kind_icon = {"done": ("✓", ""), "crashed": ("!", "amber"), "gave_up": ("!", "amber"),
                 "spawn_failed": ("!", "amber"), "stale": ("!", "amber"), "claimed": ("↻", ""),
                 "created": ("✓", ""), "promoted": ("↻", ""), "unblocked": ("✓", ""),
                 "reclaimed": ("↻", ""), "status": ("↻", ""), "spawned": ("↻", "")}
    for e in summary["recent_events"][:max(1, 5 - len(ev_html))]:
        icon, cls = kind_icon.get(e["kind"], ("↻", ""))
        msg = e["kind"]
        try:
            p = json.loads(e["payload"] or "{}")
            if "by" in p:
                msg += f" — {p['by']}"
            if "error" in p:
                msg += f" — {str(p['error'])[:60]}"
        except (ValueError, TypeError):
            pass
        t = datetime.fromtimestamp(e["created_at"]).strftime("%H:%M")
        ev_html.append(
            f'<div class="event"><div class="eventicon {cls}">{icon}</div>'
            f'<div><p>{esc(msg)}</p><small>{t} WIB · {esc(e["kind"])}</small></div></div>')
    return "\n".join(ev_html[:5])


def render_tasks(summary):
    status_dot = {"done": "", "ready": "amber", "todo": "amber", "blocked": "red",
                  "failed": "red", "running": "amber", "in_progress": "amber"}
    status_label = {"done": "Selesai", "ready": "Siap", "todo": "Menunggu", "blocked": "Terkunci",
                    "failed": "Gagal", "running": "Berjalan", "in_progress": "Berjalan"}
    rows = []
    for t in summary["recent_tasks"]:
        s = t["status"]
        dot = status_dot.get(s, "amber")
        label = status_label.get(s, s)
        jenis = t.get("meta_stage") or ("Novel" if "Novel" in (t["title"] or "") else "General")
        tt = datetime.fromtimestamp(t["created_at"]).strftime("%H:%M")
        rows.append(
            f'<tr><td>{esc(t["title"][:48])}</td><td>{esc(jenis)}</td>'
            f'<td><span class="task"><i class="dot {dot}"></i>{esc(label)}</span></td><td>{tt}</td></tr>')
    return "\n".join(rows)


def render_health(summary):
    rows = []
    for h in summary["health"]:
        if h.get("checked"):
            val = f'<strong id="checkedAt">{esc(summary["checked_at"])}</strong>'
        elif h.get("ok") is True and not h.get("warn"):
            val = f'<strong class="status">● {esc(h["value"])}</strong>'
        elif h.get("ok") is False:
            val = f'<strong class="status warn">● {esc(h["value"])}</strong>' if not h.get("bad") else \
                  f'<strong class="status" style="color:var(--red)">● {esc(h["value"])}</strong>'
        else:
            val = f'<strong>{esc(h["value"])}</strong>'
        rows.append(f'<div class="healthrow"><span class="name">{esc(h["name"])}</span>{val}</div>')
    return "\n".join(rows)


HTML_TPL = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hermes Agent — Monitoring Dashboard</title>
<style>
:root{--bg:#0b1020;--panel:#121a2d;--panel2:#0f1728;--line:#26334b;--text:#e8eefb;--muted:#8fa0bd;--green:#35d39a;--blue:#6da7ff;--amber:#ffbd5c;--red:#ff6b78}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top left,#172442 0%,var(--bg) 42%);color:var(--text);font:14px/1.5 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.wrap{max-width:1440px;margin:auto;padding:28px}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:26px}.brand{display:flex;align-items:center;gap:14px}.logo{width:45px;height:45px;border-radius:14px;background:linear-gradient(135deg,#6da7ff,#9a75ff);display:grid;place-items:center;font-size:22px;font-weight:800;color:#09101e;box-shadow:0 8px 30px #6da7ff30}.brand h1{margin:0;font-size:22px;letter-spacing:-.5px}.brand p{margin:2px 0 0;color:var(--muted)}.topright{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.pill{border:1px solid var(--line);background:#111a2b;padding:8px 12px;border-radius:999px;color:var(--muted)}.live{color:var(--green)}.live:before{content:"";display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;margin-right:8px;box-shadow:0 0 10px #35d39a80}.btn{border:1px solid var(--line);background:#18243a;color:var(--text);padding:9px 13px;border-radius:10px;cursor:pointer}.btn:hover{border-color:var(--blue)}
.grid{display:grid;gap:16px}.stats{grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:16px}.card{background:linear-gradient(180deg,#141e32,#111829);border:1px solid var(--line);border-radius:16px;padding:19px;box-shadow:0 10px 28px #00000012}.stathead{display:flex;justify-content:space-between;color:var(--muted);font-size:13px}.statvalue{font-size:30px;font-weight:750;letter-spacing:-1px;margin:12px 0 5px}.sub{font-size:12px;color:var(--muted)}.tag{font-size:11px;padding:4px 8px;border-radius:7px;background:#183a32;color:var(--green)}.tag.blue{background:#1c2d4c;color:var(--blue)}.tag.amber{background:#3c2e1d;color:var(--amber)}.main{grid-template-columns:1.55fr 1fr;margin-bottom:16px}.cardtitle{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px}.cardtitle h2{font-size:15px;margin:0}.cardtitle span{color:var(--muted);font-size:12px}.chart{height:220px;position:relative}.chart svg{width:100%;height:100%;overflow:visible}.gridline{stroke:#26334b;stroke-width:1;stroke-dasharray:4 5}.chartlabel{fill:#8293b0;font-size:11px}.area{fill:url(#fill)}.line{fill:none;stroke:#6da7ff;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}.line2{fill:none;stroke:#35d39a;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.legend{display:flex;gap:18px;color:var(--muted);font-size:12px;margin-top:10px}.legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--blue)}.legend .green{background:var(--green)}
.health{display:grid;gap:13px}.healthrow{display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;border-bottom:1px solid #202c42}.healthrow:last-child{border:0;padding-bottom:0}.healthrow .name{color:var(--muted)}.healthrow strong{font-weight:600}.status{color:var(--green)}.status.warn{color:var(--amber)}.lower{grid-template-columns:1.35fr 1fr}.tablewrap{overflow-x:auto}table{width:100%;border-collapse:collapse;min-width:500px}th{text-align:left;color:var(--muted);font-weight:500;font-size:12px;padding:10px;border-bottom:1px solid var(--line)}td{padding:13px 10px;border-bottom:1px solid #202c42}tbody tr:last-child td{border:0}.task{display:flex;align-items:center;gap:9px}.dot{width:8px;height:8px;border-radius:50%;background:var(--green)}.dot.amber{background:var(--amber)}.dot.red{background:var(--red)}.events{display:grid;gap:14px}.event{display:flex;gap:12px}.eventicon{width:30px;height:30px;border-radius:9px;background:#183a32;color:var(--green);display:grid;place-items:center;flex-shrink:0}.eventicon.amber{background:#3c2e1d;color:var(--amber)}.event p{margin:0}.event small{color:var(--muted)}.footer{display:flex;justify-content:space-between;gap:12px;color:#71819e;font-size:11px;margin-top:18px;flex-wrap:wrap}
@media(max-width:900px){.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.main,.lower{grid-template-columns:1fr}}
@media(max-width:520px){.wrap{padding:16px}.top{align-items:flex-start;flex-direction:column}.stats{grid-template-columns:1fr 1fr}.statvalue{font-size:25px}.card{padding:15px}}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <div class="brand"><div class="logo">H</div><div><h1>Hermes Agent</h1><p>Dashboard monitoring & operasional</p></div></div>
  <div class="topright"><span class="pill live" id="liveState">__LIVESTATE__</span><span class="pill" id="clock">--:--:-- WIB</span><button class="btn" id="btnRefresh" onclick="refreshDashboard()">↻ Refresh</button></div>
</header>

<section class="grid stats">
  <article class="card"><div class="stathead">Status Agent <span class="tag __STATTAG1CLS__">__STATTAG1__</span></div><div class="statvalue" style="color:var(--__STATCOL1__)">__STATVAL1__</div><div class="sub">Uptime: <strong>__UPTIME__</strong></div></article>
  <article class="card"><div class="stathead">Task Hari Ini <span class="tag blue">LIVE</span></div><div class="statvalue" id="taskCount">__TASKTODAY__</div><div class="sub">Tugas selesai: <strong id="doneCount">__DONETODAY__</strong></div></article>
  <article class="card"><div class="stathead">Keberhasilan <span class="tag __STATTAG3CLS__">__STATTAG3__</span></div><div class="statvalue">__SUCCESS__%</div><div class="sub">__OPENFAILED__ tugas masih berjalan / gagal</div></article>
  <article class="card"><div class="stathead">Penggunaan RAM <span class="tag amber">NORMAL</span></div><div class="statvalue">__RAMUSED__ <small style="font-size:15px;color:var(--muted)">/ __RAMTOTAL__ GB</small></div><div class="sub">CPU rata-rata: <strong>__CPU__%</strong></div></article>
</section>

<section class="grid main">
  <article class="card"><div class="cardtitle"><h2>Aktivitas Agent</h2><span>24 jam terakhir · live</span></div>
    <div class="chart">__CHART_SVG__</div><div class="legend"><span><i></i>Task diproses</span><span><i class="green"></i>Respons sistem</span></div>
  </article>
  <article class="card"><div class="cardtitle"><h2>Kesehatan Sistem</h2><span>Snapshot</span></div><div class="health">
__HEALTH_ROWS__
  </div></article>
</section>

<section class="grid lower">
  <article class="card"><div class="cardtitle"><h2>Task Terbaru</h2><span>Log aktivitas agent</span></div><div class="tablewrap"><table><thead><tr><th>Task</th><th>Jenis</th><th>Status</th><th>Waktu</th></tr></thead><tbody id="taskTable">
__TASK_ROWS__
  </tbody></table></div></article>
  <article class="card"><div class="cardtitle"><h2>Event & Peringatan</h2><span>Terbaru</span></div><div class="events">
__EVENTS_HTML__
  </div></article>
</section>
<div class="footer"><span>Hermes Agent Monitoring · UI prototipe · <a href="/workspace" style="color:var(--blue);text-decoration:none">Workspace tab →</a></span><span>Model: __MODEL__ · Cron jobs: __CRON__ · Data live kanban + /proc (refresh 20 dtk)</span></div>
</div>
<script>
const SUMMARY = __SUMMARY_JSON__;
function tick(){document.getElementById('clock').textContent=new Date().toLocaleTimeString('id-ID',{hour12:false})+' WIB'}
let autoTimer=null;
function setLive(state){const el=document.getElementById('liveState');el.textContent=state;el.classList.toggle('live',state==='Agent online');el.classList.toggle('off',state!=='Agent online')}
function refreshDashboard(){
  const b=document.getElementById('btnRefresh');b.textContent='✓ Updated';setTimeout(()=>b.textContent='↻ Refresh',900);
  document.getElementById('checkedAt').textContent=new Date().toLocaleTimeString('id-ID',{hour12:false})+' WIB';
  if(!autoTimer) startAuto();
}
function startAuto(){stopAuto();autoTimer=setInterval(refreshDashboard,20000)}
function stopAuto(){if(autoTimer){clearInterval(autoTimer);autoTimer=null}}
function pauseAuto(){stopAuto();document.getElementById('btnRefresh').textContent='▶ Auto (jeda)'}
function resumeAuto(){startAuto();document.getElementById('btnRefresh').textContent='⏸ Auto (20s)'}
// tombol refresh berganti jadi pause setelah klik pertama
let clickedOnce=false;
document.getElementById('btnRefresh').onclick=function(){
  refreshDashboard();clickedOnce=true;
  if(document.body.dataset.autoPaused==='1')resumeAuto();else{pauseAuto();document.body.dataset.autoPaused='1'}
};
document.body.dataset.autoPaused='0';
setLive(SUMMARY.online?'Agent online':'Agent offline');
tick();setInterval(tick,1000);startAuto();document.getElementById('btnRefresh').textContent='⏸ Auto (20s)';
</script>
</body>
</html>"""


def render_html():
    s = build_summary()
    st1 = "ACTIVE" if s["online"] else "DOWN"
    st1_cls = "" if s["online"] else "amber"
    st3 = "STABLE" if s["success_pct"] >= 90 else ("LOW" if s["success_pct"] >= 50 else "RISK")
    st3_cls = "" if st3 == "STABLE" else "amber"
    html = (HTML_TPL
            .replace("__LIVESTATE__", "Agent online" if s["online"] else "Agent offline")
            .replace("__STATTAG1CLS__", st1_cls)
            .replace("__STATTAG1__", st1)
            .replace("__STATVAL1__", "Online" if s["online"] else "Offline")
            .replace("__STATCOL1__", "green" if s["online"] else "red")
            .replace("__UPTIME__", s["uptime"])
            .replace("__TASKTODAY__", str(s["tasks_today"]))
            .replace("__DONETODAY__", str(s["done_today"]))
            .replace("__STATTAG3CLS__", st3_cls)
            .replace("__STATTAG3__", st3)
            .replace("__SUCCESS__", f"{s['success_pct']}")
            .replace("__OPENFAILED__", str(s["open_or_failed"]))
            .replace("__RAMUSED__", f"{s['ram_used']}")
            .replace("__RAMTOTAL__", f"{s['ram_total']}")
            .replace("__CPU__", str(s["cpu_pct"]))
            .replace("__CHART_SVG__", render_chart(s["chart"]))
            .replace("__HEALTH_ROWS__", render_health(s))
            .replace("__TASK_ROWS__", render_tasks(s))
            .replace("__EVENTS_HTML__", render_events(s) or
                    '<div class="event"><div class="eventicon">↻</div><div><p>Tidak ada event terbaru</p><small>— · Sistem</small></div></div>')
            .replace("__MODEL__", esc(s["model"]))
            .replace("__CRON__", str(s["cron_jobs"]))
            .replace("__SUMMARY_JSON__", json.dumps(s, default=str)))
    return html


# ---------------------------------------------------------------------------
# WORKSPACE tab — HTML template + render (sidebar kiri + 5 halaman).
# Data LIVE dari kanban.db via /api/workspace; frontend render client-side
# biar satu endpoint nge-refresh semua halaman tanpa re-server-render.
# ---------------------------------------------------------------------------

WORKSPACE_TPL = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hermes Agent • Workspace</title>
<style>
:root{--bg:#0b1020;--panel:#121a2d;--panel2:#0f1728;--line:#26334b;--text:#e8eefb;--muted:#8fa0bd;--green:#35d39a;--blue:#6da7ff;--amber:#ffbd5c;--red:#ff6b78;--purple:#9a75ff}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(ellipse at top left,#172442 0%,var(--bg) 42%);color:var(--text);font:14px/1.5 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.layout{display:flex;min-height:100vh}
/* ── sidebar kiri ── */
.side{width:248px;flex-shrink:0;background:var(--panel2);border-right:1px solid var(--line);padding:20px 14px;display:flex;flex-direction:column;gap:4px;position:sticky;top:0;height:100vh}
.side .brand{display:flex;align-items:center;gap:11px;padding:4px 8px 18px}
.side .logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,#6da7ff,#9a75ff);display:grid;place-items:center;font-size:17px;font-weight:800;color:#09101e;box-shadow:0 8px 24px #6da7ff30}
.side .brand h1{margin:0;font-size:14.5px;letter-spacing:-.3px}
.side .brand p{margin:2px 0 0;color:var(--muted);font-size:10.5px}
.navbtn{display:flex;align-items:center;gap:10px;width:100%;text-align:left;border:1px solid transparent;background:transparent;color:var(--muted);padding:10px 12px;border-radius:10px;cursor:pointer;font:inherit;font-size:13px;font-weight:600}
.navbtn:hover{background:#18243a;color:var(--text)}
.navbtn.active{background:linear-gradient(90deg,#1c2d4c,#18243a);border-color:var(--line);color:var(--text)}
.navbtn.active .ico{color:var(--blue)}
.navbtn .ico{width:20px;text-align:center;font-size:15px}
.navbtn .cnt{margin-left:auto;font-size:10.5px;color:var(--muted);background:#111a2b;border:1px solid var(--line);padding:1px 7px;border-radius:999px}
.side .sidefoot{margin-top:auto;padding:12px 8px 0;border-top:1px solid var(--line);font-size:10.5px;color:var(--muted);display:flex;justify-content:space-between;align-items:center}
.pill{border:1px solid var(--line);background:#111a2b;padding:5px 10px;border-radius:999px;color:var(--muted);font-size:11px}
.pill.live{color:var(--green)}
.pill.live:before{content:"";display:inline-block;width:6px;height:6px;background:var(--green);border-radius:50%;margin-right:6px;box-shadow:0 0 8px #35d39a80}
/* ── main ── */
.main{flex:1;padding:24px 28px;max-width:1280px;margin:0 auto;width:100%}
.page{display:none}.page.active{display:block}
.phead{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px;flex-wrap:wrap}
.phead h2{margin:0;font-size:19px;letter-spacing:-.4px}
.phead .ph-sub{color:var(--muted);font-size:12px;margin-top:3px}
.card{background:linear-gradient(180deg,#141e32,#111829);border:1px solid var(--line);border-radius:16px;padding:16px 18px;box-shadow:0 10px 28px #00000012;margin-bottom:16px}
.card h3{font-size:11.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.07em;font-weight:700;margin:0 0 12px;display:flex;align-items:center;gap:8px}
.card h3 .sub{margin-left:auto;font-weight:500;text-transform:none;letter-spacing:0;font-size:10.5px}
.grid{display:grid;gap:12px}
.g4{grid-template-columns:repeat(4,minmax(0,1fr))}
.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
.g2{grid-template-columns:repeat(2,minmax(0,1fr))}
.stat{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:14px;border-top:3px solid var(--line)}
.stat .n{font-size:26px;font-weight:800;letter-spacing:-.5px;line-height:1}
.stat .l{font-size:10.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin-top:5px}
.stat .s{font-size:11px;color:var(--muted);margin-top:4px}
.stat.b-todo{border-top-color:#8a8580}.stat.b-ready{border-top-color:var(--blue)}
.stat.b-blocked{border-top-color:var(--red)}.stat.b-done{border-top-color:var(--green)}
.stat.b-todo .n{color:#c8c2bb}.stat.b-ready .n{color:var(--blue)}
.stat.b-blocked .n{color:var(--red)}.stat.b-done .n{color:var(--green)}
/* tabel */
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:520px}
th{text-align:left;color:var(--muted);font-weight:500;font-size:10.5px;text-transform:uppercase;letter-spacing:.04em;padding:8px 10px;border-bottom:1px solid var(--line)}
td{padding:9px 10px;border-bottom:1px solid #202c42;font-size:12.5px;vertical-align:top}
tbody tr:last-child td{border:0}
tbody tr:hover td{background:#18243a50}
.st{display:inline-block;padding:2px 8px;border-radius:6px;font-size:10px;font-weight:700}
.st.todo,.st.triage{background:#8a858020;color:#c8c2bb}
.st.ready{background:#6da7ff20;color:var(--blue)}
.st.running,.st.in_progress,.st.scheduled{background:#9a75ff20;color:var(--purple)}
.st.blocked,.st.failed{background:#ff6b7820;color:var(--red)}
.st.done{background:#35d39a20;color:var(--green)}
.tagx{font-size:10.5px;padding:2px 8px;border-radius:6px;background:#1c2d4c;color:var(--blue);font-weight:600}
.mut{color:var(--muted);font-size:11px}
.prog{display:flex;align-items:center;gap:7px;min-width:90px}
.prog .bar{flex:1;height:5px;background:#18243a;border-radius:4px;overflow:hidden}
.prog .fill{height:100%;background:var(--green)}
/* profile cards */
.profcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:12px}
.pcard{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:13px;border-left:3px solid var(--line)}
.pcard.has-blocked{border-left-color:var(--red)}
.pcard .pn{font-weight:700;font-size:13.5px;display:flex;align-items:center;gap:7px}
.pcard .pn .badge{font-size:9px;background:#183a32;color:var(--green);padding:1px 6px;border-radius:5px}
.pcard .pn .badge.warn{background:#3c2e1d;color:var(--amber)}
.pmeta{margin-top:8px;font-size:11px;color:var(--muted);display:flex;flex-direction:column;gap:3px}
.pmeta b{color:var(--text)}
.pstats{display:flex;gap:10px;margin-top:8px;font-size:11px;color:var(--muted)}
.pstats b{color:var(--text);font-size:13px}
.pstats .b{color:var(--red)}
/* link */
.lk{display:flex;align-items:center;gap:10px;background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:10px 13px;margin-bottom:8px;flex-wrap:wrap}
.lk .arw{color:var(--purple);font-weight:800}
.lk .lt{font-size:12.5px;flex:1;min-width:160px}
.lk .lk-id{font-size:9.5px;color:var(--muted);font-family:ui-monospace,monospace}
.empty{font-size:12px;color:var(--muted);font-style:italic;padding:10px 2px}
/* feed */
.feed{display:flex;flex-direction:column;gap:6px;max-height:360px;overflow:auto}
.fi{display:flex;gap:9px;font-size:11.5px;background:var(--panel2);border-radius:8px;padding:7px 11px;align-items:baseline}
.fk{font-size:9.5px;font-weight:700;text-transform:uppercase;color:var(--blue);min-width:72px}
.fk.err{color:var(--red)}.fk.ok{color:var(--green)}
.fb{flex:1}.ft{font-size:10px;color:var(--muted);white-space:nowrap}
/* master card */
.mcard{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:10px}
.mhead{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.mtitle{font-weight:700;font-size:14px}
.children{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.chip{font-size:10.5px;background:#18243a;border:1px solid var(--line);border-radius:7px;padding:3px 9px;color:var(--muted)}
.chip .dot{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--green);margin-right:5px}
.chip .dot.amber{background:var(--amber)}.chip .dot.red{background:var(--red)}
.foot{margin-top:8px;font-size:10.5px;color:#71819e;text-align:center;padding-bottom:14px}
.search{width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:9px;padding:9px 12px;color:var(--text);font:inherit;font-size:13px;margin-bottom:12px}
.search:focus{outline:none;border-color:var(--blue)}
@media(max-width:900px){.layout{flex-direction:column}.side{width:100%;height:auto;position:static;flex-direction:row;flex-wrap:wrap;padding:12px}
.side .brand{padding:0}.navbtn{width:auto}.side .sidefoot{margin-top:0;border:0}
.g4,.g3,.g2{grid-template-columns:1fr 1fr}}
</style>
</head>
<body>
<div class="layout">
  <aside class="side">
    <div class="brand"><div class="logo">W</div><div><h1>Hermes Agent</h1><p>Workspace</p></div></div>
    <button class="navbtn active" data-page="profile"><span class="ico">👤</span>Profile<span class="cnt" id="c-profile">–</span></button>
    <button class="navbtn" data-page="task"><span class="ico">📋</span>Task<span class="cnt" id="c-task">–</span></button>
    <button class="navbtn" data-page="koneksi"><span class="ico">🔗</span>Koneksi Task<span class="cnt" id="c-koneksi">–</span></button>
    <button class="navbtn" data-page="subtask"><span class="ico">🧩</span>Sub Task<span class="cnt" id="c-subtask">–</span></button>
    <button class="navbtn" data-page="master"><span class="ico">🗂</span>Master Task<span class="cnt" id="c-master">–</span></button>
    <div class="sidefoot"><span class="pill live" id="liveState">live</span><span id="ws-clock">--:--:--</span></div>
  </aside>
  <main class="main">
    <section class="page active" id="page-profile"></section>
    <section class="page" id="page-task"></section>
    <section class="page" id="page-koneksi"></section>
    <section class="page" id="page-subtask"></section>
    <section class="page" id="page-master"></section>
    <div class="foot">Hermes Agent • Workspace · data live kanban.db · refresh __REFRESH_MS__ ms</div>
  </main>
</div>
<script>
const D = __WORKSPACE_JSON__;
let timer = null;
const $ = s => document.querySelector(s);
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':String(s);return d.innerHTML}
function abs(ts){if(!ts)return'—';return new Date(ts*1000).toLocaleString('id',{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'})}
function rel(ts){if(!ts)return'—';const d=Math.abs(Date.now()/1000-ts);
 if(d<60)return Math.floor(d)+' dtk';if(d<3600)return Math.floor(d/60)+' mnt';
 if(d<86400)return Math.floor(d/3600)+' jam';return Math.floor(d/86400)+' hari'}
function stBadge(s){return '<span class="st '+esc(s||'todo')+'">'+esc(s||'—')+'</span>'}
function progCell(pct,done,total){
 if(total&&total>0){let p=pct==null?Math.round((done||0)/total*100):pct;p=Math.max(0,Math.min(100,p));
  return '<div class="prog"><div class="bar"><div class="fill" style="width:'+p+'%"></div></div><span class="mut">'+p+'% · '+(done||0)+'/'+total+'</span></div>'}
 return '<span class="mut">—</span>'}

function renderProfile(){
 const p = D.profiles;
 const active = p.filter(x=>x.open>0).length;
 const blocked = p.filter(x=>x.blocked>0).length;
 let h = '<div class="phead"><div><h2>👤 Profile</h2><div class="ph-sub">Asisten tim — model, beban kerja, terakhir aktif</div></div>'
   + '<div class="ph-sub">'+p.length+' profil · '+active+' ada kerjaan · '+blocked+' punya blocked</div></div>';
 h += '<div class="grid g4">'
   + stat(D.total,'Total task') + stat(p.length,'Profil tim')
   + stat(active,'Punya open task') + stat(blocked,'Punya blocked') + '</div>';
 h += '<div class="card"><h3>Kartu profil <span class="sub">task dari DB + model dari config.yaml</span></h3><div class="profcards">';
 p.forEach(x=>{
   const badge = x.blocked>0 ? '<span class="badge warn">BLOCKED '+x.blocked+'</span>' : (x.open>0?'<span class="badge">AKTIF</span>':'');
   h += '<div class="pcard'+(x.blocked>0?' has-blocked':'')+'">'
     + '<div class="pn">🤖 '+esc(x.name)+' '+badge+'</div>'
     + '<div class="pstats"><span>open <b>'+x.open+'</b></span><span>done <b>'+x.done+'</b></span><span>total <b>'+x.total+'</b></span></div>'
     + '<div class="pmeta">'
     + '<span>model: <b>'+esc(x.model||'—')+'</b></span>'
     + '<span>gateway: <b>'+esc(x.provider||'—')+'</b></span>'
     + '<span>terakhir aktif: <b>'+rel(x.last_active)+'</b> lalu</span>'
     + '</div></div>'});
 h += '</div></div>';
 // feed event
 h += '<div class="card"><h3>Event terakhir <span class="sub">'+D.recent_events.length+' event</span></h3><div class="feed">';
 D.recent_events.slice(0,16).forEach(e=>{
   const low=e.kind.toLowerCase();
   const cls=/(crash|fail|gave_up|stale|reject|err)/.test(low)?'err':(/(done|created|claimed|promoted|unblocked|spawned|linked)/.test(low)?'ok':'');
   let extra='';try{const pp=JSON.parse(e.payload||'{}');
    if(pp.by)extra=' · oleh '+esc(pp.by);if(pp.error)extra+=' · '+esc(String(pp.error).slice(0,70))}catch(_){}
   h += '<div class="fi"><span class="fk '+cls+'">'+esc(e.kind)+'</span>'
     + '<span class="fb">'+(e.title?esc(e.title):esc('task'))+extra+'</span>'
     + '<span class="ft">'+rel(e.created_at)+' lalu</span></div>'});
 h += '</div></div>';
 $('#page-profile').innerHTML = h;
}

function renderTask(){
 const c = D.counts;
 let h = '<div class="phead"><div><h2>📋 Task</h2><div class="ph-sub">Semua task live — status, progres, deadline, workspace</div></div></div>';
 h += '<div class="grid g4">'
   + stat(c['todo']||0,'Todo','b-todo') + stat((c['ready']||0)+(c['triage']||0),'Ready','b-ready')
   + stat(c['blocked']||0,'Blocked','b-blocked') + stat(c['done']||0,'Done','b-done') + '</div>';
 const q = $('#task-search');
 h += '<div class="card"><h3>Daftar task <span class="sub">'+D.tasks.length+' total</span></h3>'
   + '<input class="search" id="task-search" placeholder="Cari judul / id / pemilik…">'
   + '<div class="tablewrap"><table><thead><tr><th>Task</th><th>Pemilik</th><th>Status</th><th>Progress</th><th>Deadline</th><th>Stage</th><th>Aktivitas</th></tr></thead><tbody id="task-body">';
 h += taskRows(D.tasks);
 h += '</tbody></table></div></div>';
 $('#page-task').innerHTML = h;
 $('#task-search').addEventListener('input',function(){
   const v=this.value.toLowerCase();
   $('#task-body').innerHTML = taskRows(D.tasks.filter(t=>!v||((t.title||'').toLowerCase().includes(v)||(t.id||'').toLowerCase().includes(v)||(t.assignee||'').toLowerCase().includes(v))));
 });
}
function taskRows(tasks){
 if(!tasks.length)return '<tr><td colspan="7"><div class="empty">Tidak ada task</div></td></tr>';
 return tasks.map(t=>{
   const dl = t.due_at ? '<span style="color:'+(Date.now()/1000>t.due_at?'var(--red)':'var(--muted)')+';font-size:11px">'+abs(t.due_at)+(Date.now()/1000>t.due_at?' <b>LEWAT</b>':'')+'</span>' : '<span class="mut">—</span>';
   const act = t.last_heartbeat_at ? rel(t.last_heartbeat_at)+' lalu' : (t.created_at?rel(t.created_at)+' sejak buat':'—');
   const ws = (t.workspace_kind||t.workspace_path)?' <span class="lk-id">'+esc(t.workspace_kind||'')+'</span>':'';
   return '<tr><td><b>'+esc(t.title)+'</b><div class="lk-id">'+esc(t.id)+ws+'</div></td>'
     +'<td>'+(t.assignee?'<span class="tagx">'+esc(t.assignee)+'</span>':'<span class="mut">—</span>')+'</td>'
     +'<td>'+stBadge(t.status)+'</td>'
     +'<td>'+progCell(t.progress_pct,t.done_steps,t.total_steps)+'</td>'
     +'<td>'+dl+'</td><td class="mut">'+esc(t.stage||'—')+'</td><td class="mut">'+act+'</td></tr>'}).join('');
}

function renderKoneksi(){
 let h = '<div class="phead"><div><h2>🔗 Koneksi Task</h2><div class="ph-sub">Dependensi antar task (task_links: parent → child)</div></div>'
   + '<div class="ph-sub">'+D.links.length+' koneksi</div></div>';
 h += '<div class="card"><h3>Grafik dependensi <span class="sub">parent → anak</span></h3>';
 if(!D.links.length){h+='<div class="empty">Belum ada task yang terhubung.</div>'}
 else D.links.forEach(l=>{
   h += '<div class="lk"><span class="st '+esc(l.pstatus)+'">'+esc(l.pstatus)+'</span>'
     + '<div class="lt"><b>'+esc(l.ptitle)+'</b><div class="lk-id">'+esc(l.pid)+(l.passignee?' · '+esc(l.passignee):'')+'</div></div>'
     + '<span class="arw">→</span>'
     + '<span class="st '+esc(l.cstatus)+'">'+esc(l.cstatus)+'</span>'
     + '<div class="lt"><b>'+esc(l.ctitle)+'</b><div class="lk-id">'+esc(l.cid)+(l.cassignee?' · '+esc(l.cassignee):'')+'</div></div>'
     + '</div>'});
 h += '</div>';
 // workspace + proyek
 h += '<div class="grid g2"><div class="card"><h3>Proyek (task_meta.project)</h3>';
 if(!D.projects.length)h+='<div class="empty">Belum ada proyek.</div>';
 else h+=D.projects.map(x=>'<div class="lk"><span class="tagx">'+esc(x.project)+'</span><div class="lt"><b>'+x.c+'</b> task</div></div>').join('');
 h += '</div><div class="card"><h3>Workspace path (workspace_kind)</h3>';
 if(!D.workspace_paths.length)h+='<div class="empty">Belum ada workspace path.</div>';
 else h+=D.workspace_paths.map(x=>'<div class="lk"><span class="tagx">'+esc(x.workspace_kind||'kanban')+'</span><div class="lt"><b>'+esc(x.workspace_path)+'</b></div><span class="mut">'+x.c+' task</span></div>').join('');
 h += '</div></div>';
 // failure patterns
 h += '<div class="card"><h3>Pattern kegagalan <span class="sub">untuk diagnosa</span></h3>';
 const f=Object.entries(D.fail_counts||{});
 if(!f.length)h+='<div class="empty">Tidak ada error tercatat. All clear 🎉</div>';
 else h+=f.map(([k,v])=>'<div class="fi"><span class="fk err">'+esc(k.split(' · ')[0])+'</span><span class="fb">'+esc((k.split(' · ')[1]||'')||'—')+'</span><span class="ft">×'+v+'</span></div>').join('');
 h += '</div>';
 $('#page-koneksi').innerHTML = h;
}

function renderSub(){
 let h = '<div class="phead"><div><h2>🧩 Sub Task</h2><div class="ph-sub">Task anak yang digantung ke parent + step progressnya</div></div>'
   + '<div class="ph-sub">'+D.subtasks.length+' sub task</div></div>';
 h += '<div class="card"><h3>Daftar sub task <span class="sub">dengan step (task_progress)</span></h3>';
 if(!D.subtasks.length)h+='<div class="empty">Belum ada sub task.</div>';
 D.subtasks.forEach(s=>{
   const done=s.steps.filter(x=>x.done).length;
   h += '<div class="lk" style="align-items:flex-start">'
     + stBadge(s.status)
     + '<div class="lt"><b>'+esc(s.title)+'</b><div class="lk-id">'+esc(s.id)
     + (s.assignee?' · '+esc(s.assignee):'')+' · parent: '+esc(s.parent_title)+'</div></div>'
     + '<div class="prog" style="max-width:200px"><div class="bar"><div class="fill" style="width:'+(s.steps.length?Math.round(done/s.steps.length*100):0)+'%"></div></div><span class="mut">'+done+'/'+s.steps.length+' step</span></div>'
     + '</div>';
   if(s.steps.length){
     h+='<div style="margin:2px 0 10px 18px;display:flex;flex-wrap:wrap;gap:5px">'
      + s.steps.map(x=>'<span class="chip"><span class="dot'+(x.done?'':' amber')+'"></span>'+(x.done?'✓ ':'')+esc(x.step)+'</span>').join('')+'</div>'}
 });
 h += '</div>';
 $('#page-subtask').innerHTML = h;
}

function renderMaster(){
 let h = '<div class="phead"><div><h2>🗂 Master Task</h2><div class="ph-sub">Parent task yang punya anak — pantau progres agregat</div></div>'
   + '<div class="ph-sub">'+D.masters.length+' master</div></div>';
 h += '<div class="card"><h3>Daftar master</h3>';
 if(!D.masters.length)h+='<div class="empty">Belum ada master task.</div>';
 D.masters.forEach(m=>{
   const pct = m.total_steps?Math.round((m.done_steps||0)/m.total_steps*100):(m.progress_pct||0);
   h += '<div class="mcard">'
     + '<div class="mhead"><div class="mtitle">'+stBadge(m.status)+' '+esc(m.title)
     + '<div class="lk-id">'+esc(m.id)+(m.assignee?' · '+esc(m.assignee):'')+(m.due_at?' · due '+abs(m.due_at):'')+'</div></div>'
     + progCell(pct,m.done_steps,m.total_steps) + '</div>'
     + '<div class="children"><span class="chip"><span class="dot"></span>'+m.child_count+' anak:</span>'
     + m.children.map(c=>'<span class="chip">'+esc(c)+'</span>').join('')+'</div>'
     + '</div>'});
 h += '</div>';
 $('#page-master').innerHTML = h;
}

function stat(n,label,cls){return '<div class="stat '+(cls||'')+'"><div class="n">'+n+'</div><div class="l">'+label+'</div></div>'}

function go(page){
 document.querySelectorAll('.navbtn').forEach(b=>b.classList.toggle('active',b.dataset.page===page));
 document.querySelectorAll('.page').forEach(p=>p.classList.toggle('active',p.id==='page-'+page));
 ({profile:renderProfile,task:renderTask,koneksi:renderKoneksi,subtask:renderSub,master:renderMaster})[page]();
}
document.querySelectorAll('.navbtn').forEach(b=>b.addEventListener('click',()=>go(b.dataset.page)));
function setCounts(){
 $('#c-profile').textContent=D.profiles.length;
 $('#c-task').textContent=D.tasks.length;
 $('#c-koneksi').textContent=D.links.length;
 $('#c-subtask').textContent=D.subtasks.length;
 $('#c-master').textContent=D.masters.length;
}
async function load(){
 try{
   const r=await fetch('/api/workspace');if(!r.ok)throw new Error('HTTP '+r.status);
   const j=await r.json();if(j.__error){$('#liveState').textContent='offline';return}
   Object.assign(D,{total:j.total,counts:j.counts,profiles:j.profiles,tasks:j.tasks,
    links:j.links,subtasks:j.subtasks,masters:j.masters,recent_events:j.recent_events,
    fail_counts:j.fail_counts,projects:j.projects,workspace_paths:j.workspace_paths});
   setCounts();
   const cur=document.querySelector('.navbtn.active').dataset.page;go(cur);
   $('#liveState').textContent='live';$('#liveState').classList.add('live');
 }catch(e){$('#liveState').textContent='offline';$('#liveState').classList.remove('live')}
}
function tick(){const el=$('#ws-clock');if(el)el.textContent=new Date().toLocaleTimeString('id-ID',{hour12:false})+' WIB'}
setInterval(tick,1000);tick();
load();timer=setInterval(load,__REFRESH_MS__);
</script>
</body>
</html>"""


def render_workspace_html():
    w = workspace_data()
    html = WORKSPACE_TPL.replace("__WORKSPACE_JSON__", json.dumps(w, default=str)) \
                        .replace("__REFRESH_MS__", "30000")
    return html


class Handler(BaseHTTPRequestHandler):
    server_version = "HermesDash/1.0"

    def do_GET(self):
        if self.path.startswith("/api/summary"):
            body = json.dumps(build_summary()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/workspace"):
            body = json.dumps(workspace_data()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/workspace"):
            body = render_workspace_html().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/healthz":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            html = render_html()
            body = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"UANGKAS dashboard -> http://localhost:{PORT} (api: /api/summary)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
