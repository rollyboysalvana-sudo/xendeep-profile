#!/usr/bin/env python3
"""Benchmark LLM models on the 9router gateway: latency + throughput (tok/s).

Handles SSE-coerced replies and reports a per-model error class instead of dying.

Usage:
    python3 benchmark-models.py                          # default candidate set
    python3 benchmark-models.py modelA modelB modelC     # explicit model ids
    python3 benchmark-models.py --profile xendeep        # other Hermes profile
    python3 benchmark-models.py --max-models 8           # limit the default set

Notes:
  * Runs SEQUENTIALLY with a small sleep — parallel sweeps cause fake 429s.
  * Benchmark single concrete models, not big combos (My-Combo times out).
"""
import re, sys, json, time, urllib.request, urllib.error, os

BASE = "http://localhost:20128/v1/chat/completions"

DEFAULT_MODELS = [
    "gemini/gemini-3.5-flash-lite",
    "gemini/gemini-3-flash-preview",
    "cbai/deepseek-v4.1-flash",
    "cbai/minimax-m3",
    "cbai/glm-5.2",
    "1Codebuddy",
]

LATENCY_PROMPT = "Ibu kota Indonesia? Hitung 17*23. Jawab sangat singkat."
THROUGHPUT_PROMPT = "Tulis paragraf sekitar 120 kata tentang manfaat olahraga pagi."


def find_api_key(profile: str) -> str:
    cfg_path = os.path.expanduser(f"~/.hermes/profiles/{profile}/config.yaml")
    cfg = open(cfg_path).read()
    m = re.search(
        r"base_url:\s*http://(?:localhost|127\.0\.0\.1):20128/v1\s*\n\s*api_key:\s*['\"]?([^'\"\n]+)",
        cfg,
    )
    if not m:
        sys.exit(f"No 20128 api_key found in {cfg_path}")
    return m.group(1).strip()


def parse_response(raw: str):
    """Parse plain JSON *or* coerced SSE (`data: {...}`) replies. Returns (text, completion_tokens)."""
    raw = raw.strip()
    if raw.startswith("data:"):
        text, ct = "", 0
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                continue
            try:
                obj = json.loads(payload)
            except Exception:
                continue
            ch = (obj.get("choices") or [{}])[0]
            text += (ch.get("delta") or {}).get("content") or ""
            if obj.get("usage"):
                ct = obj["usage"].get("completion_tokens", ct)
        return text.strip(), ct
    body = json.loads(raw)
    msg = (body.get("choices") or [{}])[0].get("message", {}) or {}
    ct = (body.get("usage") or {}).get("completion_tokens", 0)
    return (msg.get("content") or "").strip(), ct


def classify_http_error(code: int, body: str) -> str:
    """Gateway wraps real upstream codes inside 400/503 bodies — surface the real cause."""
    if code == 503:
        for real, meaning in (
            ("[402]", "402 credits (upstream balance $0)"),
            ("[403]", "403 subscription/auth (upstream plan)"),
            ("[429]", "429 rate limit (upstream)"),
        ):
            if real in body:
                return f"HTTP 503 wrapping {meaning}"
        return "HTTP 503 (service unavailable)"
    if code == 400:
        if "11102" in body or "service info not found" in body:
            return "HTTP 400 code 11102 — model id does not exist upstream"
        if "Model is unavailable" in body:
            return "HTTP 400 Model unavailable — upstream free quota exhausted"
        return "HTTP 400 (bad request)"
    if code == 429:
        if "FreeUsageLimitError" in body:
            return "HTTP 429 OpenCode free-tier cap"
        if "free-models-per-day" in body:
            return "HTTP 429 OpenRouter daily free quota"
        return "HTTP 429 rate limit"
    return f"HTTP {code}"


def call(key: str, model: str, prompt: str, max_tokens: int, timeout: int = 30):
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0,
        }
    ).encode()
    req = urllib.request.Request(
        BASE,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode()
    return time.time() - t0, raw


def bench(key: str, model: str) -> dict:
    try:
        dt1, raw1 = call(key, model, LATENCY_PROMPT, 120)
        text, _ = parse_response(raw1)
        if not text:
            return {"model": model, "err": "EMPTY response (no text emitted)"}
        dt2, raw2 = call(key, model, THROUGHPUT_PROMPT, 400, timeout=45)
        _, ct2 = parse_response(raw2)
        return {
            "model": model,
            "lat": round(dt1, 2),
            "gen": round(dt2, 2),
            "tok": ct2,
            "tps": round(ct2 / dt2, 1) if dt2 > 0 and ct2 else 0.0,
            "ans": text[:60].replace("\n", " "),
        }
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode()
        except Exception:
            detail = ""
        return {"model": model, "err": classify_http_error(e.code, detail)}
    except Exception as e:
        return {"model": model, "err": f"{type(e).__name__}"}


def main(argv):
    profile = "xendeep"
    models = []
    max_models = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--profile" and i + 1 < len(argv):
            profile = argv[i + 1]; i += 2; continue
        if a == "--max-models" and i + 1 < len(argv):
            max_models = int(argv[i + 1]); i += 2; continue
        models.append(a); i += 1

    if not models:
        models = DEFAULT_MODELS
    if max_models:
        models = models[:max_models]

    key = find_api_key(profile)
    print(f"Benchmarking {len(models)} model(s) via {BASE} (key len={len(key)})\n")

    results = []
    for n, model in enumerate(models, 1):
        results.append(bench(key, model))
        r = results[-1]
        status = r.get("err") or f"lat={r['lat']}s gen={r['gen']}s tok={r['tok']} tps={r['tps']}"
        print(f"[{n}/{len(models)}] {model:<36} {status}", flush=True)
        time.sleep(0.4)

    ok = sorted((r for r in results if "err" not in r), key=lambda r: r["lat"] + r["gen"])
    print("\n=== FASTEST FIRST (latency + generate) ===")
    print(f"{'MODEL':<36} {'LAT':>6} {'GEN':>6} {'TOK/s':>7} {'TOK':>5}  ANSWER")
    print("-" * 108)
    for r in ok:
        print(f"{r['model']:<36} {r['lat']:>5}s {r['gen']:>5}s {r['tps']:>7} {r['tok']:>5}  {r['ans']}")

    bad = [r for r in results if "err" in r]
    if bad:
        print("\n=== UNAVAILABLE ===")
        for r in bad:
            print(f"  {r['model']:<36} {r['err']}")


if __name__ == "__main__":
    main(sys.argv[1:])
