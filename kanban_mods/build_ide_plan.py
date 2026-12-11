#!/usr/bin/env python3
"""Build master IDE-PLAN: one data file capturing ALL scattered ideas so
randomly-discussed things don't get lost.

Sources merged:
  1. Optimizer backlog: /root/.hermes/profiles/optimizer/state/optimizer-ideas.json
  2. Gateway router roadmap (R-GW-xx items from GATEWAY-ROUTER-WIKI.md)
  3. Discovered-ideas queue (things we bumped into in discussion, w/ links)

Output: /root/kanban_mods/IDE-PLAN.json
"""
import json
import datetime

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

OPT = "/root/.hermes/profiles/optimizer/state/optimizer-ideas.json"
OUT = "/root/kanban_mods/IDE-PLAN.json"

data = json.load(open(OPT))
impl_titles = {x["title"] for x in data.get("implemented", [])}
rej_titles = {x["title"] for x in data.get("rejected", [])}

# --- active ideas from optimizer backlog (exclude impl/rej)
active = []
for i in data["ideas"]:
    if i["title"] in impl_titles or i["title"] in rej_titles:
        continue
    item = dict(i)
    item["status"] = "active"
    item["source"] = "optimizer-backlog"
    active.append(item)

# --- router roadmap (phase 3 items, manual)
router_items = [
    {"id": "R-GW-04", "title": "Circuit breaker per provider",
     "description": "Trip breaker saat provider error berulang (3x 5xx dalam 5 menit) → exclude sementara dari routing.",
     "impact": "high", "effort": "medium", "category": "reliability", "status": "planned", "source": "gateway-router-wiki"},
    {"id": "R-GW-05", "title": "Auto-reorder combos dari route score",
     "description": "Terapkan ranking quota_router.py ke fallback chain combos. Dry-run dulu + rollback aman (config git-backed).",
     "impact": "high", "effort": "medium", "category": "routing", "status": "planned", "source": "gateway-router-wiki"},
    {"id": "R-GW-06", "title": "Alert Telegram proaktif (degradasi provider)",
     "description": "Push notifikasi saat provider degradasi dari call_logs 24h, bukan cron pasif. Chat 6846685643.",
     "impact": "medium", "effort": "low", "category": "observability", "status": "planned", "source": "gateway-router-wiki"},
    {"id": "R-GW-07", "title": "Dry-run + rollback auto (config git-backed)",
     "description": "Uji routing baru di dry-run; rollback otomatis jika metrik meleset. Git as source of truth.",
     "impact": "high", "effort": "medium", "category": "safety", "status": "planned", "source": "gateway-router-wiki"},
    {"id": "R-GW-08", "title": "Self-tuning router (learning rate + A/B)",
     "description": "Tuning prediksi exhaustion; bandingkan route score vs hasil aktual (A/B).",
     "impact": "low", "effort": "very high", "category": "cost+performance", "status": "parked", "source": "gateway-router-wiki"},
]

# --- discovered ideas queue (things that popped up in chat, link + status)
discovered = [
    {"id": "D-01", "title": "OFM: adopt live upstream model sync (Zen OpenCode + Kilo pool)",
     "url": "https://github.com/Ebony-Vinyl/dsh-our-free-model",
     "notes": "OFM kita (:18902) sudah pakai plugin ini. Adopt patterns: (1) selector hanya broadcast model AVAILABLE (uji dulu, hapus yang 'Model is unavailable'/404, simpan alasannya di settings), (2) 429/quota JANGAN dianggap reject model, (3) thinking strength via parameter `reasoning` real (Off/Low/Med/High, default High) — bukan prompt hack, (4) local forward port OpenAI-compatible. Cek: model list kita di settings.json masih static snapshot? Kalau iya, upgrade ke live-sync.",
     "status": "discovered", "priority": "high", "source": "chat 2026-12-11"},
    {"id": "D-02", "title": "Turnitout patterns → novel-humanizer upgrade",
     "url": "https://github.com/AhmadHassan-BTed/Turnitout-Humanizer",
     "notes": "Approach deterministik (zero LLM): 16-stage transform pipeline + placeholder masking (protect em-dash KEEPER kita saat rewrite) + ZipPy entropy metric (zlib/lzma perplexity) untuk UKUR hasil humanize. Implement: entropy_check() sebelum/sesudah + masking layer ke skill novel-humanizer. Engine-nya sendiri server-side (repo cuma docs/UI) — adaptasi polanya, bukan fork.",
     "status": "discovered", "priority": "medium", "source": "chat 2026-12-11"},
    {"id": "D-03", "title": "Quota-Aware Router → integrate OFM combos",
     "url": "local",
     "notes": "quota_router.py (Fase 1-2 done) menghasilkan ranking aihorde>freebuff>anyapi>veoaifree>agnes>openrouter. Integrasi: rekomendasi masuk ke combo config OFM (settings.json) sebagai urutan fallback — R-GW-05.",
     "status": "active", "priority": "high", "source": "optimizer idea #3"},
]

plan = {
    "generated_at": now_iso(),
    "purpose": "Master idea plan: satu tempat semua ide (scanned + roadmap + discovered) supaya tidak hilang. Update tiap kali diskusi menghasilkan ide baru (add ke 'discovered' dengan id D-xx).",
    "summary": {
        "active": len(active) + sum(1 for d in discovered if d["status"] == "active"),
        "planned": len([r for r in router_items if r["status"] == "planned"]),
        "discovered": len([d for d in discovered if d["status"] == "discovered"]),
        "implemented": len(data.get("implemented", [])),
        "rejected": len(data.get("rejected", [])),
        "parked": len([r for r in router_items if r["status"] == "parked"]),
    },
    "discovered": discovered,
    "active": active,
    "planned": [r for r in router_items if r["status"] == "planned"],
    "parked": [r for r in router_items if r["status"] == "parked"],
    "implemented": data.get("implemented", []),
    "rejected": data.get("rejected", []),
    "protocol": {
        "add_idea": "Add entry ke 'discovered' (id D-nn, url, notes, status=discovered, priority). Setelah di-prioritaskan mastermind → pindah ke active/planned.",
        "close_idea": "Pindah ke implemented (dengan commit sha) atau rejected (dengan reason) — jangan hapus.",
        "review_cadence": "Nightly optimizer sync sudah report; review IDE-PLAN tiap ada ide baru + mingguan.",
    },
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(plan, f, indent=2, ensure_ascii=False)

print(f"OK: {OUT}")
print(f"summary: {json.dumps(plan['summary'])}")
