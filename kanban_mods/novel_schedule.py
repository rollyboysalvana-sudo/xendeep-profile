"""novel_schedule.py — Backend modul jadwal per-novel untuk kanban dalang."""
import json
import time
from pathlib import Path
from datetime import datetime, timezone

SCHED_DIR = Path("/root/novel/state/schedule")
ROLE_MAP = {
    "support":  {"deskripsi": "Mendukung alur cerita & dunia (lore, konsistensi)", "owner": "Xiaochen"},
    "analisis": {"deskripsi": "Audit data, cek fakta, konsistensi",               "owner": "Yan"},
    "developer":{"deskripsi": "Menulis / revisi naskah",                         "owner": "Bao"},
    "teknisi":  {"deskripsi": "Build, test, fix pipeline",                       "owner": "Zork"},
    "motivator":{"deskripsi": "Esensi moral, pencerahan, resonansi emosional",    "owner": "Sage"},
    "flora":    {"deskripsi": "Alkimia, tanaman lokal, legenda Nusantara",        "owner": "Alkemis"},
}


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(novel_id):
    fp = SCHED_DIR / f"{novel_id}.json"
    if not fp.exists():
        return None
    return json.loads(fp.read_text(encoding="utf-8", errors="ignore"))


def _save(novel_id, data):
    SCHED_DIR.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now_iso()
    fp = SCHED_DIR / f"{novel_id}.json"
    fp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def baca_schedule_all():
    SCHED_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for f in sorted(SCHED_DIR.glob("*.json")):
        if f.name == "README.json":
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        out.append(d)
    return {"schedules": out, "ts": int(time.time())}


def baca_schedule_satu(novel_id):
    d = _load(novel_id)
    if not d:
        return {"error": "novel tidak punya jadwal: " + novel_id}
    d["_id"] = novel_id
    return d


def simpan_schedule(novel_id, data):
    _save(novel_id, data)
    return {"ok": True, "novel": novel_id, "ts": int(time.time())}


def init_schedule_semua(novels):
    SCHED_DIR.mkdir(parents=True, exist_ok=True)
    created = []
    for n in novels:
        fp = SCHED_DIR / f"{n['id']}.json"
        if fp.exists():
            continue
        daily = [
            {"tahap": "draft_bab_bari", "jam": "06:00", "durasi_menit": 45,
             "owner": "developer", "output": "naskah/{novel}/bab{N+1}.md", "progress": 0,
             "mapping": "developer"},
            {"tahap": "humanize_bab", "jam": "06:45", "durasi_menit": 20,
             "owner": "novel-humanizer", "output": "naskah/{novel}/humanized/bab{N+1}.md", "progress": 0,
             "mapping": "teknisi"},
            {"tahap": "review_3kritikus", "jam": "07:10", "durasi_menit": 60,
             "owner": "analisis-novel", "output": "reviews/part_{NNNN}.json", "progress": 0,
             "mapping": "analisis"},
            {"tahap": "sage_esensi", "jam": "08:20", "durasi_menit": 25,
             "owner": "sage", "output": "reviews/part_{NNNN}.json (esensi_moral)", "progress": 0,
             "mapping": "motivator"},
            {"tahap": "alkemis_flora", "jam": "08:50", "durasi_menit": 25,
             "owner": "alkemis", "output": "reviews/part_{NNNN}.json (flora_check)", "progress": 0,
             "mapping": "flora"},
            {"tahap": "sara_check", "jam": "09:20", "durasi_menit": 15,
             "owner": "novel-rules-anti-sara", "output": "reviews/part_{NNNN}.json (sara_check)", "progress": 0,
             "mapping": "support"},
            {"tahap": "publish_karyakarsa", "jam": "10:00", "durasi_menit": 30,
             "owner": "novel-publisher-daily-pipeline", "output": "publish_evidence/{novel}.log", "progress": 0,
             "mapping": "teknisi"},
        ]
        weekly = [
            {"tahap": "review_spektrum_narasi", "hari": "jumat", "jam": "19:00",
             "owner": "bao+yan+tutu+sage+alkemis", "output": "reviews/part_{NNNN}.json (full review)",
             "mapping": "analisis"},
            {"tahap": "ide_arc_baru", "hari": "jumat", "jam": "20:00",
             "owner": "xendeep", "output": "state/next_ide.md", "mapping": "support"},
        ]
        data = {
            "novel": n["id"],
            "judul": n.get("judul", n["id"]),
            "status": n.get("status", "in-progress"),
            "tracks": {"daily": daily, "weekly": weekly, "one_shot": []},
            "last_run": None,
            "last_status": "pending",
            "progress": {"selesai": 0, "total": 0},
            "created_at": _now_iso(),
        }
        _save(n["id"], data)
        created.append(n["id"])
    return {"ok": True, "created": created, "ts": int(time.time())}


def update_progress(novel_id, tahap, progress, status=None, note=""):
    d = _load(novel_id)
    if not d:
        return {"error": "novel tidak ada di jadwal: " + novel_id}
    for track, items in d["tracks"].items():
        for item in items:
            if item["tahap"] == tahap:
                item["progress"] = progress
                if status:
                    item["last_status"] = status
                if note:
                    item["note"] = note
                item["last_run"] = _now_iso()
                total = sum(len(v) for v in d["tracks"].values())
                done = sum(1 for v in d["tracks"].values() for x in v if x.get("progress", 0) >= 100)
                d["progress"] = {"selesai": done, "total": total}
                if status:
                    d["last_status"] = status
                d["last_run"] = _now_iso()
                _save(novel_id, d)
                return {"ok": True, "novel": novel_id, "tahap": tahap, "progress": progress, "ts": int(time.time())}
    return {"error": "tahap tidak ditemukan: " + tahap}


def get_role_mapping():
    return ROLE_MAP
