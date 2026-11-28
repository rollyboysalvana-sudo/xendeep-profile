#!/usr/bin/env python3
"""
Penjaga Token Gateway v2 — watchdog 模型 health/quota with:
  - Priority-based fallback (fastest first)
  - Hysteresis + cooldown to prevent switch thrashing
  - Respect Retry-After on 429 (don't switch if quota resets soon)
  - Failover recovery: if the current model is slow/unhealthy, try to PROMOTED
    back to a faster one
  - Quiet mode for cron: stdout only on actionable events
  - State file to track switches across runs

Exit codes:
  0  = healthy (silent in quiet mode)
  0  = switched (prints SWITCH: ...)
  1  = all models failed (prints ALERT: ...)
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

# ---------------------------------------------------------------- konfigurasi
BASE_URL = "http://localhost:20128/v1"
CONFIG_PATH = os.path.expanduser("~/.hermes/profiles/xendeep/config.yaml")
STATE_PATH = os.path.expanduser("~/.hermes/profiles/xendeep/state/penjaga-token.json")
HERMES_BIN = "/opt/hermes-agent/bin/hermes"

TEST_PROMPT = "Ibu kota Indonesia? Jawab singkat."
TEST_MAX_TOKENS = 20
TIMEOUT = 25

# Berapa kali gagal berturut-turut sebelum switch (anti noise)
FAIL_THRESHOLD = 2
# Berapa lama model lambat dicoba dipromosikan kembali (detik)
RETRY_PROMOTE_AFTER = 1800
# Kalau quota habis tapi akan reset dalam <= ini, jangan switch, tunggu saja
MAX_WAIT_RESET = 7200  # 2 jam
# Berapa lama cooldown setelah switch (anti oscillate)
COOLDOWN = 900  # 15 menit

# Prioritas: tercepat -> terlambat
PRIORITY = [
    "gemini/gemini-3.5-flash-lite",
    "gemini/gemini-3-flash-preview",
    "cbai/deepseek-v4.1-flash",
    "combo-programming",
    "cbai/glm-5.2",
    "cbai/minimax-m3",
    "1Codebuddy",
    "My-Combo",
]

# Model yang JOBS di gateway saat ini (ag/* & openrouter free sudah 429/timeout)
KNOWN_DEAD = {
    "ag/gemini-3.8-flash",
    "ag/gemini-3.7-flash",
    "openrouter/openrouter/free",
    "combo-free",
    "oc/seaglass-alpha-free",
}

VERBOSE = "--verbose" in sys.argv
QUIET = "--quiet" in sys.argv


def log(msg):
    if VERBOSE:
        print(msg)


# ------------------------------------------------------------------ state io
def load_state():
    try:
        with open(STATE_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    try:
        os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
        tmp = STATE_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp, STATE_PATH)
    except Exception as e:
        log(f"state save failed: {e}")


# ------------------------------------------------------------- gateway calls
def get_api_key():
    with open(CONFIG_PATH) as f:
        cfg = f.read()
    m = re.search(
        r"base_url:\s*http://localhost:20128/v1\s*\n\s*api_key:\s*['\"]?([^'\"\n]+)", cfg
    )
    if not m:
        raise RuntimeError("api_key tidak ditemukan di config")
    return m.group(1).strip()


def parse_response(raw):
    """Handle JSON plain dan SSE streaming."""
    raw = raw.strip()
    if raw.startswith("data:"):
        text = ""
        for line in raw.split("\n"):
            line = line.strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                continue
            try:
                obj = json.loads(data)
            except Exception:
                continue
            ch = (obj.get("choices") or [{}])[0]
            text += (ch.get("delta") or {}).get("content") or ""
        return text
    body = json.loads(raw)
    msg = (body.get("choices") or [{}])[0].get("message", {}) or {}
    return msg.get("content") or ""


def test_model(model, api_key):
    """Return (ok, latency, text, error, retry_after)."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": TEST_PROMPT}],
        "max_tokens": TEST_MAX_TOKENS,
        "temperature": 0,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read().decode()
        dt = time.time() - t0
        text = parse_response(raw)
        return bool(text.strip()), dt, text, "", None
    except urllib.error.HTTPError as e:
        dt = time.time() - t0
        try:
            detail = e.read().decode()[:160]
        except Exception:
            detail = ""
        ra = e.headers.get("retry-after")
        try:
            ra = int(ra) if ra else None
        except (TypeError, ValueError):
            ra = None
        return False, dt, "", f"HTTP {e.code} {detail}", ra
    except Exception as e:
        dt = time.time() - t0
        return False, dt, "", f"{type(e).__name__}: {str(e)[:80]}", None


def get_current_default():
    env = os.environ.copy()
    env.setdefault("HERMES_PROFILE", "xendeep")
    try:
        out = subprocess.run(
            [HERMES_BIN, "config", "get", "model.default"],
            capture_output=True, text=True, timeout=10, check=True, env=env,
        )
        return out.stdout.strip() or None
    except Exception:
        return None


def set_default(model):
    env = os.environ.copy()
    env.setdefault("HERMES_PROFILE", "xendeep")
    subprocess.run(
        [HERMES_BIN, "config", "set", "model.default", model],
        capture_output=True, timeout=10, check=True, env=env,
    )


# ------------------------------------------------------------------ helpers
def is_quota_exhausted(err):
    """Bedakan error 'kuota habis' dari error lain (timeout, 500, dll)."""
    e = err.lower()
    return any(
        k in e
        for k in [
            "429", "rate limit", "ratelimit", "usage limit",
            "quota", "credit", "insufficient", "freeregistration",
            "payment required", "402",
        ]
    )


def rank_of(model):
    try:
        return PRIORITY.index(model)
    except ValueError:
        return len(PRIORITY)


# -------------------------------------------------------------------- main
def main():
    api_key = get_api_key()
    current = get_current_default() or PRIORITY[0]
    state = load_state()
    state.setdefault("consecutive_fails", 0)
    state.setdefault("switched_at", 0)
    state.setdefault("last_switch_from", None)
    state.setdefault("last_switch_reason", None)

    # ---- 1. Test model default saat ini
    ok, dt, text, err, retry_after = test_model(current, api_key)
    if ok:
        state["consecutive_fails"] = 0
        state["current_healthy"] = current
        save_state(state)

        # ---- 1b. Failover recovery: coba promosikan kembali ke model lebih cepat
        cur_rank = rank_of(current)
        if cur_rank > 0:
            last_switch = state.get("switched_at", 0)
            cooled = (time.time() - last_switch) >= RETRY_PROMOTE_AFTER
            if cooled:
                for cand in PRIORITY[:cur_rank]:
                    if cand in KNOWN_DEAD:
                        continue
                    cok, cdt, _, cerr, _ = test_model(cand, api_key)
                    if cok:
                        set_default(cand)
                        state["switched_at"] = time.time()
                        state["last_switch_from"] = current
                        state["last_switch_reason"] = "promote-back-to-faster"
                        save_state(state)
                        print(
                            f"PROMOTE: model={current} -> model={cand} "
                            f"(reason: kembali ke model lebih cepat, lat {cdt:.2f}s)"
                        )
                        return 0
                    log(f"  promote-skip: {cand} err={cerr}")

        if VERBOSE:
            print(f"OK: model={current} lat={dt:.2f}s ans={text.strip()[:40]}")
        return 0

    # ---- 2. Model default gagal
    state["consecutive_fails"] += 1
    save_state(state)
    log(f"FAIL[{state['consecutive_fails']}]: model={current} err={err}")

    # 2a. Kuota habis tapi akan reset cepat -> tunggu, jangan switch
    if is_quota_exhausted(err) and retry_after and retry_after <= MAX_WAIT_RESET:
        hours = round(retry_after / 3600, 1)
        if VERBOSE:
            print(f"WAIT: quota habis, reset dalam {hours} jam — tidak switch")
        return 0

    # 2b. Noise filter: butuh beberapa kegagalan berturut-turut
    if state["consecutive_fails"] < FAIL_THRESHOLD:
        if VERBOSE:
            print(f"RETRY: gagal {state['consecutive_fails']}/{FAIL_THRESHOLD}, tunggu konfirmasi")
        return 0

    # 2c. Cooldown anti-oscillate
    last_switch = state.get("switched_at", 0)
    if (time.time() - last_switch) < COOLDOWN:
        if VERBOSE:
            print("COOLDOWN: baru switch sebelumnya, tunggu")
        return 0

    # ---- 3. Fallback ke model cadangan
    for model in PRIORITY:
        if model == current or model in KNOWN_DEAD:
            continue
        ok, dt, text, err2, ra2 = test_model(model, api_key)
        if ok:
            set_default(model)
            state["consecutive_fails"] = 0
            state["switched_at"] = time.time()
            state["last_switch_from"] = current
            state["last_switch_reason"] = err
            save_state(state)
            print(f"SWITCH: model={current} -> model={model} (reason: {err})")
            return 0
        log(f"  SKIP: {model} err={err2}")
        time.sleep(0.3)

    # ---- 4. Semua gagal
    print("ALERT: all models failed - butuh intervensi manual (cek kredit/rate-limit gateway)")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:
        print(f"ALERT: penjaga-token error: {type(e).__name__}: {e}")
        sys.exit(1)
