#!/usr/bin/env python3
"""PTB — Provider Triage Board module untuk OmniRoute TUI (port 8082).

Pola mirror DTB kanban 8081 (commit 56696b7): decision-first, bukan
data-first. 10-15 detik per provider -> keputusan lane + next_action.

Data: /root/.omniroute/storage.sqlite (READ-ONLY, SELECT saja).
State persist: /root/.omniroute/ptb_decisions.sqlite (TUI-nya punya, bukan
OmniRoute — tidak menyentuh hot path / routing OmniRoute).

Gunakan di omniroute_tui.py:
    from ptb_module import PTB_CSS, PTB_JS, baca_ptb, handle_ptb_post
"""
import json
import os
import sqlite3
import time

PTB_DB = "/root/.omniroute/ptb_decisions.sqlite"

# ════════════════════════════════════════════════════════════════
# GUARDRAIL SERVER-SIDE (formula + lane) — mirror DTB
# ════════════════════════════════════════════════════════════════

PTB_LANES = ["fix", "schedule", "delegate", "defer", "drop"]

PTB_LANE_INFO = {
    "fix":      {"icon": "🔧", "label": "Fix Now",   "desc": "P0, error aktif / banned / circuit open"},
    "schedule": {"icon": "⏰", "label": "Schedule",  "desc": "perbaiki / renew / tes terjadwal"},
    "delegate": {"icon": "🤝", "label": "Delegate",  "desc": "limpahkan ke agent / orang lain"},
    "defer":    {"icon": "🕐", "label": "Defer",     "desc": "tunda, sehat atau low-traffic"},
    "drop":     {"icon": "✂️", "label": "Drop / Review", "desc": "nonaktifkan / hapus"},
}

PTB_DEFAULT = {"impact": 3, "urgency": 3, "risk": 3, "effort": 3,
               "next_action": None, "decision_lane": None, "override_reason": None}


def _clamp15(v, default=3):
    try:
        v = int(v)
    except (TypeError, ValueError):
        return default
    return max(1, min(5, v))


def _hitung_priority(impact, urgency, risk, effort):
    """priority_score = 0.35*Dampak + 0.30*Urgensi + 0.20*Risiko + 0.15*(6-Effort).
    Hasil 0.0-5.0 -> tier P1-P4."""
    i = _clamp15(impact); u = _clamp15(urgency)
    r = _clamp15(risk); e = _clamp15(effort)
    score = round(0.35 * i + 0.30 * u + 0.20 * r + 0.15 * (6 - e), 2)
    tier = 1 if score >= 4 else 2 if score >= 3 else 3 if score >= 2 else 4
    return score, tier


def _dt_utc_to_ms(s):
    """'2026-12-09T15:34:55.354Z' -> epoch ms (None-safe)."""
    if not s:
        return None
    try:
        return int(time.mktime(time.strptime(s[:23], "%Y-%m-%dT%H:%M:%S.%f")) * 1000)
    except Exception:
        return None


def _ptb_con():
    c = sqlite3.connect(PTB_DB)
    c.row_factory = sqlite3.Row
    return c


def _ptb_table(con):
    con.execute("""CREATE TABLE IF NOT EXISTS ptb_decisions (
      provider_key TEXT PRIMARY KEY,
      impact INTEGER, urgency INTEGER, risk INTEGER, effort INTEGER,
      next_action TEXT, decision_lane TEXT, override_reason TEXT,
      updated_at INTEGER)""")


def _ts_ago_s(ts_ms, now_ms):
    if not ts_ms:
        return None
    d = now_ms - int(ts_ms)
    if d < 0:
        return 0
    return d // 1000


def _iso_ago_s(s, now_ms):
    m = _dt_utc_to_ms(s)
    if m is None:
        return None
    return _ts_ago_s(m, now_ms)


# ════════════════════════════════════════════════════════════════
# DATA LAYER — OmniRoute DB (READ-ONLY)
# ════════════════════════════════════════════════════════════════

def baca_ptb(odb="/root/.omniroute/storage.sqlite"):
    """Susun data PTB live: card per provider (union provider_connections +
    call_logs 24h), guardrail server-side, top bar angka-aksi."""
    out = {"providers": [], "topbar": {}, "lanes": {}, "now": int(time.time()),
           "db_error": None, "now_ms": int(time.time() * 1000)}
    try:
        omni = sqlite3.connect(odb)
        omni.row_factory = sqlite3.Row
        now_ms = out["now_ms"]
        now_s = out["now"]

        # ── 1) koneksi provider ──
        # card key = provider|name (fallback |email, |id)
        conns = {}
        for r in omni.execute("""
            SELECT id, provider, name, email, priority, global_priority, is_active,
                   test_status, error_code, last_error, last_error_at, backoff_level,
                   rate_limited_until, expires_at, last_used_at, "group", default_model
            FROM provider_connections
            ORDER BY is_active DESC, COALESCE(priority,999) ASC, provider ASC"""):
            d = dict(r)
            conns[d["id"]] = d
            key = "%s|%s" % (d["provider"], d["name"] or d["email"] or d["id"])
            if key not in conns:
                conns[key] = d

        # ── 2) usage per connection (24h + 1h) ──
        usage = {}
        for r in omni.execute("""
            SELECT COALESCE(connection_id,'__p__' || provider) AS key,
                   provider,
                   COUNT(*) AS n24,
                   SUM(CASE WHEN status>=400 THEN 1 ELSE 0 END) AS err24,
                   SUM(CASE WHEN status<400 THEN 1 ELSE 0 END) AS ok24,
                   MAX(timestamp) AS last_ts
            FROM call_logs WHERE timestamp > datetime('now','-24 hours')
            GROUP BY 1"""):
            k = r["key"]
            if k.startswith("__p__"):
                k = k[5:]
            u = usage.setdefault(k, {"n24": 0, "err24": 0, "ok24": 0,
                                     "last_ts": None, "n1h": 0, "err1h": 0})
            u.update({f: r[f] for f in ("n24", "err24", "ok24", "last_ts")})
        for r in omni.execute("""
            SELECT COALESCE(connection_id,'__p__' || provider) AS key,
                   COUNT(*) AS n1h,
                   SUM(CASE WHEN status>=400 THEN 1 ELSE 0 END) AS err1h
            FROM call_logs WHERE timestamp > datetime('now','-1 hours')
            GROUP BY 1"""):
            k = r["key"]
            if k.startswith("__p__"):
                k = k[5:]
            u = usage.setdefault(k, {"n24": 0, "err24": 0, "ok24": 0,
                                     "last_ts": None, "n1h": 0, "err1h": 0})
            u["n1h"], u["err1h"] = r["n1h"], r["err1h"]

        # ── 3) circuit breakers ──
        cbs = {}
        for r in omni.execute("SELECT name, state, failure_count, last_failure_time, options FROM domain_circuit_breakers"):
            d = dict(r)
            d["last_failure_ms"] = int(d["last_failure_time"]) if d["last_failure_time"] else None
            d["failure_age_s"] = _ts_ago_s(d["last_failure_ms"], now_ms)
            try:
                o = json.loads(d["options"]) if isinstance(d.get("options"), str) else {}
            except Exception:
                o = {}
            d["open_cycles"] = int(o.get("openCycleCount") or 0)
            d["last_kind"] = o.get("lastFailureKind")
            cbs[r["name"]] = d

        # ── 4) decisions tersimpan (state TUI, bukan routing OmniRoute) ──
        tri = {}
        pcon = _ptb_con()
        _ptb_table(pcon)
        for r in pcon.execute("SELECT * FROM ptb_decisions"):
            tri[r["provider_key"]] = dict(r)

        # ── 5) susun card per provider (1 card / connection) ──
        # card key = provider|name (fallback |email, |id); connection_id (UUID 36) bukan card
        # card key = provider|name (fallback |email, |id); bare UUID (36, tanpa |) bukan card
        card_keys = [k for k in conns if "|" in k and k.count("|") == 1]
        providers = []
        for key in card_keys:
            c = conns[key]
            cid = key.split("|", 1)[0]
            u = usage.get(cid) or usage.get(key) or usage.get(c["provider"]) or \
                {"n24": 0, "err24": 0, "ok24": 0, "n1h": 0, "err1h": 0, "last_ts": None}
            cb = cbs.get("%s::conn::%s" % (c["provider"], c["id"])) or \
                 cbs.get("%s::conn::%s" % (c["provider"], c["name"])) or \
                 cbs.get("%s::conn::noauth" % c["provider"]) or \
                 cbs.get(c["provider"])
            t = tri.get(key, {})

            # ── sinyal input D/U/R/E (default 3 = netral) ──
            impact = _clamp15(t.get("impact"))
            urgency = _clamp15(t.get("urgency"))
            risk = _clamp15(t.get("risk"))
            effort = _clamp15(t.get("effort"))
            score, tier = _hitung_priority(impact, urgency, risk, effort)

            # ── sinyal kondisi (untuk guardrail, bukan input manual) ──
            ts = str(c.get("test_status") or "").lower()
            ec = str(c.get("error_code") or "")
            err24 = int(u.get("err24") or 0)
            n24 = int(u.get("n24") or 0)
            err_pct = round(100 * err24 / n24) if n24 else 0
            err1h = int(u.get("err1h") or 0)
            n1h = int(u.get("n1h") or 0)
            last_err_age = _iso_ago_s(c.get("last_error_at"), now_ms)
            err_active = any([
                ts in ("banned", "error", "fail", "expired"),
                ec in ("403", "429.0", "no_refresh_token", "auth_failed", "expired"),
                err1h >= 5,
                (last_err_age is not None and last_err_age < 3600 and err1h > 0),
            ])
            backoff = int(c.get("backoff_level") or 0)
            rl_until = c.get("rate_limited_until")
            rl_ms = int(rl_until) if rl_until else None
            rl_active = bool(rl_ms and rl_ms > now_ms)
            exp_ms = _dt_utc_to_ms(str(c.get("expires_at"))[:23]) if c.get("expires_at") else None
            exp_soon = bool(exp_ms and (exp_ms - now_ms) < 48 * 3600 * 1000)
            inactive = not c.get("is_active")
            idle_s = _iso_ago_s(u.get("last_ts") or c.get("last_used_at"), now_ms)
            idle_24h = (idle_s or 0) > 86400 and n24 == 0
            cb_open = cb and str(cb.get("state")).upper() in ("OPEN", "HALF-OPEN")
            cb_fail = (int(cb["failure_count"]) if cb else 0)
            cb_age = _ts_ago_s(cb.get("last_failure_ms") if cb else None, now_ms)

            # ── guardrail otomatis (server-side) ──
            if ts in ("banned", "error", "expired") or ec in ("403", "no_refresh_token") or cb_open:
                lane = "fix"
            elif score >= 4 or (impact >= 4 and urgency >= 4):
                lane = "fix"
            elif exp_soon or err_pct >= 50 and err24 >= 10:
                lane = "schedule"
            elif score >= 3:
                lane = "schedule"
            elif score >= 2 or n1h > 0:
                lane = "delegate"
            elif idle_24h and inactive:
                lane = "drop"
            else:
                lane = "defer"

            auto = True
            override = (t.get("decision_lane") or "").strip()
            reason = (t.get("override_reason") or "").strip()
            if override in PTB_LANES and reason:
                lane, auto = override, False
            # guardrail keras: NO-ACTION tidak boleh Fix Now
            no_action = not (t.get("next_action") or "").strip()
            notify = False
            if lane == "fix" and no_action:
                lane = "delegate"
            if lane == "fix" and (score >= 4 or ts in ("banned", "error")):
                notify = True

            next_action = (t.get("next_action") or "").strip() or None
            last_used_s = _iso_ago_s(u.get("last_ts") or c.get("last_used_at"), now_ms)

            providers.append({
                "id": c["id"],
                "key": key,
                "provider": c["provider"],
                "name": c.get("name") or c.get("email") or c["provider"],
                "email": c.get("email"),
                "active": bool(c.get("is_active")),
                "test_status": c.get("test_status"),
                "error_code": c.get("error_code") or None,
                "last_error": c.get("last_error"),
                "last_error_at": c.get("last_error_at"),
                "last_err_age_s": last_err_age,
                "backoff_level": backoff,
                "rate_limited": rl_active,
                "rate_limited_until": c.get("rate_limited_until"),
                "expires_at": c.get("expires_at"),
                "exp_soon": exp_soon,
                "last_used_s": last_used_s,
                "usage": {"n24": n24, "ok24": int(u.get("ok24") or 0), "err24": err24,
                          "err_pct": err_pct, "n1h": n1h, "err1h": err1h,
                          "last_ts": u.get("last_ts")},
                "cb": {"state": cb.get("state") if cb else None,
                       "failure_count": cb_fail,
                       "failure_age_s": cb_age,
                       "last_kind": (cb or {}).get("last_kind"),
                       "open_cycles": (cb or {}).get("open_cycles", 0)},
                "impact": impact, "urgency": urgency, "risk": risk, "effort": effort,
                "priority_score": score, "tier": tier,
                "err_active": err_active,
                "decision_lane": lane, "auto": auto,
                "notify": notify, "no_action": no_action,
                "next_action": next_action,
                "override_reason": reason or None,
                "updated_at": t.get("updated_at"),
            })

        # urut: active dulu, lalu priority score, lalu last_used
        providers.sort(key=lambda p: (-int(p["active"]), -p["priority_score"],
                                      (p.get("last_used_s") or 9e15)))

        lanes = {l: [p for p in providers if p["decision_lane"] == l] for l in PTB_LANES}
        for l in PTB_LANES:
            lanes[l].sort(key=lambda p: (-p["priority_score"], -(p["usage"]["n24"])))

        # ── Top Bar: hanya angka yang memicu aksi ──
        def _ids(ps):
            return [p["id"] for p in ps]

        p1 = [p for p in providers if p["tier"] == 1]
        p1_active = [p for p in p1 if p["err_active"] or not p["active"]]
        exp48 = [p for p in providers if p["exp_soon"]]
        rl = [p for p in providers if p["rate_limited"]]
        err50 = [p for p in providers if p["usage"]["err_pct"] >= 50 and p["usage"]["err24"] >= 5]
        ban_exp = [p for p in providers if p["test_status"] in ("banned", "expired")]
        noact = [p for p in providers if p["no_action"]]

        topbar = {
            "p1_active": len(p1_active), "p1_active_ids": _ids(p1_active),
            "exp_48h": len(exp48), "exp_48h_ids": _ids(exp48),
            "rate_limited": len(rl), "rate_limited_ids": _ids(rl),
            "err_50pct": len(err50), "err_50pct_ids": _ids(err50),
            "banned_or_expired": len(ban_exp), "banned_or_expired_ids": _ids(ban_exp),
            "no_action": len(noact), "no_action_ids": _ids(noact),
        }

        out.update({"providers": providers, "topbar": topbar, "lanes": {l: len(v) for l, v in lanes.items()}})
        omni.close()
        pcon.close()
    except Exception as e:
        out["db_error"] = str(e)
    return out


def simpan_triage(key, impact=None, urgency=None, risk=None, effort=None,
                  next_action=None, decision_lane=None, override_reason=None):
    """Alias tipis untuk kanban_board_dalang.py (POST /api/ptb)."""
    return handle_ptb_post({
        "provider_key": key,
        "impact": impact, "urgency": urgency,
        "risk": risk, "effort": effort,
        "next_action": next_action,
        "decision_lane": decision_lane,
        "override_reason": override_reason,
    })


def handle_ptb_post(body, odb="/root/.omniroute/storage.sqlite"):
    """POST /api/ptb — simpan skor triage + lane manual + next_action per provider.
    Guardrail server-side (mirror DTB):
      - lane harus di PTB_LANES
      - override lane / next_action kosong wajib alasan
      - NO-ACTION tidak boleh Fix Now -> turun ke Delegate (+ reason audit)
    State ditulis ke PTB_DB (bukan DB OmniRoute, bukan hot path)."""
    key = (body.get("provider_key") or "").strip()
    if not key:
        raise ValueError("provider_key wajib")
    lane = (body.get("decision_lane") or "").strip() or None
    reason = (body.get("override_reason") or "").strip() or None
    na = (body.get("next_action") or "").strip() or None
    if lane and lane not in PTB_LANES:
        raise ValueError("decision_lane tidak valid (%s)" % "/".join(PTB_LANES))
    if (lane or reason) and not reason:
        raise ValueError("override lane / alasan wajib diisi")
    if lane == "fix" and not na:
        lane = "delegate"
        reason = (reason + " · " if reason else "") + "guardrail: tanpa next_action tidak boleh Fix Now"

    con = _ptb_con()
    _ptb_table(con)
    con.execute(
        "INSERT INTO ptb_decisions (provider_key, impact, urgency, risk, effort, next_action,"
        " decision_lane, override_reason, updated_at) VALUES (?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(provider_key) DO UPDATE SET impact=excluded.impact,"
        " urgency=excluded.urgency, risk=excluded.risk, effort=excluded.effort,"
        " next_action=excluded.next_action, decision_lane=excluded.decision_lane,"
        " override_reason=excluded.override_reason, updated_at=excluded.updated_at",
        (key, _clamp15(body.get("impact")), _clamp15(body.get("urgency")),
         _clamp15(body.get("risk")), _clamp15(body.get("effort")),
         na, lane, reason, int(time.time())))
    con.commit()
    con.close()
    return {"ok": True, "provider_key": key, "decision_lane": lane,
            "note": ("guardrail NO-ACTION: dipindah ke Delegate"
                     if (lane == "delegate" and reason and "guardrail" in reason) else None)}


# ════════════════════════════════════════════════════════════════
# CSS — .ptb- prefix (standalone, bisa di-copy ke TUI)
# ════════════════════════════════════════════════════════════════

PTB_CSS = """
/* PTB — Provider Triage Board (mirror DTB 8081, prefix .ptb-) */
.tab.ptb { color:#ff5470; font-weight:700; }
.tab.ptb.active { background:#ff5470; color:#0d1117; }

/* top bar sticky angka-aksi */
.ptb-topbar {
  position:sticky; top:0; z-index:5; background:var(--panel,#161b22);
  border:1px solid var(--border,#30363d); border-radius:10px;
  padding:10px 14px; margin-bottom:12px;
}
.ptb-topbar-title { font-size:13px; font-weight:700; color:var(--text,#e6edf3); margin-bottom:6px; }
.ptb-topbar-title .ptb-sub { font-size:10.5px; font-weight:400; color:var(--muted,#8b949e); margin-left:6px; }
.ptb-chips { display:flex; gap:6px; flex-wrap:wrap; }
.ptb-chip {
  display:flex; flex-direction:column; align-items:center; min-width:74px;
  border:1px solid var(--border,#30363d); border-radius:8px; padding:6px 8px;
  background:var(--panel2,#1c2333);
}
.ptb-chip.hot { border-color:#ff5470; background:#2a1a20; }
.ptb-chip.hot .ptb-chip-n { color:#ff5470; font-weight:700; }
.ptb-chip-n { font-size:15px; font-weight:700; color:var(--text,#e6edf3); }
.ptb-chip-l { font-size:9px; text-transform:uppercase; letter-spacing:.4px; color:var(--muted,#8b949e); }

/* filter */
.ptb-filter { display:flex; gap:5px; margin:8px 0 12px; flex-wrap:wrap; }
.ptb-filter button {
  background:var(--panel2,#1c2333); border:1px solid var(--border,#30363d);
  color:var(--text,#e6edf3); border-radius:6px; padding:4px 10px;
  font-size:11px; font-weight:600; cursor:pointer; font-family:inherit;
}
.ptb-filter button.on { background:#ff5470; color:#0d1117; border-color:#ff5470; font-weight:700; }

/* lanes */
.ptb-lanes { display:grid; grid-template-columns:repeat(5,1fr); gap:10px; }
@media (max-width:1000px){ .ptb-lanes{ grid-template-columns:repeat(2,1fr);} }
@media (max-width:640px){ .ptb-lanes{ grid-template-columns:1fr;} }
.ptb-lane {
  background:var(--panel,#161b22); border:1px solid var(--border,#30363d);
  border-radius:10px; padding:10px 12px; min-height:120px;
}
.ptb-lane.l-fix { border-left:3px solid #ff5470; }
.ptb-lane.l-schedule { border-left:3px solid #ffd166; }
.ptb-lane.l-delegate { border-left:3px solid #58a6ff; }
.ptb-lane.l-defer { border-left:3px solid #8b949e; }
.ptb-lane.l-drop { border-left:3px solid #6e7681; }
.ptb-lane-head { display:flex; align-items:baseline; gap:6px; font-size:11.5px; font-weight:700; color:var(--text,#e6edf3); }
.ptb-lane-n { margin-left:auto; font-size:11px; color:var(--muted,#8b949e); font-weight:400; }
.ptb-lane-desc { font-size:9.5px; color:var(--muted,#8b949e); font-weight:400; margin:2px 0 8px; }

/* card */
.ptb-card {
  background:var(--panel2,#1c2333); border:1px solid var(--border,#30363d);
  border-radius:8px; padding:9px 10px; margin-bottom:8px;
}
.ptb-card.p1 { border-left:3px solid #ff5470; }
.ptb-card.p2 { border-left:3px solid #ffd166; }
.ptb-card.p3 { border-left:3px solid #60a5ff; }
.ptb-card.p4 { border-left:3px solid #8a95a8; }
.ptb-card-top { display:flex; justify-content:space-between; gap:6px; margin-bottom:5px; }
.ptb-card-title b { font-size:11.5px; color:var(--text,#e6edf3); display:block; }
.ptb-card-id { font-size:9px; color:var(--muted,#8b949e); }
.ptb-badges { display:flex; flex-wrap:wrap; gap:3px; margin-bottom:5px; }
.ptb-tier { font-size:9px; padding:1px 5px; border-radius:3px; font-weight:700; }
.ptb-tier.p1 { background:#ff5470; color:#0d1117; }
.ptb-tier.p2 { background:#ffd166; color:#0d1117; }
.ptb-tier.p3 { background:#60a5ff; color:#0d1117; }
.ptb-tier.p4 { background:#8a95a8; color:#0d1117; }
.ptb-score { font-size:9px; padding:1px 5px; border-radius:3px; background:var(--bg,#0d1117); color:var(--muted,#8b949e); font-weight:700; }
.ptb-badge { font-size:9px; padding:1px 5px; border-radius:3px; background:var(--bg,#0d1117); color:var(--muted,#8b949e); font-weight:600; }
.ptb-badge.esc { background:#ff5470; color:#0d1117; }
.ptb-badge.warn { background:#ffd166; color:#0d1117; }
.ptb-badge.noaction { background:#8a95a8; color:#0d1117; font-weight:700; }
.ptb-badge.active { background:#3fb950; color:#0d1117; }
.ptb-badge.inactive { background:#6e7681; color:#fff; }
.ptb-meta { display:flex; flex-wrap:wrap; gap:4px 8px; font-size:9.5px; color:var(--muted,#8b949e); margin-bottom:5px; }
.ptb-usage { font-weight:600; }
.ptb-usage.bad { color:#ff5470; }
.ptb-next { font-size:10px; color:var(--muted,#8b949e); margin:4px 0; }
.ptb-next.empty { color:#ff5470; font-style:italic; }

/* input D/U/R/E */
.ptb-scores { display:grid; grid-template-columns:repeat(4,1fr); gap:4px; margin:6px 0; }
.ptb-field { display:flex; flex-direction:column; gap:1px; font-size:8.5px; color:var(--muted,#8b949e); }
.ptb-field select {
  background:var(--bg,#0d1117); color:var(--text,#e6edf3);
  border:1px solid var(--border,#30363d); border-radius:5px;
  padding:3px 4px; font-size:10.5px; font-family:inherit;
}
.ptb-na { display:grid; grid-template-columns:1fr auto; gap:4px; margin:6px 0; }
.ptb-na input[type=text] {
  background:var(--bg,#0d1117); color:var(--text,#e6edf3);
  border:1px solid var(--border,#30363d); border-radius:5px;
  padding:5px 7px; font-size:10.5px; font-family:inherit; width:100%; box-sizing:border-box;
}
.ptb-na select {
  background:var(--bg,#0d1117); color:var(--text,#e6edf3);
  border:1px solid var(--border,#30363d); border-radius:5px;
  padding:5px 7px; font-size:10.5px; font-family:inherit;
}
.ptb-na input[type=text]::placeholder { color:var(--muted,#8b949e); font-style:italic; }

/* tombol aksi */
.ptb-act { display:flex; gap:4px; flex-wrap:wrap; margin-top:5px; }
.ptb-act button {
  background:var(--bg,#0d1117); border:1px solid var(--border,#30363d);
  color:var(--text,#e6edf3); border-radius:6px; padding:3px 8px;
  font-size:10px; font-weight:600; cursor:pointer; font-family:inherit;
}
.ptb-act button:hover { background:var(--border,#30363d); }
.ptb-act button[data-btn=fix] { color:#ff5470; }
.ptb-act button[data-btn=fix]:hover { background:#ff5470; color:#0d1117; }
.ptb-fb { font-size:9.5px; margin-top:4px; min-height:12px; color:var(--muted,#8b949e); }
.ptb-fb.ok { color:#3fb950; }
.ptb-fb.err { color:#ff5470; }
.ptb-empty { font-size:12px; color:var(--muted,#8b949e); font-style:italic; padding:8px 2px; }
"""

# ════════════════════════════════════════════════════════════════
# JS — render PTB (mirror control.js DTB)
# ════════════════════════════════════════════════════════════════

PTB_JS = r"""
/* PTB — Provider Triage Board (mirror DTB 8081) */
var PTB_ORDER = ['fix','schedule','delegate','defer','drop'];
var PTB_LANE_INFO = {
  fix:{icon:'\ud83d\udee0',label:'Fix Now',desc:'P0, error aktif / banned / circuit open'},
  schedule:{icon:'\u23f0',label:'Schedule',desc:'perbaiki / renew / tes terjadwal'},
  delegate:{icon:'\ud83e\udd1d',label:'Delegate',desc:'limpahkan ke agent / orang lain'},
  defer:{icon:'\ud85d\udd50',label:'Defer',desc:'tunda, sehat atau low-traffic'},
  drop:{icon:'\u2702\ufe0f',label:'Drop / Review',desc:'nonaktifkan / hapus'}
};
var ptbFilter='all';
var ptbDraft={};

function ptbFindCard(key){
  if(!window.PTB) return null;
  for(var i=0;i<PTB.providers.length;i++) if(PTB.providers[i].key===key) return PTB.providers[i];
  return null;
}
function ptbRel(sec){
  if(sec==null) return '\u2014';
  if(sec<60) return sec+'s';
  if(sec<3600) return Math.floor(sec/60)+'m';
  if(sec<86400) return Math.floor(sec/3600)+'h';
  return Math.floor(sec/86400)+'d';
}
function ptbChip(cls,n,label,tip){
  return '<div class="ptb-chip '+cls+(n>0?' hot':'')+'" title="'+esc(tip)+'">'+
    '<span class="ptb-chip-n">'+n+'</span><span class="ptb-chip-l">'+label+'</span></div>';
}
function ptbTopBar(){
  var tb=PTB.topbar;
  var h='<div class="ptb-topbar">'+
    '<div class="ptb-topbar-title">\ud83d\udea8 PTB <span class="ptb-sub">Provider Triage Board \u2014 keputusan dulu, data menyusul</span></div>'+
    '<div class="ptb-chips">'+
    ptbChip('c-p1',tb.p1_active,'P1 error aktif','Skor \u22654 & ada error / nonaktif') +
    ptbChip('c-exp',tb.exp_48h,'expire \u226448j','Token / akun mendekati atau sudah lewat') +
    ptbChip('c-rl',tb.rate_limited,'rate-limited','rate_limited_until masih aktif') +
    ptbChip('c-err',tb.err_50pct,'err \u226550%','Provider dengan >50% error di 24h (min 5 call)') +
    ptbChip('c-ban',tb.banned_or_expired,'banned/expired','test_status banned atau expired') +
    ptbChip('c-noa',tb.no_action,'tanpa aksi','Tanpa next_action \u2014 tak bisa Fix Now') +
    '</div></div>';
  return h;
}
function ptbBoard(){
  var cards=PTB.providers;
  var f=ptbFilter;
  var list=cards;
  if(f==='fix') list=cards.filter(function(c){return c.decision_lane==='fix';});
  else if(f==='p1') list=cards.filter(function(c){return c.tier===1;});
  else if(f==='inactive') list=cards.filter(function(c){return !c.active;});
  else if(f==='noaction') list=cards.filter(function(c){return c.no_action;});

  var byLane={};
  PTB_ORDER.forEach(function(l){
    byLane[l]=list.filter(function(c){return c.decision_lane===l;})
      .sort(function(a,b){return b.priority_score-a.priority_score || b.usage.n24-a.usage.n24;});
  });

  var h='<div class="card"><h2>\ud83d\udea8 PTB \u2014 Board Keputusan <span class="count">'+list.length+' provider \u00b7 guardrail otomatis + override manual (isi alasan)</span></h2>'+
    '<div class="ptb-filter">'+
    '<button data-f="all" class="'+(f==='all'?'on':'')+'">Semua</button>'+
    '<button data-f="fix" class="'+(f==='fix'?'on':'')+'">Fix only</button>'+
    '<button data-f="p1" class="'+(f==='p1'?'on':'')+'">P1 only</button>'+
    '<button data-f="inactive" class="'+(f==='inactive'?'on':'')+'">Nonaktif only</button>'+
    '<button data-f="noaction" class="'+(f==='noaction'?'on':'')+'">No-action only</button>'+
    '</div><div class="ptb-lanes">';
  PTB_ORDER.forEach(function(l){
    var info=PTB_LANE_INFO[l];
    var cls=l==='fix'?'l-fix':(l==='schedule'?'l-schedule':(l==='drop'?'l-drop':(l==='defer'?'l-defer':'l-delegate')));
    h+='<div class="ptb-lane '+cls+'"><div class="ptb-lane-head">'+info.icon+' '+info.label+
      '<span class="ptb-lane-n">'+byLane[l].length+'</span></div>'+
      '<div class="ptb-lane-desc">'+info.desc+'</div>';
    if(!byLane[l].length) h+='<div class="ptb-empty">kosong</div>';
    byLane[l].forEach(function(c){h+=ptbCard(c);});
    h+='</div>';
  });
  h+='</div></div>';
  return h;
}
function ptbCard(c){
  var noAction=c.no_action;
  var badges='<span class="ptb-tier p'+c.tier+'">P'+c.tier+'</span>'+
    '<span class="ptb-score" title="skor = 0.35\u00b7Dampak + 0.30\u00b7Urgensi + 0.20\u00b7Risiko + 0.15\u00b7(6\u2212Effort)">'+c.priority_score+'</span>'+
    '<span class="ptb-badge '+(c.active?'active':'inactive')+'">'+(c.active?'ACTIVE':'OFF')+'</span>';
  if(c.err_active) badges+='<span class="ptb-badge esc" title="error aktif 1h / banned / expired / circuit open">\ud83d\udea8 error aktif</span>';
  if(c.rate_limited) badges+='<span class="ptb-badge warn" title="rate_limited_until aktif">\u23f1 rate-limited</span>';
  if(c.exp_soon) badges+='<span class="ptb-badge warn" title="expire \u226448 jam">expire \u226448j</span>';
  if(c.cb.state && c.cb.state!=='CLOSED') badges+='<span class="ptb-badge warn" title="circuit breaker">'+esc(c.cb.state)+'</span>';
  if(noAction) badges+='<span class="ptb-badge noaction">NO ACTION</span>';

  var u=c.usage;
  var usage='<span class="ptb-usage'+(u.err_pct>=50&&u.err24>=5?' bad':'')+'">'+
    '24h: <b>'+u.n24+'</b> call \u00b7 '+u.err24+' err ('+u.err_pct+'%)\u00b7 1h: '+(u.n1h||0)+'</span>';

  var next=c.next_action
    ? '<span class="ptb-next">'+esc(c.next_action)+'</span>'
    : '<span class="ptb-next empty">\u2014 tanpa next action (wajib diisi)</span>';

  function sel(id,val){
    var o='';
    for(var i=1;i<=5;i++) o+='<option value="'+i+'"'+(val===i?' selected':'')+'>'+i+'</option>';
    return '<div class="ptb-field"><label>'+id+'</label><select data-pt="'+id+'" data-pk="'+c.key+'">'+
      '<option value="">\u00b7</option>'+o+'</select></div>';
  }

  var lastUsed=c.last_used_s!=null?'last '+ptbRel(c.last_used_s):'last \u2014';
  var errAge=c.last_err_age_s!=null?'err '+ptbRel(c.last_err_age_s)+' lalu':'';
  var backoff=c.backoff_level>0?' backoff L'+c.backoff_level:'';

  var h='<div class="ptb-card p'+c.tier+'" data-key="'+esc(c.key)+'">'+
    '<div class="ptb-card-top"><div class="ptb-card-title"><b>'+esc(c.provider)+' \u00b7 '+esc(c.name)+'</b>'+
    '<span class="ptb-card-id">'+esc(c.email||c.provider)+'</span></div></div>'+
    '<div class="ptb-badges">'+badges+'</div>'+
    '<div class="ptb-meta">'+usage+' <span>'+lastUsed+backoff+errAge+'</span></div>'+
    '<div class="ptb-scores">'+sel('D',c.impact)+sel('U',c.urgency)+sel('R',c.risk)+sel('E',c.effort)+'</div>'+
    next+
    '<div class="ptb-na">'+
    '<input type="text" data-pt="na" data-pk="'+c.key+'" placeholder="next action (wajib)" value="'+esc(c.next_action||'')+'">'+
    '<select data-pt="lane" data-pk="'+c.key+'"><option value="">auto</option>'+
    PTB_ORDER.map(function(l){return '<option value="'+l+'"'+(c.decision_lane===l?' selected':'')+'>'+l+'</option>';}).join('')+
    '</select></div>'+
    '<div class="ptb-act">'+
    '<button data-btn="fix" title="tandai fix now">\ud83d\udee0 Fix</button>'+
    '<button data-btn="schedule" title="jadwalkan">\u23f0 Sched</button>'+
    '<button data-btn="delegate" title="limpahkan">\ud83e\udd1d Del</button>'+
    '<button data-btn="defer" title="tunda">\ud85d\udd50 Defer</button>'+
    '<button data-btn="drop" title="nonaktifkan / hapus">\u2702 Drop</button>'+
    '<button data-btn="save" title="simpan skor + next_action + lane manual">\ud83d\udcbe simpan</button>'+
    '</div><div class="ptb-fb"></div></div>';
  return h;
}
function ptbRender(){
  var el=document.getElementById('ptb-body');
  if(!el) return;
  el.innerHTML=ptbTopBar()+ptbBoard();
  // wiring filter
  el.querySelectorAll('.ptb-filter button').forEach(function(b){
    b.addEventListener('click',function(){
      ptbFilter=b.dataset.f;
      el.querySelectorAll('.ptb-filter button').forEach(function(x){x.classList.remove('on');});
      b.classList.add('on');
      ptbRender();
    });
  });
  // wiring card inputs + tombol
  el.querySelectorAll('.ptb-card').forEach(function(cardEl){
    var pk=cardEl.dataset.key;
    var d=ptbDraft[pk]||(ptbDraft[pk]={});
    cardEl.querySelectorAll('[data-pt]').forEach(function(inp){
      var k=inp.dataset.pt;
      var cur=ptbFindCard(pk);
      var val=cur?(cur[k==='na'?'next_action':k]!==undefined?cur[k==='D'?'impact':k==='U'?'urgency':k==='R'?'risk':k==='E'?'effort':k==='na'?'next_action':k]:(k==='lane'?cur.decision_lane:null):null;
      // simple: set dari cur
      if(k==='D') val=cur?cur.impact:null;
      else if(k==='U') val=cur?cur.urgency:null;
      else if(k==='R') val=cur?cur.risk:null;
      else if(k==='E') val=cur?cur.effort:null;
      else if(k==='na') val=cur?cur.next_action:null;
      else if(k==='lane') val=cur?cur.decision_lane:null;
      if(inp.tagName==='SELECT') inp.value=val!=null?val:'';
      else inp.value=val!=null?val:'';
      inp.addEventListener('change',function(){d[k]=inp.value;});
    });
    cardEl.querySelectorAll('.ptb-act button').forEach(function(b){
      b.addEventListener('click',function(){
        var btn=b.dataset.btn;
        var d2=ptbDraft[pk]||(ptbDraft[pk]={});
        if(btn==='save'){
          savePtb(p,b);
        } else {
          d2['lane']=btn;
          d2['reason']=b.title||'';
          savePtb(p,b);
        }
      });
    });
  });
}
async function savePtb(pk,btnEl){
  var card=ptbFindCard(pk);
  if(!card) return;
  var d=ptbDraft[pk]||{};
  var body={
    provider_key:pk,
    impact:d.D!==undefined?d.D:card.impact,
    urgency:d.U!==undefined?d.U:card.urgency,
    risk:d.R!==undefined?d.R:card.risk,
    effort:d.E!==undefined?d.E:card.effort,
    next_action:d.na!==undefined?d.na:card.next_action,
    decision_lane:d.lane||null,
    override_reason:d.reason||card.override_reason||null
  };
  var fb=btnEl?btnEl.closest('.ptb-card').querySelector('.ptb-fb'):null;
  if(fb){fb.textContent='menyimpan\u2026';fb.className='ptb-fb';}
  try{
    var r=await fetch('/api/ptb',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    var j=await r.json();
    if(j.ok){
      if(fb){fb.textContent='ok'+(j.note?' \u00b7 '+j.note:'');fb.className='ptb-fb ok';}
      // refresh data
      await loadPtb();
    } else {
      if(fb){fb.textContent=j.error||'error';fb.className='ptb-fb err';}
    }
  }catch(e){
    if(fb){fb.textContent='error: '+e;fb.className='ptb-fb err';}
  }
}
async function loadPtb(){
  var el=document.getElementById('ptb-body');
  if(!el) return;
  el.innerHTML='<div class="empty">memuat\u2026</div>';
  var d=await api('/api/ptb');
  if(d.db_error){el.innerHTML='<div class="empty">DB error: '+esc(d.db_error)+'</div>';return;}
  window.PTB=d;
  document.getElementById('ts').textContent=new Date(d.timestamp*1000).toLocaleString();
  document.getElementById('db-src').textContent=d.db_source;
  ptbRender();
}
"""
