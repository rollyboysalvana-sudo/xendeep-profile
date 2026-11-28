# Per-Assistant Activity Reports — All Hermes Profiles

Recipe for "apa yang dikerjakan satu hari ke belakang, list dan analisa",
"lakukan ini setiap jam N", and "lakukan hal yang sama buat semua asisten".

The deliverable is **one PDF + a short analysis** per assistant, scheduled.
The work is data extraction across N profile databases, not prose.

---

## 1. Where per-profile history lives

Every profile has its **own** `state.db` — the default profile's DB does not
contain the others:

| Profile | DB path |
|---|---|
| default (Zork) | `~/.hermes/state.db` |
| any named profile | `~/.hermes/profiles/<name>/state.db` |

Verify all exist before writing code:

```bash
for p in webtovel yan bao tutu novel; do
  d=/root/.hermes/profiles/$p
  printf "%-10s " "$p"
  if [ -f "$d/state.db" ]; then echo "ada ($(du -h $d/state.db | cut -f1))"; else echo "TIDAK ADA"; fi
done
```

Size is a proxy for activity — a 296 KB DB means the profile was barely used.

---

## 2. Schema of `messages` (39 columns; these are the ones you need)

```
id, session_id, role, content, tool_call_id, tool_calls, tool_name,
effect_disposition, timestamp, token_count, finish_reason, reasoning,
reasoning_content, reasoning_details, codex_reasoning_items,
codex_message_items, platform_message_id, observed, active, compacted, api_content
```

- `role` in `user|assistant|tool|system`
- `tool_calls` is a **JSON array** (may be `''` or NULL) — the only reliable
  source for which tool ran. `tool_name` is mostly empty for assistant rows.
- `timestamp` is unix epoch **UTC** (server clock is UTC; WIB = UTC+7)

Token per model/session: `session_model_usage`
(`input_tokens, output_tokens, cache_read_tokens, api_call_count`).

---

## 3. Filtering user requests — the noise problem

A raw `role='user'` scan is useless: injected notifications land in the same
column. In a 24 h window on this host, **~50% of "user" rows were system
notifications**, and the same human message often appears twice.

Skip content starting with any of:

```
[IMPORTANT          (background process / watch-pattern delivery)
[CONTEXT COMPACTION (compaction summary)
[PRIOR CONTEXT      (handoff header)
[System note        (gateway restart notices)
[ASYNC              (delegation batch results)
```

Dedupe exact duplicates when tallying — the CLI double-logs some prompts.

---

## 4. Per-profile script vs. all-profile script

Two scripts, not one with a flag, because the report layouts differ:

- `scripts/rangkum_aktivitas.py` — one profile. Selects the DB by
  `HERMES_PROFILE` env var, falling back to `~/.hermes/state.db`:

  ```python
  DB_DEFAULT = Path.home() / ".hermes" / "state.db"
  _prof = os.environ.get("HERMES_PROFILE", "").strip()
  DB = (Path.home() / ".hermes" / "profiles" / _prof / "state.db"
        if _prof else DB_DEFAULT)
  ```

  Open read-only so a running gateway is never disturbed:
  `sqlite3.connect(f"file:{DB}?mode=ro", uri=True)`.

- `scripts/rangkum_semua.py` — hardcoded `PROFIL` list of
  `(slug, display_name, db_path)` tuples, loops all, returns one dict.
  A profile whose DB is missing must return `{"error": ...}` per entry, not
  abort the whole report.

PDF builders mirror the same split: `buat_laporan_aktivitas.py` (one) and
`buat_laporan_semua.py` (all, adds a combined summary table then one section
per assistant).

---

## 5. Scheduling N reports at the same hour

`cronjob action='create'` one job per assistant, all `0 4 * * *` (11:00 WIB),
each prompt hardcoding its own `HERMES_PROFILE`:

```
1. cd /root && HERMES_PROFILE=yan /root/.venv-pdf/bin/python /root/buat_laporan_aktivitas.py 2>&1 | tail -1
   -> "OK /root/laporan-aktivitas-YYYYMMDD-HHMM.pdf"
2. cd /root && HERMES_PROFILE=yan /root/.venv-pdf/bin/python /root/rangkum_aktivitas.py
3. analyse, then reply with `MEDIA:<exact path from step 1>` + 6-12 lines
```

Prompt rules that matter:

- Tell it to echo the **exact path from step 1** into `MEDIA:` — never
  reconstruct a filename from `date`, which drifts by a minute.
- Forbid invented numbers: "semua angka harus dari output langkah 2".
- Give each persona a **role-specific analysis lens** (Yan = is his contrarian
  argument productive; Bao = what ideas emerged; Tutu = is his market judgement
  useful) instead of one generic prompt — otherwise six identical reports.
- Handle the empty case explicitly: "kalau sepi (0 sesi), bilang 'X tidak dipakai
  24 jam terakhir'" — a silent profile is a finding, not a failure.
- `enabled_toolsets: ["terminal","file"]` only. These jobs need nothing else.

Also create one **combined** job (`rangkum_semua.py`) when the user says "semua
asisten" — one 18-page PDF where they can compare spend side by side beats six
separate attachments.

**Test with `cronjob action='run' <job_id>` immediately.** Every one of these
jobs returns `last_status: ok` in the create response, which only means the
scheduler accepted them.

---

## 6. reportlab pitfall — double-wrapped Paragraph

A table helper that does `Paragraph(str(cell))` will explode when the caller
already built `Paragraph` objects:

```
TypeError: Paragraph.split() missing 1 required positional argument: 'availHeight'
```

Guard for it instead of normalising the callers:

```python
def daftar(rows, widths):
    data = []
    for r in rows:
        data.append([c if isinstance(c, Paragraph) else Paragraph(str(c), S["mono"])
                     for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
```

---

## 7. Verify the PDF before reporting success

A built file proves nothing. Check page count and that every section rendered:

```bash
python3 -c "
from pypdf import PdfReader
r = PdfReader('<path>')
print('halaman:', len(r.pages))
for i in range(len(r.pages)):
    print(f'p{i+1}:', r.pages[i].extract_text()[:90].replace(chr(10),' '))
"
```

Expect one page per assistant plus a summary page. If a persona's page is
missing, its DB errored — surfaced in the profile dict, not in the PDF build.

---

## 8. Reporting shape

Per assistant: sessions, user requests, tool calls, token in/out/cache, model.
Then name the outlier explicitly — "Xiaochen produced 521 K output tokens
because she wrote 26 chapters" is analysis; a bare table is not.

End with the actionable finding, e.g. "4 of 6 profiles still pinned to the weak
free model" — cross-link to §5 of
`references/token-traffic-optimization.md` for the fix.
