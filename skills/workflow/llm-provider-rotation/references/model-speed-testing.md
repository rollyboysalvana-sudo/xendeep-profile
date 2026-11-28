# Model Speed Testing — OpenRouter & local 9router

Technique for benchmarking model speed before picking a default. Learned 2026-11-26; extended 2026-11-27 with a two-metric method, SSE-response parsing, sequential-sweep rule, and a full error taxonomy.

## Where the benchmark credentials live

- Active profile: `cat ~/.hermes/active_profile` → e.g. `xendeep`.
- API key: `custom_providers[*].api_key` inside `~/.hermes/profiles/<profile>/config.yaml` — extract with regex (`base_url: ...20128/v1` followed by `api_key: ...`). `auth.json` stores only a sha256 fingerprint, never the key itself.
- `GET /v1/models` on the gateway is open (no auth); only `/v1/chat/completions` needs the key.

## Core method: measure TWO metrics, not one

Round-trip latency alone (the old `max_tokens=10` method) hides 4x differences in generation speed between models with similar latency. Always run both passes:

1. **Latency** — time-to-full-answer on a short prompt: `"Ibu kota Indonesia? Hitung 17*23. Jawab sangat singkat."`, `max_tokens=120`.
2. **Throughput** — tok/s on a long generation: `"Tulis paragraf 120–150 kata tentang X."`, `max_tokens=350–500`; `tok/s = completion_tokens / seconds`.

```python
import re, json, urllib.request, time

cfg = open('/root/.hermes/profiles/xendeep/config.yaml').read()
key = re.search(r"base_url:\s*http://localhost:20128/v1\s*\n\s*api_key:\s*['\"]?([^'\"\n]+)", cfg).group(1).strip()
BASE = "http://localhost:20128/v1/chat/completions"

def parse_response(raw):          # handles plain JSON *and* coerced-SSE replies
    raw = raw.strip()
    if raw.startswith("data:"):   # gateway forced streaming on a non-stream request
        text, ct = "", 0
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            try: obj = json.loads(line[5:])
            except Exception: continue
            ch = (obj.get("choices") or [{}])[0]
            text += (ch.get("delta") or {}).get("content") or ""
            if obj.get("usage"): ct = obj["usage"].get("completion_tokens", ct)
        return text, ct
    body = json.loads(raw)
    msg = (body.get("choices") or [{}])[0].get("message", {}) or {}
    return (msg.get("content") or "").strip(), (body.get("usage") or {}).get("completion_tokens", 0)

def call(model, prompt, max_tokens=120, timeout=30):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": max_tokens, "temperature": 0}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode()
    dt = time.time() - t0
    text, ct = parse_response(raw)
    return dt, ct, text

# per model: latency pass -> throughput pass, SEQUENTIALLY with 0.3-0.5s sleep between models
```

## The SSE trap — JSONDecodeError does NOT mean the model is dead

Several upstream families (observed: every `gemini/*` id on this gateway) return SSE `data: {...chunk...}` streams even though the request never set `"stream": true`. Plain `json.loads(raw)` then fails with `Expecting value: line 1 column 1 (char 0)` and the model gets wrongly discarded as broken. In the 2026-11-27 sweep, every "JSONDecodeError" model turned out alive — `gemini/gemini-3.5-flash-lite`, misparsed as broken in pass 1, was the fastest model on the entire gateway once its SSE reply was parsed (139 tok/s).

## Benchmark sequentially — parallel sweep poisons results

`ThreadPoolExecutor(max_workers=6–8)` firing simultaneous first-hits across models produced mass HTTP 429 on models that run perfectly one-by-one (confirmed: the same `oc/*` and combo models that 429'd in parallel succeeded sequentially). Old advice "test in parallel for a quick sweep" is amended: parallel is acceptable only for a coarse alive/dead probe; timing must be sequential with 0.3–0.5s between calls.

## Error taxonomy (2026-11-27, direct HTTP tests against 9router)

| Symptom | True meaning | Action |
|---|---|---|
| `JSONDecodeError` when parsing reply | Gateway coerced the reply into SSE streaming | Parse SSE — model is alive |
| HTTP **503** whose body contains `[402]` / `[403]` / `[429]` | Gateway wraps the REAL upstream code as 503 | Read the body: 402 = credits (Cline $0.00), 403 = subscription/auth (Kimi Code plan, gemini-cli token), 429 = rate limit |
| HTTP **400** `"Upstream request failed: Model is unavailable"` | Auth OK; upstream free tier exhausted | Not stolen-key, not local misconfig |
| HTTP **400** code `11102` `"model [...] service info not found"` | Model id does not exist upstream | Dead name — drop from combos (observed: `cbai/deepseek-v4-pro`, `cbai/glm-5.0-turbo`) |
| HTTP **429** `FreeUsageLimitError` (`oc/*` ids) | OpenCode free-tier cap reached | Wait for reset / subscribe to OpenCode Go |
| HTTP **429** `free-models-per-day` (openrouter `:free`) | OpenRouter daily free quota exhausted | Add credits or wait |
| **TimeoutError ≥30s** (`My-Combo`, `combo-text`) | Combo router overhead / upstream hang | Benchmark concrete single models, never big combos |

## Results observed (2026-11-26) — latency-only method

**Local 9router (127.0.0.1:20128)** — fast + reliable:
- `oc/deepseek-v4.1-flash-free` — **1.44s**, returned `'OK'` ✅ (best of that sweep)
- `oc/nemotron-3.5-lightning-free` — 0.63s but empty content
- `oc/flint-40b-free` — 0.81s but empty content
- `oc/mimo-v2.6-flash-free` — 2.22s, empty content
- some `cl/*` models — 503

> Empty content but no error = model answered with whitespace/`<thinking>` only. Prefer one that actually emits text.

**OpenRouter `:free` models** — shared-quota 429 under any real load; not a viable primary fast lane.

## Results observed (2026-11-27) — two-metric method, sequential

| Model | Latency | Throughput | Notes |
|---|---|---|---|
| `gemini/gemini-3.5-flash-lite` | **1.0s** | **139 tok/s** | ⭐ fastest on gateway; 1M ctx; SSE reply |
| `gemini/gemini-3-flash-preview` | 1.7s | 133 tok/s | near-tie; 1M ctx; SSE reply |
| `cbai/deepseek-v4.1-flash` | 1.3s | 61–90 tok/s | best non-Gemini; stable across runs; 1M ctx |
| `1Codebuddy` | 1.2–1.5s | 34–43 tok/s | sometimes narrates reasoning instead of answering |
| `cbai/minimax-m3` | 1.7–2.1s | 38–40 tok/s | |
| `cbai/glm-5.2` | 1.5–1.8s | 35–39 tok/s | 1M ctx |
| `combo-programming` | 1.8–10.7s | 32–57 tok/s | latency erratic run-to-run |
| `My-Combo` | timeout ≥30s | — | unusable for speed work that day |

Defaults picked from this sweep: fast lane `gemini/gemini-3.5-flash-lite`; balanced quality+speed `gemini/gemini-3-flash-preview`; non-Gemini fallback `cbai/deepseek-v4.1-flash`. Unavailable that day for quota/auth reasons (not model quality): `cl/*` 402 credits, `oc/*` 429 free cap, `kimi/kimi-k3` 403 subscription, `gc/*` + `ag/*` 403 upstream auth, `mmg/*` 503.

## Standing pitfalls (2026-11-26, still valid)

1. **`404 Not Found` = wrong model id, NOT auth failure.** The list of model ids changes frequently. Don't guess names; fetch the live list first (`GET https://openrouter.ai/api/v1/models`, filter `:free`). 404 → model name wrong (key fine); 401/403 → key actually bad.
2. **Key present but stdout shows `***` or masked.** `execute_code`/`terminal` redact secrets in stdout. Seeing `key: ***` does NOT mean the key is missing — don't conclude "no auth"; use the 404-vs-401/403 distinction.
3. **Reading `/root/.hermes/.env` directly is blocked** by Hermes (credential store). Grep for the var name in `terminal` works, and `hermes status` shows `✓ OpenRouter` if set. For the 9router benchmark key, use the profile `config.yaml` path above.
4. **Don't thrash the default model** trying to outrun slowness — pick one proven-fast default, set it via `hermes config set model.default <id>`, verify with `hermes config get model.default`. Force one call via `hermes -m <id> -z "prompt"`.
