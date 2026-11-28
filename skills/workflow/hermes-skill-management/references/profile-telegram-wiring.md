# Profile-scoped Telegram Bot — Verified Behavioral Notes

Reference for wiring a Hermes profile to its own Telegram bot. All responses below were observed live; use them to distinguish "setup not done yet" from "actually broken".

## 1. `getMe` — what a fresh bot looks like

```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"
```

```json
{
  "ok": true,
  "result": {
    "id": 9228998857,
    "is_bot": true,
    "first_name": "xiaochen_reader_addict_bot",
    "username": "xiaochen_readaddict_bot",
    "can_join_groups": true,
    "can_read_all_group_messages": false
  }
}
```

Read these two fields before going further:

| Field | Meaning | Action |
|---|---|---|
| `ok` | token valid | if false, the token is wrong/revoked — ask again, don't retry |
| `can_read_all_group_messages` | `false` on a brand-new bot | the bot must be **promoted to group admin**; until then it only receives messages that @mention it |

`first_name` and `username` often differ (BotFather appends `_bot` to the username and users type a display name). Use `username` when telling the user what to search for in the group's Add Member dialog.

## 2. `createNewGroup` — removed from the Bot API

```bash
curl -s -X POST "https://api.telegram.org/bot<TOKEN>/createNewGroup" \
  -d "title=Group" -d "users=[123456]"
```

```
{"ok":false,"error_code":404,"description":"Not Found"}
```

HTTP 404 `Not Found` (not `400 Bad Request`) means the **method does not exist** — it was removed in Bot API 6.5. Do not interpret it as a permissions error and do not try to work around it by adding users or promoting chat members. There is no Bot API path to group creation.

A bot also cannot be the sole/first member of a group. Both facts push the same conclusion: **the human creates the group.**

## 3. `getUpdates` — the chat-ID discovery step

```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates"
```

`{"ok": true, "result": []}` means the bot has received nothing since it went live. Causes, in order of likelihood:

1. Bot not yet added to the group.
2. Bot added but no message has been sent in the group since.
3. Privacy mode means the bot only hears @mentions — send `@<username> halo`.

Never synthesize a `chat_id` from a user ID seen elsewhere (e.g. the ID of the account the agent is chatting with). A user ID and a group chat ID are unrelated namespaces, and `getChat` on a guessed ID will simply fail because a bot can only see chats it is a member of. Wait for real `getUpdates` data.

Group chat IDs are negative (`-100…`); a positive ID is a private DM.

## 4. Manual setup script to hand the user

Send this as a numbered checklist — it is the part the agent cannot do:

1. **Telegram → New Group** → name it → add member `@<bot_username>`.
2. **Group → Edit → Administrators → Add Admin** → select the bot.
   Enable **Delete messages** and **Invite users** (these come bundled with the "read all messages" behavior the gateway needs).
3. **Send any message in the group** — e.g. `halo`.
4. Tell the agent "done".

Then the agent runs `getUpdates`, extracts `result[-1].message.chat.id`, writes `TELEGRAM_BOT_TOKEN` into `/root/.hermes/profiles/<name>/.env`, sets the chat ID, starts that profile's gateway (`hermes -p <name> gateway`), and posts one message into the group to prove delivery end-to-end.

## 5. Token hygiene

- Each conversational profile needs a **distinct** bot token. `hermes profile create --clone` copies `.env`, so the clone silently starts with the source profile's token — check `grep TELEGRAM_BOT_TOKEN <profile>/.env` right after cloning.
- Two gateways polling the same token contend for one `getUpdates` offset; messages get consumed by whichever polls first and the other appears "dead". Symptom looks like an agent that randomly ignores messages.
- Store the token only in that profile's `.env` (mode `600` is what Hermes writes). Redact it when echoing into chat, and never paste a full token into a `SKILL.md` or report.
