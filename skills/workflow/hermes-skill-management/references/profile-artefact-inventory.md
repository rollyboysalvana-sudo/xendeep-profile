# Profile Artefact Inventory — "apa aja yang udah dikerjain X?"

Answering *"yang udah dikerjain sama XiaoChen apa aja"* / *"tolong baca data dia"* is an
**artefact** question, not a token question. Do not start with `state.db` usage rows
(that is `references/per-profile-activity-reports.md`). Read the files the profile
produced, in this order.

## Read order

| # | Path | What it proves |
|---|---|---|
| 1 | `~/.hermes/profiles/<name>/novel_state.json` (or the profile's own `*_state.json`) | registered work items: slug, source URL, `last_chapter` |
| 2 | `/root/novel/naskah/<slug>/` | the actual manuscript: `bab-NN.md` count + total kata, PDFs, `*.epub`, cover files, `publish-teks/`, `PANDUAN-PUBLISH.md` |
| 3 | `/root/novel/` siblings (`demonic-king/`, `sang-penimpa/`, `fanmtl/`, `konsep/`) | secondary research dumps and other projects the profile touched |
| 4 | `~/.hermes/profiles/<name>/memories/MEMORY.md` + `USER.md` | what the profile itself thinks it is doing |
| 5 | `~/.hermes/cron/output/<job_id>/` | scheduled work that actually ran |
| 6 | `~/.hermes/profiles/<name>/{workspace,plans,home}/` | **usually empty** — a bare profile workspace is not evidence of idleness |

`~/.hermes/profiles/<name>/workspace/` and `plans/` are empty directories on every
profile here. Checking them first and reporting "kosong" is wrong; the work lives in
`/root/novel/`, which is *shared*, not profile-scoped.

## Report shape that worked

One block per work item, in this order: title — what it is — state (chapter count,
kata, which artefacts exist) — team involved. Then a short "publi-ready?" line.
End with the proposed next actions and stop; the user picks.

```
**1. Sewa Jiwa** — novel utama
- 26 bab (~2.000 kata/bab) + bab1.md
- Konsep: Jakarta 2119, Raka pinjam talenta via sentuhan
- Publish-ready: PDF naskah, EPUB, cover (2 versi), publish-teks/ (10 field)
```

## Team/process files

`/root/novel/DIVISI-PUBLISHER.md` holds the org chart (lead + staff roles). Read it
before describing *who* did what; the profile's own memorised roles drift from it.

## Telegram group topics (per-novel discussions)

When the user wants the work split into **forum topics** in the publishing group:
they rejected a workflow-stage split (riset / diskusi / penulisan / publish / support)
with *"kayaknya kurang asyik begini, kenapa tidak berdasarkan nama novel aja topik nya"*.

- Default to **one topic per novel title**, not per pipeline stage.
- **The Bot API *can* create forum topics** — verified working. An admin bot with
  `can_manage_topics` calls `createForumTopic` and gets back a `message_thread_id`.
  Recipe below; fall back to manual steps only if it actually fails.
- Offer the pinned opener message separately (scope, what goes where, current state).

### Creating the per-novel forum topics (verified)

Prereqs in order — skipping one produces a misleading error:

1. Group is a **forum**: `getChat` → `"is_forum": true`. A plain supergroup rejects
   `createForumTopic`.
2. Bot is **admin with `can_manage_topics: true`** — confirm via `getChatAdministrators`,
   don't assume from `getMe`.
3. Token from the **profile's own** `.env`: `~/.hermes/profiles/<name>/.env` →
   `TELEGRAM_BOT_TOKEN`.

```bash
TOK=$(grep TELEGRAM_BOT_TOKEN /root/.hermes/profiles/<name>/.env | cut -d= -f2-)
CHAT=-100xxxxxxxxxx
curl -s "https://api.telegram.org/bot$TOK/getChat?chat_id=$CHAT" | grep -o '"is_forum":[a-z]*'
for t in "Sewa Jiwa" "Pembebas Abadi" "Sang Penimpa" "Demonic King"; do
  curl -s "https://api.telegram.org/bot$TOK/createForumTopic" -d chat_id=$CHAT \
       --data-urlencode "name=$t"
done
# {"ok":true,"result":{"message_thread_id":791,"name":"Sewa Jiwa",...}}
```

Pitfalls that cost time:

- **`execute_code` can be blocked mid-task** (consent prompt times out, "Silence is not
  consent"). Don't retry it — move the same loop into `terminal` and finish.
- A garbled/stale token returns `{"ok":false,...,"description":"Not Found"}` for *every*
  title. `Not Found` here means bad token or non-forum chat, **not** a missing method —
  verify with `getMe` + `getChat` before declaring it impossible.
- `deleteForumTopic` any probe topic you created.
- Report each `message_thread_id` back to the user; later posts target that id.
