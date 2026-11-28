#!/usr/bin/env python3
"""
Penjaga Token Gateway v2.1 — watchdog model health/quota with:
  - Priority-based fallback (fastest first)
  - Hysteresis + cooldown to prevent switch thrashing
  - Respect Retry-After on 429 (don't switch if quota resets soon)
  - Pre-flight check: if default model quota/token is thin (errors or slow), skip loading and switch immediately
  - Failover recovery: promote back to faster model when healthy
  - Quiet mode for cron, state persistence
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE_URL = "http://localhost:20128/v1"
CONFIG_PATH = os.path.expanduser("~/.hermes/profiles/xendeep/config.yaml")
STATE_PATH = os.path.expanduser("~/.hermes/profiles/xendeep/state/penjaga-token.json")
HERMES_BIN = "/opt/hermes-agent/bin/hermes"

TEST_PROMPT = "Ping"
TEST_MAX_TOKENS = 5
TIMEOUT = 15

FAIL_THRESHOLD = 1  # Langsung responsif jika token/model tipis
RETRY_PROMOTE_AFTER = 1800
MAX_WAIT_RESET = 7200
COOLDOWN = 300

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


def get_api_key():
    with open(CONFIG_PATH) as f:
        cfg = f.read()
    m = re.search(r"base_url:\s*http://localhost:20128/v1\s*\n\s*api_key:\s*['\"]?([^'\"\n]+)", cfg)
    if not m:
        raise RuntimeError("api_key tidak ditemukan di config")
    return m.group(1).strip()


def parse_response(raw):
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


def is_quota_exhausted(err):
    e = err.lower()
    return any(k in e for k in ["429", "rate limit", "ratelimit", "usage limit", "quota", "credit", "insufficient", "402"])


def rank_of(model):
    try:
        return PRIORITY.index(model)
    except ValueError:
        return len(PRIORITY)


def main():
    api_key = get_api_key()
    current = get_current_default() or PRIORITY[0]
    state = load_state()
    state.setdefault("consecutive_fails", 0)
    state.setdefault("switched_at", 0)

    # Pre-flight check model default: jika token tipis / error / 429, langsung cari pengganti tanpa load lama
    ok, dt, text, err, retry_after = test_model(current, api_key)
    if ok:
        state["consecutive_fails"] = 0
        save_state(state)
        # Cek promosi balik ke model lebih cepat jika memungkinkan
        cur_rank = rank_of(current)
        if cur_rank > 0 and (time.time() - state.get("switched_at", 0)) >= RETRY_PROMOTE_AFTER:
            for cand in PRIORITY[:cur_rank]:
                if cand in KNOWN_DEAD:
                    continue
                cok, _, _, _, _ = test_model(cand, api_key)
                if cok:
                    set_default(cand)
                    state["switched_at"] = time.time()
                    save_state(state)
                    print(f"PROMOTE: {current} -> {cand} (kembali ke model lebih cepat)")
                    return 0
        return 0

    # Model default tipis / gagal / habis kuota
    state["consecutive_fails"] += 1
    save_state(state)

    if is_quota_exhausted(err) and retry_after and retry_after <= MAX_WAIT_RESET:
        return 0

    if state["consecutive_fails"] < FAIL_THRESHOLD:
        return 0

    if (time.time() - state.get("switched_at", 0)) < COOLDOWN:
        return 0

    # Cari model lain di prioritas yang sehat
    for model in PRIORITY:
        if model == current or model in KNOWN_DEAD:
            continue
        cok, _, _, cerr, _ = test_model(model, api_key)
        if cok:
            set_default(model)
            state["consecutive_fails"] = 0
            state["switched_at"] = time.time()
            save_state(state)
            print(f"SWITCH: model tipis/habis {current} -> fallback ke {model} (reason: {err})")
            return 0

    print("ALERT: Semua model cadangan gagal di-test.")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"ALERT: penjaga-token error: {e}")
        sys.exit(1)
