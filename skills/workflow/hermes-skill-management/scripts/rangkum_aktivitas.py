#!/usr/bin/env python3
"""Rangkum aktivitas N jam terakhir dari state.db satu profile Hermes.

Pilih profile lewat env HERMES_PROFILE (kosong = default).
Pakai: python3 rangkum_aktivitas.py [--json] [--jam 24]

Output: teks terstruktur (default) atau JSON. Semua read-only.
"""
import json
import os
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

DB_DEFAULT = Path.home() / ".hermes" / "state.db"
_prof = os.environ.get("HERMES_PROFILE", "").strip()
DB = (Path.home() / ".hermes" / "profiles" / _prof / "state.db"
      if _prof else DB_DEFAULT)

# baris ber-role 'user' yang sebenarnya notifikasi sistem, bukan manusia
NOISE = ("[IMPORTANT", "[CONTEXT COMPACTION", "[PRIOR CONTEXT",
         "[System note", "[ASYNC")


def ambil(jam=24):
    if not DB.exists():
        return {"error": f"{DB} tidak ada"}
    cut = time.time() - jam * 3600
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    sesi = defaultdict(lambda: {"msgs": 0, "user": 0, "tool": 0,
                                "awal": None, "akhir": None})
    tools = Counter()
    perintah = []

    for r in con.execute(
        "SELECT session_id, role, content, tool_calls, timestamp "
        "FROM messages WHERE timestamp > ? ORDER BY timestamp", (cut,)
    ):
        s = sesi[r["session_id"]]
        s["msgs"] += 1
        ts = r["timestamp"]
        s["awal"] = ts if s["awal"] is None else min(s["awal"], ts)
        s["akhir"] = ts if s["akhir"] is None else max(s["akhir"], ts)

        if r["role"] == "user":
            c = (r["content"] or "").strip()
            if c and not c.startswith(NOISE):
                perintah.append((ts, c.replace("\n", " ")[:160]))
                s["user"] += 1

        if r["tool_calls"]:
            try:
                for call in json.loads(r["tool_calls"]):
                    n = (call.get("function", {}).get("name")
                         or call.get("name"))
                    if n:
                        tools[n] += 1
                        s["tool"] += 1
            except Exception:
                pass

    pakai = {}
    for r in con.execute(
        "SELECT session_id, model, SUM(input_tokens) i, SUM(output_tokens) o, "
        "SUM(cache_read_tokens) c, SUM(api_call_count) n "
        "FROM session_model_usage GROUP BY session_id, model"
    ):
        pakai[(r["session_id"], r["model"])] = dict(r)

    tot_i = sum(v["i"] or 0 for v in pakai.values())
    tot_o = sum(v["o"] or 0 for v in pakai.values())
    tot_c = sum(v["c"] or 0 for v in pakai.values())

    out_sesi = []
    for sid, d in sesi.items():
        model = [(m, v) for (s, m), v in pakai.items() if s == sid]
        model.sort(key=lambda x: -(x[1]["i"] or 0))
        out_sesi.append({"id": sid, "msgs": d["msgs"], "user": d["user"],
                         "tool": d["tool"], "awal": d["awal"],
                         "akhir": d["akhir"],
                         "model": model[0][0] if model else "-"})
    out_sesi.sort(key=lambda x: x["awal"] or 0)

    con.close()
    return {"jendela_jam": jam, "sekarang": time.time(),
            "sesi": out_sesi, "perintah": perintah,
            "tools": tools.most_common(),
            "token": {"input": tot_i, "output": tot_o, "cache": tot_c,
                      "total": tot_i + tot_o + tot_c}}


def jam_str(ts):
    return "-" if not ts else time.strftime("%d/%m %H:%M", time.localtime(ts))


def teks(d):
    if "error" in d:
        return d["error"]
    L = [f"AKTIVITAS {d['jendela_jam']} JAM TERAKHIR",
         f"Sekarang: {jam_str(d['sekarang'])}", "", f"SESI: {len(d['sesi'])}"]
    for s in d["sesi"]:
        L += [f"  {s['id']}",
              f"    {jam_str(s['awal'])} -> {jam_str(s['akhir'])}",
              f"    {s['msgs']} pesan | {s['user']} dari user | "
              f"{s['tool']} tool call | model {s['model']}"]
    t = d["token"]
    L += ["", "TOKEN",
          f"  input {t['input']:,} | output {t['output']:,} | "
          f"cache {t['cache']:,} | total {t['total']:,}", "",
          "TOOL PALING SERING"]
    L += [f"  {c:>4}x {n}" for n, c in d["tools"][:12]]
    L += ["", f"PERMINTAAN USER ({len(d['perintah'])})"]
    L += [f"  {time.strftime('%H:%M', time.localtime(ts))}  {c}"
          for ts, c in d["perintah"]]
    return "\n".join(L)


if __name__ == "__main__":
    j = 24
    if "--jam" in sys.argv:
        j = int(sys.argv[sys.argv.index("--jam") + 1])
    d = ambil(j)
    print(json.dumps(d, ensure_ascii=False, indent=1)
          if "--json" in sys.argv else teks(d))
