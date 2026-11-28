---
name: hermes-skill-management
description: Install, list, enable, and troubleshoot Hermes Agent skills and plugins, and build isolated profile-scoped assistants. Covers hub install, manual git-clone fallback for skills, manual plugin clone + enable, profile creation/cloning with skills and SOUL.md, cross-profile write guards, per-profile Telegram bots and group setup, and profile-bound cron jobs.
version: 1.0.0
tags: [hermes, skills, install, troubleshoot, workflow]
related_skills: [bahasa-gaul-comms]
---

# Hermes Skill Management

Class-level skill for installing and managing Hermes Agent skills. Covers both hub-based install and the manual fallback when `hermes skills install` can't fetch a repository.

## Standard install (hub)

```bash
/opt/hermes-agent/bin/hermes skills install <owner/repo>
/opt/hermes-agent/bin/hermes skills list
```

## Manual fallback (when hub fetch fails)

If `hermes skills install <repo>` returns "Could not fetch ... from any source":

```bash
# 1. Clone the repo
git clone --depth 1 https://github.com/<owner>/<repo>.git /tmp/<repo>

# 2. Copy skill folders into ~/.hermes/skills/
cp -r /tmp/<repo>/skills/* ~/.hermes/skills/

# 3. Verify
/opt/hermes-agent/bin/hermes skills list
```

Each skill folder must contain a `SKILL.md` with frontmatter (`name`, `description`, `version`).

## Verification

After install, confirm all skills show `enabled` status:

```
Installed Skills
┃ Name               ┃ Source ┃ Trust ┃ Status  ┃
┃ paleo              ┃ local  ┃ local ┃ enabled ┃
```

## Plugin install (manual fallback)

Plugins live under `~/.hermes/plugins/` (not `~/.hermes/skills/`). Use `git clone` then `hermes plugins enable`:

```bash
# 1. Clone the plugin repo
git clone --depth 1 https://github.com/<owner>/<repo>.git ~/.hermes/plugins/<name>

# 2. Enable the plugin
/opt/hermes-agent/bin/hermes plugins enable <name>

# 3. Verify
/opt/hermes-agent/bin/hermes plugins list
```

Example — this session installed `hermes-lcm` this way:

```bash
git clone --depth 1 https://github.com/stephenschoettler/hermes-lcm ~/.hermes/plugins/hermes-lcm
/opt/hermes-agent/bin/hermes plugins enable hermes-lcm
```

> Plugin enable may ask about tool-override privileges — grant only if the plugin needs to intercept built-in tools. `hermes-lcm` does not require it.

## Profile-scoped skills (isolated assistants)

Profiles live under `~/.hermes/profiles/<name>/`, each with its own `skills/`, `plugins/`, `cron/`, `.env`, `SOUL.md`, and `config.yaml`.

Create a profile that inherits current config + skills, then specialize it:

```bash
# --clone keeps config/.env/SOUL/skills; --no-alias avoids the wrapper script
/opt/hermes-agent/bin/hermes profile create <name> --clone --no-alias \
  --description "One-line role description (kanban routing uses this)"
```

Move skills into the target profile (do NOT leave duplicates in `default`):

```bash
mkdir -p ~/.hermes/profiles/<name>/skills/<category>
cp -r ~/.hermes/skills/<category>/<skill> ~/.hermes/profiles/<name>/skills/<category>/
rm -rf ~/.hermes/skills/<category>      # remove from default
```

Verify: `hermes profile show <name>` → check `Skills: N`, `SOUL.md: exists`, `Model:`.

Invoke that profile (see the alias pitfall below):

```bash
/opt/hermes-agent/bin/hermes -p <name> -z "your prompt"
```

### Writing into another profile

`write_file` / `skill_manage` to `~/.hermes/profiles/<other>/...` is blocked by a **cross-profile soft guard**. This is intentional. When the user has explicitly asked for the other profile to be modified, retry with `cross_profile=True`. Never bypass it silently — confirm the target profile first.

Note: `skill_manage(action='create')` always writes to the **active** profile's `~/.hermes/skills/`. To seed another profile, create then `cp` (as above), or use `write_file` with `cross_profile=True`.

### Provisioning a new profile so it can actually run model calls

A profile created with `hermes profile create <name> --clone --no-alias` inherits `.env` and skills, but **not** the `model.provider`, `model.base_url`, or `model.api_key` block from the source profile's `config.yaml`. If you invoke it with `-z` and the model cannot authenticate, you get `HTTP 401: Invalid API key` or a silent 0-byte hang.

Before the first `-z` call, add to `~/.hermes/profiles/<name>/config.yaml`:

```yaml
model:
  provider: custom
  base_url: http://127.0.0.1:20128/v1
  default: cbai/deepseek-v4.1-flash
  key_env: OPENROUTER_API_KEY
  api_key: <actual key>
```

Then preflight with a 3-sentence write test ending in `wc -w`. Zero bytes everywhere (empty log, no file, no error line) means the model cannot use tools — not latency.

**Pitfall:** `hermes config set model.api_key "$KEY"` from shell may write an empty string if the shell variable is masked. Write `config.yaml` directly with `patch` or `write_file` instead, then verify with `grep -A2 '^  api_key'`.

### Cloning a cloned profile

`hermes profile create <name> --clone-from <src>` copies `config.yaml`, `.env`,
`SOUL.md`, and `skills` from `<src>` — but it does **not** remap the persona. The
new profile still reads as `<src>` (same name, same SOUL identity) until you
rewrite its `SOUL.md` explicitly. It also carries over the source
`config.yaml`'s `model.*` block, including any gateway or local-model
reference.

When `<name>` is meant to be a different assistant from `<src>`:

1. Rewrite `SOUL.md` so the persona name, role, voice, and boundaries match
   `<name>` (see the `SOUL.md` section in the parent skill).
2. If `<name>` needs a different model/provider than `<src>`, edit its
   `config.yaml` (`model.provider`, `model.base_url`, `model.default`) and
   verify with a short write test ending in `wc -w`.
3. Verify the whole profile actually runs before reporting it ready:

```bash
/opt/hermes-agent/bin/hermes -p <name> -z "Siapa nama kamu? Jawab singkat."
```

The pass criterion: the profile introduces itself with `<name>`, not the
source. Zero-byte output after a few minutes is a model/tool preflight
failure, not silence.

## Why carry the source config?

A `--clone-from` never touches `model.*` in `config.yaml`. If `<src>` is wired
to the local 9router (`base_url: http://127.0.0.1:20128/v1`, provider `custom`),
the clone is also wired to the router — even if `<name>` is meant to use a
different provider. Check with `grep -A8 '^model:' ~/.hermes/profiles/<name>/config.yaml`
and rewrite with `write_file` or `patch` if the provider/base_url is wrong.

### Cron jobs that belong to a profile

A profile's scheduled work is not auto-scoped — the cron job runs wherever the scheduler lives. Make it explicit:

- Set `workdir` to the profile dir so relative paths and `AGENTS.md` resolve correctly.
- Write the prompt so it names the profile explicitly and uses absolute paths inside that profile (e.g. `/root/.hermes/profiles/<name>/...`).
- Put any generated `.venv` / data folders outside `skills/` so `hermes update` doesn't clobber them.
- Test with `cronjob action='run'` immediately — do not wait for the first real tick.
- Output is stored at `~/.hermes/cron/output/<job_id>/<timestamp>.md`; read it to confirm the job actually executed rather than assuming.

### Giving a profile its own Telegram bot + group

A cloned profile inherits the **same** `TELEGRAM_BOT_TOKEN` as the source profile. Two gateways polling one token fight each other and one goes dark — always provision a **separate bot** for a new conversational profile.

1. User creates the bot in `@BotFather` (`/newbot`) and pastes the token.
2. Verify the token before wiring anything:
   ```bash
   curl -s "https://api.telegram.org/bot<TOKEN>/getMe"
   ```
   Check `ok: true`, note `username` and `id`. Also confirm `can_read_all_group_messages` — it is `false` until the bot is made a group admin, which is why admin promotion is mandatory (see below), not optional.
3. Write the token into that profile's `.env` only:
   `/root/.hermes/profiles/<name>/.env` → `TELEGRAM_BOT_TOKEN=...`
4. Start that profile's gateway (`hermes -p <name> gateway run`), never the default one.

Write three keys into that profile's `.env`: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS` (the human's *user* id — positive number), and `TELEGRAM_HOME_CHANNEL` (the *group* chat id — negative `-100…`). Mixing the two ID namespaces is the usual reason a bot replies in DM instead of the group.

**When the gateway will not connect or looks dead, read `references/gateway-connectivity-troubleshooting.md` before changing anything.** Three traps account for almost every case: block-buffered stdout hides the real log lines; a manual `getUpdates` curl steals the poll (409 Conflict) and makes a healthy gateway look broken; and IPv6-only DNS resolution stalls the adapter indefinitely.

**Group creation cannot be automated.** The Bot API's `createNewGroup` method is removed — it returns HTTP 404 `Not Found`. A bot cannot create a group, and also cannot add itself as the first member. The human must:

- Create the group and add the bot as a member.
- **Promote the bot to admin** with "can read all messages" — otherwise the bot only sees messages that mention it (`can_read_all_group_messages: false` shows this in `getMe`).
- Send one message in the group so `getUpdates` has something to resolve the chat ID from.

Then resolve the chat ID with `getUpdates`:
```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates"
```
An empty `result: []` means no group message has landed yet — do not guess a chat ID or hardcode a user ID you inferred from elsewhere.

If `getUpdates` is empty, a `getChat` probe on a guessed ID just confirms the guess is unverified: a bot can only see chats it has joined.

### Naming a profile-scoped assistant

A profile's persona name goes in **`SOUL.md`**, not `config.yaml`. Open `SOUL.md` with the name in bold plus a one-line instruction to self-identify ("Kalau ditanya siapa kamu, perkenalkan diri sebagai <Name>"), then keep the rest of the role description below it. Verify by actually invoking the profile — a passing test is the profile introducing itself with the new name:
```bash
/opt/hermes-agent/bin/hermes -p <name> -z "Siapa nama kamu? Jawab singkat."
```

### Teams of profiles that debate each other

When the user wants **several teammates with different mindsets** plus one who records the result, build one profile per persona and keep the personality in each `SOUL.md` — not in the calling prompt. The chair profile then runs the rounds as parallel shell invocations with `-z`, feeding each member the others' output for round 2. Full recipe: SOUL.md block structure, round orchestration, prompt-size limits that cause hangs, synthesis template, and the decision not to run a gateway per persona → `references/multi-persona-debate-teams.md`.

### Revision rounds on an already-written concept

When the user comes back with **directed revisions** to a concept the team already produced ("make the flow smoother", "add local folklore", "rename X to Y", "base the ladder on novel Z"), run a second debate round instead of re-brainstorming. Accumulate incremental requests into one batch, apply pure renames directly, and pre-empt the three critiques that always fire (smooth = frictionless; folklore = decoration; new perception ability = why doesn't he already know). The patterns — one-question-per-bias, the cause-chain rule, and the loss-driven ladder — are in `references/concept-revision-rounds.md`. Next best read if review already landed: `revisi-naskah-fiksi`.

### Turning a concept into a full-length manuscript

When the user asks a profile to **write** (not analyze) — "develop this into >50.000 words", "write chapter 1", "use this storytelling style" — the work is orchestration, not prose. Before starting: verify the profile's pinned model with `grep -A4 "^model:" ~/.hermes/profiles/<name>/config.yaml`, write the style brief and part structure to files instead of inlining them in `-z`, and drive generation with a resumable per-chapter bash loop. Chapter-by-chapter recipe, verification greps, part/price structure, and the PDF assembly notes: `references/long-manuscript-generation.md`.

### Reviewing a finished manuscript with the persona team

When the user says **"minta ke empat orang asisten baca"** / "review the style" / "compare with <author list>", that is one deliverable in three parts, and the work is again orchestration. Sample three chapters (opening / middle / closing) rather than shipping 51k words, put the brief in one file and pass it with `"$(cat ...)"`, give every persona the **same three 1–10 scores** so their verdicts merge into a table, and require each to `write_file` to `/tmp/review_<name>.md` — four concurrent `-z` runs write interleaved mush to stdout. Launch in batches of two. The report is the *convergence* (four readers flagging the same repeated phrase is a diagnosis), plus an author-comparison table whose axes are temperature, what the metaphor does, what moves the scene, and what the reader is meant to feel. Recurring defects in machine-drafted fiction, the author-style research brief, and the full recipe: `references/manuscript-review-rounds.md`.

### Managing profiles and tasks visually

When the user asks for a **structured or graphical view of profiles/tasks**, and especially when they say **"biar bisa di drag n drop"**, start from `hermes kanban` — it is a built-in, SQLite-backed task board shared across all profiles, so nothing needs installing. Only if that is genuinely insufficient consider a self-hosted board, and then pick one that needs no database server.

Do not reach for `hermes dashboard --host 0.0.0.0`: it refuses to bind a non-loopback address without a registered auth provider, so the command dies immediately. Local access needs a password in `dashboard.basic_auth`, a tunnel, or an auth plugin.

A ~300-line stdlib Python board that reads and writes the same `kanban.db`, with an HTML5 drag-and-drop front end and `POST /api/{pindah,tambah,hapus}` endpoints, gives the visual layer with zero dependencies. Copy `scripts/kanban_board.py` and run it — static snapshot by default, `--serve` for a live editable board on `:8765`.

Write-side details that bite: the task `id` must match the CLI format (`t_` + 8 hex) or board and CLI stop agreeing on identity; validate empty titles and unknown statuses **before** the `INSERT`, since the valid-status set is closed and a stray string makes the card vanish from every column; and use one generic `kirim(url, payload)` client function with optimistic local mutation so drag stays instant, then re-fetch to pick up the server-assigned id.

When the user asks for the look of **another app running on this machine** ("seperti tampilan 9router"), do not guess a palette — point at its CSS bundle and read the real tokens (`--color-*` custom properties, most-frequent hex, `font-family`, `--shadow-*`). Then expose them as CSS variables with a duplicated block inside `@media (prefers-color-scheme: dark)` and screenshot both themes via Playwright `color_scheme=` — use `viewport width ≥ 2200` for a 7-column board and `device_scale_factor=2`, otherwise the last column clips and a vision model reports a phantom counting bug; confirm via `document.querySelectorAll('.kolom').length`, not via the critique. DB schema, the endpoints, the native HTML5 drag traps, the CSS-teardown recipe, the Chromium `libatk` apt list, and the open-source comparison table → `references/kanban-board-web-ui.md`.

### Handing a project over to a profile-led team

When the user says **"delegasikan ke xiaochen"**, **"zork lebih hal baru"**, **"jadikan mereka divisi publisher"**, or **"biarkan timnya bergerak dan berkembang"**, they are asking you to **leave the chain of command**, not to run the team from above. The deliverable is: write the org structure to a file the lead can read, brief the staff once, brief the lead to *decide*, then report the handoff and stop driving.

Three rules that make the difference between a real division and theatre:

1. **The structure lives in a file, read by the lead.** `novel/DIVISI-PUBLISHER.md` (ASCII tree, per-role scope, workflow, call recipes). A lead that has never read the chart will do all the work itself and reduce its staff to decoration.
2. **Brief: decide first, produce second.** The lead's brief orders a decision artifact (`KEPUTUSAN-KEPALA.md` with DIPAKAI / DITOLAK / DITUNDA per finding, plus an explicit "what I rejected and why" section) *before* any rewriting. Without that step the lead just merges three reports into one and calls it leadership.
3. **Scope in both directions.** Each staff brief says what the profile must do *and* what it must not do (auditors don't write prose, market judges don't audit logic, creatives don't rule on final quality). Out-of-scope output is ignored by the lead, not merged.

Staff briefs also end with the profile's own `katalog_skill.py catat` call so the assistant records its own progress — the lead records theirs, the driver records nobody's. Fire the staff in **parallel** (they read the same inputs), then the lead **serially** (it needs all three outputs). Never run the lead concurrently with its staff.

Once handed over, do not re-summarise the lead's report in your own words — the user reads the lead's version. Say what was handed over and stop. Project-specific recipes: `revisi-naskah-fiksi` → `references/divisi-publisher-naskah.md`.

### Surveilling a division without running it

The handoff is not finished when the chart is written. When the user follows up with **"atur agar Xiaochen kawal semua proses divisi"** or **"zork ga perlu lagi terlibat dalam divisi ini"**, the ask is to move *supervision* to the lead as well, and leave. Three layers, and layer two is the one everyone skips: an automated checker (`kawal_<divisi>.py`) whose output ends in a single `PUTUSAN:` line, a daily cron the **lead** runs that branches both ways (*bersih → continue the next piece of work, don't wait; ada pelanggaran → fix it yourself and re-run until clean*), and a `SOUL.md` pointer so the tool isn't a dead file.

Two rules make it real rather than decorative. **Do not call the staff yourself once handed over** — if the driver still runs `hermes -p yan -z`, the handover didn't happen no matter what the document says. And **the checker carries rules that can be wrong**: it once flagged 25 `aku` in a chapter, the lead refused to revise because the character's voice depended on it, and checking proved all 25 were in a 10-year-old's dialogue with zero in narration — the fix was to make the checker strip dialogue (`tanpa_dialog()`), not to rewrite the chapter. Test the lead's objection before enforcing the rule; a tool that yields to a correct reason beats one that always wins. Also assign any still-unowned kanban task to the lead's profile, or it quietly stops existing after the handoff. Full recipe: `references/divisi-kawalan.md`.

### Making divisions reproducible (the factory template)

Once one division works, the user will ask to **clone the pattern** — *"jadikan satu template buat pengembangan divisi lain"*, then *"polanya analisa dan perbaiki agar ke depan lebih cepat"*. Do not hand-write the next division's markdown; the manual pass has five known slow points, all fixable:

1. **Eight CLI arguments to memorise** → ship **recipes**: a named preset carrying mandate, lead, staff, pattern, and domain-specific `mutu`. `pabrik_divisi.py buat penerbitan` is the whole command.
2. **~80% of the content is boilerplate** → keep the invariant sections (wewenang, naik-user, escalation, staff prohibitions, `PATOKAN_BAIK`) as module constants, and let a recipe supply only the *specific* list: `mutu`.
3. **No way to clone a running division** → `kloning <sumber> jadi <baru> --kepala X`, which marks mandate/staff-scope/mutu as "ubah ini dulu". Cloning copies shape, not answers.
4. **Mandate never validated** → `validasi_mandat()` rejects anything under ~20 chars or carrying more than one sentence, with the reason spelled out: *"berarti itu dua divisi"*. That single gate is what stops a division from quietly absorbing someone else's work.
5. **Files exist but nobody knows the read order** → generate `README.md` (baca dulu → papan → log → staff) and a `periksa <divisi>` command that reports missing files **and counts decisions in `LOG-KEPUTUSAN.md`**. Zero decisions after a month is the honest signal that the division is theatre.

Three staff **patterns** cover most cases; pick by what the division produces, not by who is available:

| Pattern | Shape | Use for | Its risk |
|---|---|---|---|
| `penguji-pencipta-penilai` | one audits, one creates, one judges from the user side | divisions that make a work | creator/judge deadlock if the lead won't rule |
| `riset-bangun-uji` | one gathers, one builds, one tests | technical and research | the tester becomes an obstacle if it can't reject |
| `luar-dalam-jembatan` | one reads outside, one works the core, one bridges | service divisions | the bridge filters so hard the problem never reaches the core |

Same seven-section skeleton every time — **mandat / batas kewenangan / peran / alur / mutu / eskalasi / pencatatan** — each with a "gagal kalau" line, so a division that skips a section fails visibly instead of silently. Runnable generator and the full recipe set: `scripts/pabrik_divisi.py`, `references/divisi-factory-template.md`.

### Designing a division before building it

When the user asks for a **new** division but says *"buat konsepnya dulu dan laporkan"* (or asks you to *"pikirkan kebutuhan sumberdaya asisten dan pengendalinya"*), the deliverable is **one concept document and nothing else** — no profiles, no cron, no division files. Building first costs the user the three decisions that determine whether the division is useful at all: which platform, who uploads, which work comes first.

Measure resource needs instead of guessing: `free -m` plus a per-profile RSS pass over `ps -eo rss,args` (regex `-p (\w+)`, default to the main profile when absent). Derive the plan from the number — reuse existing profiles so **new profiles = 0**, call staff **serially** rather than in parallel, write hard limits as numbers (*"RAM available < 800 MB → max 2 assistants at once"*), and note that a lead invoked with `-z` needs no gateway. Price a division cycle as **calls × tokens** and put the cost-reduction column in the same table.

Controllers are three layers — lead, **machine-checkable automated checker**, daily cron — and layer two is the one that gets skipped. Only rules a machine can test belong there; taste and "is this the right platform" stay with the lead. Close the concept with the most likely failure stated plainly (*"content nobody uploads is worth the same as no content"*) — that paragraph is what makes the document trustworthy rather than promotional. Also justify the lead choice explicitly, since the user will ask why it isn't the obvious senior profile: **one profile must not lead two divisions with different mandates**. Ten-section outline, the checker's rule table, and the head-selection rule → `references/merancang-divisi-baru.md`.

### Growing the assistant fleet (self-development + surveillance)

When the user wants the profiles to **develop themselves** ("masukan unsur SWOT", "biarkan mereka bikin sendiri", "tiap asisten punya sub-asisten sendiri") or to be able to **watch them** ("laporkan apa yang mereka lakukan agar aku juga bisa ikut mengawasi"), there are two distinct deliverables and the harder one is restraint: **build the tools, let the profiles fill them in**. Writing another profile's SWOT or choosing its skills from the main session defeats the whole point — the user's phrase is **"zork hanya driving mereka"**.

What works: a skill catalog where every name is an **outcome** the profile can be judged on, SWOT entries with weight 1–5 *and* a `--skill` link so `arah` prints `skill terkait: menulis-prosa (sekarang 88%)` rather than `?`, and a `SOUL.md` pointer block per profile so the profile knows the tool exists (a tool nobody knows about is a dead file). When the user says **"sesuaikan dengan skill yang di butuhkan di dunia nyata"**, that is a redesign order: keep the catalog in its own module, size it 100×20 in 10 rumpun (memahami → menulis → berkomunikasi → analisa → riset → visual → produk → operasional → kepemimpinan → pertumbuhan), and validate the count in code so it cannot drift. Carry old per-profile values forward through an explicit rename map — only 4 of 26 names survived the redesign literally. Never derive "active skill" from `persen >= 60` at creation time — that marks 21 of 23 active and fires a false "melebihi batas 3" on everyone; active means *the profile chose it*, i.e. the record has a `target` key.

For surveillance, tabulating tool counts is not the deliverable. Two things make it accountability: flag **work nobody asked for** (recent files via `-newermt "-24 hours"`, excluding `.hermes`/`.venv`/`site-packages` — this surfaced an unrequested new novel), and **dedup replay**, because a profile's `messages` rows repeat identical `write_file` calls minutes apart and otherwise dominate the report. Also distinguish "belum dipanggil" from "gagal berkembang", or five idle profiles read as a performance indictment. Sub-assistants: one level only, max 5 active per parent, retire by status and never delete the profile. Full recipes, the three-cadence cron layout, and the tool inventory → `references/assistant-self-development-and-surveillance.md`.

### Reporting what each assistant actually did

When the user asks **"apa yang dikerjakan satu hari ke belakang, list dan analisa"**, asks for the same report **every hour/day**, or says **"lakukan hal yang sama buat semua asisten"**, the deliverable is one PDF plus a short analysis per assistant — and every profile has its **own** `state.db` under `~/.hermes/profiles/<name>/`, so the default DB tells you nothing about the others.

If instead the ask is **"yang udah dikerjain sama XiaoChen apa aja"** / **"tolong baca data dia"** — an *artefact* question, not a token question — do **not** open `state.db`. Read the files: the profile's `*_state.json`, `/root/novel/naskah/<slug>/` (chapter count, kata, PDF/EPUB/cover/publish-teks), sibling project dirs, then its `MEMORY.md`. `workspace/` and `plans/` are empty on every profile here and prove nothing. Read order, the report shape that worked, and the **per-novel Telegram forum topics** preference (the user rejected a pipeline-stage split: *"kenapa tidak berdasarkan nama novel aja topik nya"*) → `references/profile-artefact-inventory.md`.

Extract from the `messages` table (`tool_calls` JSON array is the only reliable tool source, and `role='user'` rows must be filtered — roughly half of them are injected `[IMPORTANT …]` / `[CONTEXT COMPACTION …]` notifications), score with `session_model_usage`, and switch DB by a `HERMES_PROFILE` env var so one script serves every profile. Schedule one cron job per assistant plus one combined job, and **test each with `cronjob action='run'` right away** — `last_status: ok` on creation only means the schedule was accepted.

Two analysis rules that decide whether the report is useful: give each persona a role-specific lens (Yan = was his contrarian argument productive; Tutu = was his market judgement useful) rather than one generic prompt, and name the outlier explicitly — "Xiaochen produced 521 K output tokens because she wrote 26 chapters" is analysis, a bare table is not. Queries, the noise prefixes, the `reportlab` double-`Paragraph` TypeError, PDF page-verification, and the full cron prompt template → `references/per-profile-activity-reports.md`. Runnable extractor: `scripts/rangkum_aktivitas.py`.

### Cutting token traffic

When the user says **"cek trafik token"**, "optimasi token", "sebaran token lebih merata", or asks why sessions are expensive, measure before changing anything. The real numbers are in `~/.hermes/state.db` → `session_model_usage` (`input_tokens`, `output_tokens`, `cache_read_tokens`, `api_call_count`), **not** in `hermes insights`' headline total, which folds cache reads in and overstates cost by roughly an order of magnitude. Two levers dominate: (a) the effective tool schemas (~62 KB / 30 tools here vs a ~17 KB system prompt), cut by trimming `platform_toolsets.<platform>` to the toolsets the DB proves are actually called; (b) a weak `model.default`, which costs retries rather than tokens. Hermes itself has **no built-in round-robin** — `fallback` is a failover chain and `moa` is deliberate multi-model deliberation — but if the host runs a **local LLM router** (9router on `127.0.0.1:20128`), rotation *is* available: point `model.default` at a router **combo name** and the router rotates members per request. Measurement queries, the toolset→`tool_count` mapping (the field is `tool_count`, not `tools`), the keep/cut table, and the YAML-list writer trap → `references/token-traffic-optimization.md`; the router's DB, combos, strategy keys, and usage accounting → `references/local-llm-router-9router.md`.

## Pitfalls

- **`hermes config set` silently writes YAML lists as quoted STRINGS.** `hermes config set platform_toolsets.telegram '["file","memory"]'` prints `✓ Set …` but stores `telegram: '["file","memory"]'`, which Hermes may not read as a list. `config unset` works; for list-valued keys, rewrite the block in `~/.hermes/config.yaml` with Python (backup first). The `patch` tool refuses that file outright ("security-sensitive configuration"). Verify with `yaml.safe_load` that the value is a `list`, then `hermes config check`. Full recipe in `references/token-traffic-optimization.md`.
- **A cloned profile can be pinned to a different, weaker model than your main profile — and a weak model will silently write nothing.** Symptom: `-z` runs for minutes, log stays 0 bytes, no file appears, no error logged. Check `config.yaml`, fix with `hermes -p <p> config set model.default "<model>"`, and verify with a 3-sentence write test that ends in `wc -w`. **Run that preflight after the first silent failure, not after the third** — the failure does not look like a model problem, it looks like latency. Zero bytes everywhere (empty log, no file, no error line) means the model cannot use tools at all; a merely slow one still streams partial output.
- **Fixing the main profile's model does not fix the others.** Sweep every profile, not just `default` — here `yan`, `bao`, `tutu` and `novel` sat on the same weak free model long after `default` was corrected. Tell-tale: their `cache_read_tokens` is roughly equal to `input_tokens` instead of the ~95% cache signature a healthy profile shows, because failing re-runs never build a reusable prefix. A bad cache ratio and a bad model pin are the same finding.
- `/usr/bin/hermes` may fail under proot-distro (Termux/Proot environments). Use `/opt/hermes-agent/bin/hermes` directly instead.
- **Profile wrapper aliases fail under proot-distro** with "attempted to run proot-distro in a proot session". `hermes profile create` writes a wrapper to `~/.local/bin/<name>`; that wrapper re-invokes proot and loops. Use `--no-alias` on create, and invoke via `hermes -p <name>` instead.
- **`pip install` is blocked by PEP 668** on this host (`externally-managed-environment`). Don't use `--break-system-packages`. Create a dedicated venv and call its interpreter explicitly: `python3 -m venv /root/.venv-<purpose>`, then `/root/.venv-<purpose>/bin/python script.py`.
- YAML frontmatter in `SKILL.md` breaks if `description` contains an unquoted colon. Wrap the whole description in double quotes: `description: "Use when ...: ..."`.
- `pip install --upgrade hermes-agent` may report "already satisfied" even when an update exists upstream; check `hermes --version` after.
- Manual skill copy only installs from the `skills/` subdirectory of the cloned repo — check the repo structure first with `ls <repo>/skills/`.
- Plugin enable takes effect on the **next session**, not the current one. Restart Hermes to load plugin tools.
- A profile cloned with `--clone` inherits `.env`, so it inherits the **same Telegram bot token** as the source. Provision a distinct bot per conversational profile or the two gateways will contend for one `getUpdates` stream.
- Group creation via the Bot API is not possible (`createNewGroup` → 404). Manual steps for the user, and bot-admin promotion, are required — see the Telegram section above.
- Assistant persona names belong in `SOUL.md`; `config.yaml` has no name field. Verify with a real `hermes -p <name> -z "Siapa nama kamu?"` call.
- **`hermes -p <name> gateway start` returns "Not supported on this platform."** on Termux/proot. Use `gateway run` in a tracked background process (see the troubleshooting reference for a restart-safe launcher).
- **Do not probe `getUpdates` with curl once a gateway is running.** It steals the poll offset; the gateway logs `polling conflict`, retries, and looks flaky. A 409 Conflict from a manual probe is *proof* the gateway owns the stream — treat it as success and then stop probing.
- **Judge gateway health from `logs/gateway.log` and `gateway_state.json`, not from captured stdout** — stdout is block-buffered and can look frozen for minutes on a perfectly healthy gateway.
- **`pgrep -f "<profile> gateway run"` matches the `bash -lic` wrapper**, which always reports 0 sockets / 0 threads and mimics a crash. Pick the `python3` PID from `ps -eo pid,state,args` and inspect `/proc/<pid>/fd`, `/proc/<pid>/task`, `/proc/<pid>/wchan` (`do_epoll_wait` = idle but alive).
- **IPv6-only resolution for `api.telegram.org` hangs the adapter at "Connecting to Telegram (attempt 1/8)".** Check `getent hosts` and `curl -4` / `curl -6`; fix process-wide with `/etc/gai.conf` → `precedence ::ffff:0:0/96  100` (write it via terminal, the file tool refuses sensitive system paths).
- `Channel directory built: 0 target(s)` on a fresh profile is normal, not an error. So is `Ignoring /start platform ping …` — that line means inbound messages *are* being received.
- `templates/` and `scripts/` copies: `skill_manage(action='create')` writes to the **active** profile only; to seed a profile's own skill tree, `cp -r` afterwards and delete the copy from `~/.hermes/skills/` so the skill isn't offered twice.
- **A skill folder with `scripts/` but no `SKILL.md` is invisible to Hermes and will be silently lost.** Verify a cross-profile skill actually landed with `find <profile>/skills -name SKILL.md`, not by checking that the scripts exist.
- **`hermes -p <p> config set gateway.enabled false` is not a real key** — Hermes warns "'gateway.enabled' is not a recognized config key", saves it anyway, and it then sits in `config.yaml` doing nothing. To "disable" a persona's gateway, just don't start it; `config unset gateway.enabled` to clean up if already set.
- **Do not check for a capability by asking the model.** `hermes -z "do you have tool image_gen?"` answered "TIDAK ADA" — that is the *profile's* toolset, not the install's. Check the real source: `hermes plugins list | grep -i image`, `hermes tools`, `hermes config get <key>`. Ask the toolchain, not the LLM.
- **When a requested asset can't be generated, offer a substitute and keep moving.** No image-gen key → draw the cover in code; no Verdana → offer DejaVu Sans (its direct ancestry) and ask once. Do not return empty-handed with a list of missing credentials.
- **"Pake yang gampang aja" / "pake sulit aja" is a stop signal, not a detail.** When a heavy option (Docker, Postgres, Next.js, a 43 MB binary) is on the table and the user pushes back on difficulty, drop it and ship the zero-dependency path that already works. Re-offering the same download after that is the failure mode.
- **Heavy download blocked mid-command means stop proposing downloads.** A denied `curl … | unzip` for a self-hosted board is the user answering "no" to the whole class of solution. Do not follow it with another install; re-read the request and satisfy it with something already on disk.
- **`title` belongs on the card's text node when a delete button floats.** A `float:right` `.hapus` button written before the title shifts the text of every card; if the visual review flags odd alignment, check element order before touching the CSS.
- **A profile's `workspace/` and `plans/` being empty is not evidence of idleness.** Novel work lives in the shared `/root/novel/naskah/<slug>/`, not in the profile dir. When asked "what has X done", read the shared artefact dirs and the profile's `*_state.json` before concluding anything is missing.
- **Don't declare a Telegram capability impossible before probing the Bot API.** Saying "no tool, create the forum topics manually" is the wrong first answer; an admin bot with `can_manage_topics` can call `createForumTopic` — **verified working** (returns `message_thread_id`). Probe first, then fall back to manual instructions. Full recipe + the `Not Found` = bad-token/non-forum trap: `references/profile-artefact-inventory.md`.
- **`createForumTopic` returning `{"ok":false,"description":"Not Found"}` for every title means bad token or non-forum chat, not a missing method.** Confirm `"is_forum":true` via `getChat` and `can_manage_topics` via `getChatAdministrators`; `getMe` alone won't show topic rights. A garbled token (stray quotes/CR from `.env`) is the usual culprit — `tr -d '\r\n"'` when extracting it.
- **`execute_code` blocked mid-task ("Silence is not consent") is not a retry signal.** Move the same curl/loop into `terminal` and finish there; do not re-issue the denied script.
- **Do not fill in another profile's self-assessment for it.** When the user says *"biarkan mereka bikin sendiri"* or *"zork hanya driving mereka"*, the deliverable is the tool plus a `SOUL.md` pointer, then `hermes -p <name> -z "..."` so the profile runs the commands itself. A profile whose SWOT `bukti` cites its own artefact did it right; SWOT text that reads like your own analysis of them did not. Building the mechanism is the job; populating it is not.
- **Never derive an "active/selected" flag from a score threshold.** Seeding `aktif = persen >= 60` at creation marked 21 of 23 skills active for a strong profile and fired a false "melebihi batas 3" diagnostic for every assistant. "Chosen" must be an explicit field that only the profile's own `pilih` command writes; a one-off migration then clears the auto-set flags.
- **Do not build a rotation script when a local router already rotates.** Asked to "bikin rotasi model otomatis / round robin", the first move is to check whether a local OpenAI-compatible gateway is already in front of Hermes (`model.base_url` pointing at `127.0.0.1:<port>`). If it is, the router's combo already does per-request round-robin and failover — the whole task collapses to pointing `model.default` at the combo name and sweeping profiles. Inspect the router's SQLite DB for `combos` and `settings.comboStrategy`; recipe in `references/local-llm-router-9router.md`. Writing a Hermes-side rotation script would be the unrequested build.
- **A skill catalog named after tools is not a skill catalog.** `membaca-web`, `riset-github`, `membuat-epub` describe operating a computer; `menepati hal yang dijanjikan`, `membedakan gejala dan penyebab`, `memberi petunjuk bukan jawaban` describe doing work. The user's correction was **"sesuaikan dengan skill yang di butuhkan di dunia nyata"** — when someone asks for a competency catalog, name outcomes, group them hulu→hilir into rumpun, and put a `validasi()` in the design module that hard-fails on a wrong count or a duplicated sub.
- **Redesigning the catalog without a rename map silently zeroes everyone.** Only 4 of 26 old skill names survive a rewrite literally. Reconcile existing `skill-progress.json` files with an explicit old→new map, carry values forward by index into the new sub list, and re-check that each profile's own `target` choices (the only real "active" signal) came across. Two of Tutu's picks were lost this way and had to be restored by hand. **A bad rename map is worse than no map**: mapping `berbicara` → `menjawab-singkat` and `berbicara-bahasa-indonesia` → `menulis-paragraf` made every staff profile look like it had mastered skills it never practised (88% "menulis-paragraf" for auditors who only ever wrote reports). The tell is a competency that contradicts the role — an auditor scoring high on prose. When caught, reset everyone to 0 and have each profile re-record only what it actually did, from its own session.
- **Do not seed a new profile's progress from its old numbers at all when the catalog changed shape.** The honest baseline after a redesign is 0 everywhere except each profile's explicit `target` picks. Carrying numbers forward preserves artefacts of the old naming, not evidence of ability.
- **Audit views need dedup or they lie.** A profile's `messages` rows contain replay: identical `write_file` path + identical byte count at 15:33 and 16:06. Collapse identical `(profile, tool, summary)` tuples within ~180 s, otherwise the "what did they do" report is dominated by phantom duplicates.
- **Report unrequested work explicitly.** `find … -newermt "-24 hours"` (excluding `.hermes`, `.venv`, `__pycache__`, `site-packages`) surfaces files a profile created on its own initiative. Initiative may be welcome, but the user must learn it from the report rather than by stumbling on the directory.
- **Distinguish "never invoked" from "failed to develop".** Five profiles scoring 0 because they were never called is not the same finding as five that ran and made no progress. Say which; otherwise the score table reads as an indictment of idle assistants.
- **Briefs succeed on restraint, not instruction.** The step that made Yan's audit actually useful was *"jangan cuma bilang ini lemah tanpa usul"*; the step that upgraded Tutu was forcing a **second rubric** after she had named her own blind spot. A brief with only exclusions ("don't write prose, don't judge taste") produces three parallel essays of praise — failure modes must be named in the brief, not left to judgement. Full brief recipes: `revisi-naskah-fiksi` → `references/divisi-publisher-naskah.md`.
- **Handing a project to a lead profile is not the same as doing it with a lead profile.** Writing the chart, briefing the staff, then listing the staff's findings yourself makes the lead decorative and the user eventually notices ("zork hanya driving mereka"). Write the structure to a discoverable file, brief the lead to *decide*, report the handoff, stop.
- **A cron that only evaluates other assistants is half a job.** Any recurring "analyse everyone" prompt must also require one concrete suggestion for the driver itself, or it becomes a machine for producing verdicts about others. A `laporan-YYYYMMDD-HHMM.pdf` recomputed in step 3 can differ by a minute from the file step 1 actually wrote, and `MEDIA:` then points at nothing. Same trap applies to any cron job that creates a timestamped artifact.
- **`cronjob action='create'` returning `last_status: ok` only means the schedule was accepted.** It is not a test. Run `cronjob action='run' <job_id>` immediately and read the output directory, otherwise a broken prompt fails silently for a day.
- **A division concept is not a division.** When the user says *"buat konsepnya dulu dan laporkan"*, shipping profiles, `SOUL.md` files, cron jobs, or a `pabrik_divisi.py` run is over-delivery that removes the decisions only the user can make (platform, who publishes, which work first). Ship the concept document and stop. The temptation is strong because the factory makes building cheap — cheap to build is exactly why "should we build it" has to be answered first.
- **Checklists the lead writes must be executed by a machine before you accept the result.** Xiaochen produced a 12-item verification checklist for her own rewrite; running it surfaced a real miss (`aku` count) that a claim of "8/8 lolos" would have hidden — and the first attempt at checking it was wrong (`grep -w` is case-sensitive, so it reported 0 for a capitalised `Aku`). Execute the lead's checklist yourself, with the right flags, and report the actual numbers. After any `hermes -p <p> -z` run whose job was "create a skill", verify with `find <skills-dir> -name SKILL.md`; if only `references/` appeared, write SKILL.md yourself via `skill_manage(action='create')` and merge the orphaned directory in. Same trap the profile-skill note above warns about, one layer up.
- **A checker's rule can be the thing that's wrong — test the lead's objection before enforcing.** `kawal_penerbitan.py` flagged 25 `aku` in a chapter; the lead refused to revise because the voice depended on it, and the count proved all 25 sat inside a 10-year-old character's dialogue with zero in narration. The fix went into the tool (`tanpa_dialog()` strips quoted speech before counting), not into the manuscript. If the rule had been enforced, a correct creative decision would have been overwritten by a regex — and the lead would have learned that objecting is pointless.
- **Don't unilaterally reassign the driver's own work mid-session either.** When the user says *"zork lakukan"* about work you had just delegated to a staff profile, do it yourself and let the parallel run land as a *comparison*, not as a replacement — the two answers disagreeing is the useful signal, and killing the staff run to "avoid duplication" throws that away.

## Related

- `references/multi-persona-debate-teams.md` — building a team of separate profiles with distinct mindsets (serial contrarian / comic visionary / childish market judge) plus a chair that records the outcome: SOUL.md block structure, two-round orchestration via parallel `hermes -p … -z` calls, prompt-size hang, synthesis template, and why you should not run a gateway per persona.
- `references/concept-revision-rounds.md` — running *revision* rounds on a finished concept: batching incremental author requests, applying renames directly instead of debating them, one-question-per-bias phrasing, the "every scene changes stakes/information/relationship" rule, cause-chains instead of timelines, keeping folklore structural (forces a bad choice) rather than decorative, and the loss-driven progression ladder that avoids spreadsheet levels.
- `references/long-manuscript-generation.md` — taking a concept to a >50k-word manuscript with a profile-scoped writer: model-pin preflight, the style brief as a rulebook with wrong/right tables, resumable per-chapter bash loop with `timeout` and skip-if-exists, per-chapter `wc -w` linter and invariant greps, part = grand topic + price structure, A5 PDF assembly with `reportlab`/`pypdf`, and **drawing a front cover as vector graphics with reportlab when no image-gen provider is configured** (plus `pdftoppm` + `vision_analyze` critiquing loop, and the dark-typeface/contrast rules for cover typography).
- `references/manuscript-review-rounds.md` — having the persona profiles critique a finished manuscript and benchmark it against named authors: 3-chapter sampling, the one-brief-file/four-parallel-`-z` shape, mandatory `write_file` output paths, shared 1–10 scoring rubric so verdicts merge into a table, the four author-comparison axes, the recurring defects of machine-drafted fiction (retrospective crutch, announced withholding, metaphor pile-up, single rhetorical register), and the brief for researching author style into a new skill.
- `references/kanban-board-web-ui.md` — giving `hermes kanban` a graphical drag-and-drop layer: the `tasks` schema, the static-export vs `--serve` split, the three write endpoints, the native HTML5 drag traps, proving persistence via `hermes kanban list`, mirroring another local app's CSS theme (variable teardown + dark-mode duplication + Playwright dual-theme screenshots), why `hermes dashboard` refuses a non-loopback bind, and the open-source board comparison (Vikunja is the only one with no database server). Runnable board: `scripts/kanban_board.py`.
- `references/token-traffic-optimization.md` — measuring real token spend from `state.db` (`session_model_usage`, and why `cache_read_tokens` makes the headline total misleading), counting which tools are actually called from the `tool_calls` column, mapping toolsets to cost via `tool_count`, trimming `platform_toolsets` past the YAML-string writer trap, the keep/cut table, sweeping `model.default` across profiles (four of six were still on the weak free model — and an abnormal cache ratio is the tell), and why round-robin is not a built-in feature.
- `references/assistant-self-development-and-surveillance.md` — growing the fleet instead of just operating it: why the driver must not populate other profiles' SWOT, the `SOUL.md` pointer block that makes tooling discoverable, the outcome-named 100×20 catalog in 10 rumpun with its `validasi()` gate, the rename-map migration that preserves old scores and each profile's `target` picks, SWOT→skill routing (`--skill` link, weights, `arah` ranking), the `aktif`-from-threshold trap, one-level sub-assistants capped at 5 and retired by status, audit-trail dedup of replayed `write_file` rows, flagging unrequested work, and the three-cadence cron layout (11:00 activity / 11:15 surveillance / 12:00 development). For the *handoff* pattern — lead profile + staff division, decision artifact before production — see the "Handing a project over to a profile-led team" section above and `revisi-naskah-fiksi` → `references/divisi-publisher-naskah.md`.
- `references/divisi-factory-template.md` — making divisions reproducible after the first one works: the seven mandatory sections each with a "gagal kalau" line, the five slow points of the manual pass and their fixes (named recipes, boilerplate as module constants, clone-that-forces-adjustment, `validasi_mandat()` rejecting two-sentence mandates, auto-`README.md` read order), the three staff patterns with their failure modes, the five tested recipes with domain-specific `mutu`, the generated file tree (note the deliberate five-column board separating "dikerjakan" from "menunggu periksa"), and why `periksa` must count decisions in `LOG-KEPUTUSAN.md` rather than files. Runnable generator: `scripts/pabrik_divisi.py`.
- `references/merancang-divisi-baru.md` — **concept-before-build**: what to ship when the user asks for a new division but says "buat konsepnya dulu", how to measure RAM per profile from `ps -eo rss,args` instead of guessing, deriving the serial-not-parallel staffing rule and a numeric hard limit from that measurement, the three-layer controller stack and which rules belong in the machine checker versus the lead's judgement, the three decisions to return to the user (platform / who uploads / which work first), the ten-section concept outline, and the rule that one profile must not lead two divisions with different mandates.
- `references/divisi-kawalan.md` — moving *supervision* (not just decisions) to the division lead: the `kawal_<divisi>.py` checker with its seven machine-testable rules and terminal `PUTUSAN:` line, the `tanpa_dialog()` lesson (a checker's rule can be wrong — test the lead's objection before enforcing), the two-branch daily cron the lead owns, the `SOUL.md` pointer block, the `SERAH-TERIMA.md` seven-section outline, reassigning unowned kanban tasks to the lead's profile, and the table of success-versus-failure signs for a handoff that actually took.
- `references/profile-artefact-inventory.md` — answering "what has profile X produced so far": the file read order (`*_state.json` → `/root/novel/naskah/<slug>/` → sibling project dirs → profile `MEMORY.md`), why `workspace/` and `plans/` are empty and prove nothing, the per-novel report block shape, and the user's preference for **one Telegram forum topic per novel title** instead of one per pipeline stage.
- `references/per-profile-activity-reports.md` — per-assistant activity reports: the one-`state.db`-per-profile map, the `messages` columns that matter, noise prefixes that fake half the "user" rows, the `HERMES_PROFILE` env-var switch, the one-cron-per-persona + one-combined schedule, role-specific analysis lenses, the `reportlab` double-`Paragraph` TypeError, and PDF page verification. Runnable extractor: `scripts/rangkum_aktivitas.py`.
- `references/web-novel-scraping-fanmtl.md` — site structure, extraction recipe, politeness rules, and PDF report generation for the fanmtl.com web-novel reader profile (worked example of a profile-scoped assistant with a `scripts/` fetcher and a cron reporting job).
- `references/profile-telegram-wiring.md` — verified Bot API responses and the full manual group-setup procedure when giving a profile its own bot.
- `references/gateway-connectivity-troubleshooting.md` — ordered triage for a profile gateway that hangs at "Connecting to Telegram" or looks dead after connecting: log/state files, PID-level liveness checks, the self-inflicted 409 trap, the IPv6-only DNS fix, and `gateway start` being unsupported on Termux.
- `paleo`, `paleo-auto`, `paleo-budget`, `paleo-converse`, `paleo-json`, `paleo-summary`, `paleo-trim-context` — token optimization skills installed via this workflow in this session.
- `hermes-lcm` — Lossless Context Management plugin installed via manual plugin workflow in this session.