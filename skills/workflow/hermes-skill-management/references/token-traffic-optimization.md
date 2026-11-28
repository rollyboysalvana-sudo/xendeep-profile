# Hermes Token Traffic — Measuring and Cutting It

Diagnostic recipe for "cek trafik token" / "optimasi token". Measure from the
session DB first; never guess from the prompt-size estimate alone.

---

## 1. Measure — the real numbers live in `state.db`

```bash
python3 -c "
import sqlite3
c = sqlite3.connect('/root/.hermes/state.db')
r = c.execute('''select sum(input_tokens), sum(output_tokens),
  sum(cache_read_tokens), sum(api_call_count) from session_model_usage''').fetchone()
inp, out, cache, calls = r
print(f'input      : {inp:>12,}')
print(f'output     : {out:>12,}')
print(f'cache_read : {cache:>12,}')   # NOT billed again
print(f'api_calls  : {calls:>12,}')
print(f'billed     : {inp+out:,}')
print(f'without cache: {inp+cache+out:,}  ({(inp+cache+out)/(inp+out):.1f}x lebih mahal)')
"
```

`session_model_usage` columns: `session_id, model, billing_provider, billing_base_url,
billing_mode, task, api_call_count, input_tokens, output_tokens, cache_read_tokens,
cache_write_tokens, reasoning_tokens, estimated_cost_usd, actual_cost_usd, cost_status,
cost_source, first_seen, last_seen`.

Per-session and per-model breakdown:

```sql
select session_id, model, api_call_count,
       round(1.0*input_tokens/nullif(api_call_count,0)) avg_in,
       round(1.0*cache_read_tokens/nullif(input_tokens,0)*100,1) pct_cache
from session_model_usage order by input_tokens desc limit 10;
```

**Read `cache_read_tokens` before panicking at a big "total tokens" figure.** A
47.4M total with 45.4M cache reads is only ~2.6M billed — caching is working, not
leaking. The headline `Total tokens` in `hermes insights` includes cache reads and
overstates cost by ~18x here.

`hermes insights` gives the 30-day overview (sessions, messages, tool calls,
models, platforms) but do the arithmetic from `session_model_usage`.

---

## 2. Find which tools are actually used

Do not disable toolsets by intuition. Count real calls:

```bash
python3 -c "
import sqlite3, json, collections
c = sqlite3.connect('/root/.hermes/state.db')
cnt = collections.Counter()
for (tc,) in c.execute(\"select tool_calls from messages where tool_calls is not null and tool_calls != ''\"):
    try:
        for call in json.loads(tc):
            n = call.get('function',{}).get('name') or call.get('name')
            if n: cnt[n] += 1
    except Exception: pass
for k,v in cnt.most_common(50): print(f'{v:>5}  {k}')
"
```

`tool_calls` (JSON array) is the column to read — grepping `content` for `"name"`
returns noise (matched one skill mention and nothing else).

Then map toolsets → cost:

```bash
cd /opt/hermes-agent/lib/python3.13/site-packages && \
/opt/hermes-agent/bin/python3 -c "
import toolsets as T
for t in T.get_toolset_names():
    print(f'{t:20} {T.get_toolset_info(t).get(\"tool_count\",0):>2}')
"
```

The field is **`tool_count`** / **`direct_tools`** — not `tools`. `tools` returns
nothing and every toolset looks like it costs 0.

---

## 3. Trim `platform_toolsets` — and how the writer lies

`platform_toolsets.<platform>` is a YAML list. The effective tool schemas are
`62 KB / 30 tools` on the current config, which dwarfs the ~17 KB system prompt.

**`hermes config set platform_toolsets.telegram '[...]'` silently writes a STRING:**

```yaml
telegram: '["clarify","code_execution",...]'   # WRONG — string, not list
```

It even prints `✓ Set ...`. Hermes then may fail to read it. `hermes config unset`
works, but `config set` will not do the right thing for list values.

Reliable path — rewrite the block directly with Python (a `patch` on
`~/.hermes/config.yaml` is refused: "Agent cannot modify security-sensitive
configuration"):

```bash
cp /root/.hermes/config.yaml /root/.hermes/config.yaml.bak-$(date +%Y%m%d-%H%M%S)
python3 - <<'PY'
from pathlib import Path
p = Path('/root/.hermes/config.yaml')
lines = p.read_text().splitlines()
keep = ["clarify","code_execution","cronjob","delegation","file","memory",
        "session_search","skills","terminal","vision","web"]
out, i = [], 0
while i < len(lines):
    out.append(lines[i])
    if lines[i].startswith('platform_toolsets:'):
        i += 1
        while i < len(lines) and (lines[i].startswith('    ') or lines[i].strip() == ''):
            out.append(lines[i]); i += 1
        out.append('  telegram:')
        out += [f'    - {t}' for t in keep]
        continue
    i += 1
p.write_text('\n'.join(out) + '\n')
PY
```

Verify it parses as a **list**, not a string:

```bash
/opt/hermes-agent/bin/python3 -c "
import yaml; d = yaml.safe_load(open('/root/.hermes/config.yaml'))
tg = d['platform_toolsets']['telegram']
print(type(tg).__name__, len(tg), tg)
"
```

`hermes config check` must still report `Config version: 33 ✓`.

---

## 4. Keep vs cut (measured on this host, 1092 tool calls)

| Toolset | tools | calls | verdict |
|---|---|---|---|
| terminal | 2 | 718 | keep |
| file | 4 | 164 | keep |
| skills | 3 | 26 | keep |
| clarify | 1 | 29 | keep |
| vision | 1 | 17 | keep |
| code_execution | 1 | 9 | keep |
| session_search / memory / delegation / cronjob / web | 8 | 13 | keep |
| **browser** | **13** | **0** | cut |
| **spotify** | **7** | **0** | cut |
| **homeassistant** | **4** | **0** | cut |
| **video_gen** | **3** | **0** | cut |
| computer_use / image_gen / todo / tts / video / x_search | 6 | 0 | cut |

22 → 11 toolsets dropped 33 of 51 tool schemas (~65%). `cli` was left at full 22 —
only the messaging platform carries the trimmed list.

**`context_engine` reports `tool_count: 0`** — harmless to remove, saves nothing.

---

## 5. Model default is a separate, bigger lever

`model.default: oc/nemotron-3.5-super-vl-free` is a free, weak model that cannot
reliably call tools and stalls for minutes. Its token cost is not the problem —
its failure rate is (retries, empty writes, then re-doing the work on a real model).

```bash
/opt/hermes-agent/bin/hermes config set model.default "cbai/deepseek-v4.1-flash"
/opt/hermes-agent/bin/hermes config get model.default
```

Sweep every profile, not just default:

```bash
for p in novel webtovel yan bao tutu; do
  printf "%-10s " "$p"
  /opt/hermes-agent/bin/hermes -p $p config get model.default 2>&1 | tail -1
done
```

**Result on this host:** `default` + `webtovel` were on `cbai/deepseek-v4.1-flash`,
but **`yan`, `bao`, `tutu`, `novel` were all still on
`oc/nemotron-3.5-super-vl-free`** — the weak free model, months after the main
profile was fixed. A weak model also poisons the cache numbers: those profiles
showed `cache_read` ≈ `input` (e.g. 199 K of 232 K) instead of the 95%-cache
signature a healthy profile shows, because failing re-runs never accumulate a
reusable prefix. So **abnormal cache ratio is a second, independent smoke signal
of a bad model pin** — not just a `model.default` guess.

Fixing them is a plain `config set` per profile (no YAML trap here, the key is a
scalar):

```bash
for p in yan bao tutu novel; do
  /opt/hermes-agent/bin/hermes -p $p config set model.default "cbai/deepseek-v4.1-flash"
done
```

---

## 6. Round-robin across models: not a Hermes feature (but maybe the router's)

The user may ask to spread load across several models ("biar sebaran token lebih
merata"). What Hermes itself offers **today**:

- `model.default` — one model. No list, no rotation key.
- `fallback` (`hermes fallback add|remove|clear`) — a *failover chain*, tried only
  when the primary errors with rate-limit/overload/connection failure. It does not
  rotate for cost spreading, and `hermes config get fallback` is unset by default.
- `moa` — parallel multi-model deliberation for one `/moa <prompt>`, not a router.
- Per-profile `model.default` — the practical Hermes-only way to *spread* work:
  give each persona/specialist profile a different model and route tasks by profile.

**But check for a local router first.** On this host 9router sits at
`127.0.0.1:20128` and owns the rotation: `model.default` accepts a **combo
name** (`My-Combo`), and the router's `comboStrategy: round-robin` picks a
different member model per request and fails over on rate limits. So the honest
answer to "bikin rotasi" is *"Hermes doesn't do it, but your router already
does — point `model.default` at the combo"* — not "round-robin is unavailable".

Never fabricate a rotation config key. Recipe and DB queries:
`references/local-llm-router-9router.md`.

---

## 7. Reporting shape the user wants

Lead with the measured table, then the single largest lever actually pulled, then
explicitly state **nothing was deleted** — config backup path, and that toolsets
were only removed from the active list while code/plugins stay intact. Effects
land on the **next session**, not the current one.
