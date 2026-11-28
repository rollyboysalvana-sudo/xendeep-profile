---
name: hermes-profiles
description: "Use when promoting, building, or auditing any Hermes Agent profile that leads a fleet (master-controller / grandmaster / main-controller). Covers inheriting the old default's full access (env, providers, toolsets, agent limits, skills) and producing a verified 'has the access' report instead of trusting the model's answer."
version: 1.0.0
tags: [hermes, profiles, fleet, master-controller, access]
related_skills: [hermes-skill-management]
---

# Hermes Profiles — Fleet-Administrator Wiring

Hermes profiles live at `~/.hermes/profiles/<name>/` and each has its own `config.yaml`, `.env`, `SOUL.md`, `skills/`, `cron/`, plus `workspace/` and `plans/` that may be empty.

The main job of a fleet-administrator profile is not to be clever with prompts. Its job is to **inherit the old default's access and prove that it has it**. A profile that can answer but cannot reach tokens, providers, tools, cron, or skills is not a controller — it is an observer.

## Who must inherit from whom (this session)

When you spin up a new main-controller profile and an old `default` profile held the authoritative set of keys and tools, the new profile must reproduce the old default's access surface:

- **Global `.env`** (single source across profiles): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_HOME_CHANNEL`, `HASS_URL`, `HERMES_SPOTIFY_CLIENT_ID`, `OPENROUTER_API_KEY`.
- **`config.yaml` model block**: `provider`, `base_url`, `default`, `api_mode`, plus any `key_env`, `api_key`, `auth` wiring.
- **`custom_providers`** block (every provider the old default was wired to): model names, base URLs, combo names.
- **`platform_toolsets`** CLI and Telegram tool list, `known_plugin_toolsets`, `agent`, `browser`, `display`, `tts`, `onboarding`, `approvals`, `session_reset`.
- **skills count and set**, **cron**, **profile.yaml description**.

A profile that keeps only `model:` and drops the rest is incomplete by construction.

## Decision ordering (why a profile is a controller or is not)

1. **Decide what it is first.** A controller manages access; a writer makes prose; an auditor judges. Name the role and the access it needs before writing SOUL.md.
2. **Mirror the old default's access.** Compare and reconcile block-by-block, not by eye.
3. **Rewrite identity, not structure.** SOUL.md gets the new name/role; config.yaml and .env keep the access. A clone inherits the source's body text until you overwrite SOUL.md.
4. **Verify, don't ask the model.** Run `hermes status`, `hermes profile show <name>`, and the audit script. Zero-byte output after minutes is a model/tool preflight failure, not silence.

## Wiring a new main-controller profile (master-controller loop)

### 1. Create the profile

```bash
/opt/hermes-agent/bin/hermes profile create <name> --clone-from <old-default> --description "One-line role (kanban routing uses this)"
```

If the source already has the right model/provider, don't fight config.yaml afterwards. Use `--clone-from` rather than hand-copying target files.

### 2. Rewrite SOUL.md for the new identity

- Persona name goes in SOUL.md, not config.yaml. A profile with source SOUL identity will introduce itself as the source until rewritten.
- SOUL.md stays readable by humans, so write the name in bold plus one instruction to self-identify. These are the only hard demands; leave the role, voice, and boundaries to the profile.

### 3. Reconcile the config and env before any model call

```bash
grep -A4 "^model:" /root/.hermes/profiles/<name>/config.yaml
grep -A3 "^default:" /root/.hermes/config.yaml
cat /root/.hermes/.env
ls /root/.hermes/profiles/<name>/skills/
```

One common variant: the old default holds a **global `.env`** and a thick `config.yaml` with many `custom_providers`, `platform_toolsets`, `agent`, `browser`, `tts`, `onboarding`, `approvals`, `session_reset`. When that is the case, your new profile must carry the same facets. A config that only emits `model:` is a drop, not a sync.

### 4. Activate

```bash
/opt/hermes-agent/bin/hermes profile use <new-profile>
```

Confirm the list shows ◆ next to the new profile and that the old one is stopped.

### 5. Stop the old gateway (after proving the new one carries the access)

Kill only the old gateway PID. Do not start the new one's gateway while the old one still owns the Telegram poll. First verify the new profile's status (`hermes status`) and that the new gateway is not holding `getUpdates`.

## Verification checklist that matters

Run these and stop when every item is true. If a step fails with zero output everywhere, that is a model/tool preflight failure, not latency — treat it like that.

- [ ] `hermes profile show <new>` reports the correct model/provider and `gateway: stopped`.
- [ ] `hermes status` shows the new profile's model as the environment model.
- [ ] `.env` carries the keys the profile needs (`OPENROUTER_API_KEY`, telegram token, allowed users, home channel, hass url). If a key is missing, the model cannot authenticate, and every call will hang or return nothing.
- [ ] toolsets = the toolsets the fleet actually needs.
- [ ] `skills/` is populated; `SOUL.md` exists and names the controller.
- [ ] Profile's `config.yaml` is a mirror image of the old default's facets, plus any model change explicitly authorized.
- [ ] The old profile's gateway is stopped before the new profile starts, or two gateways can fight over one Telegram token.

## Audit script (run after commissioning)

`scripts/check_profile_access.py <profile-name>` prints PASS/FAIL per access facet and exits nonzero on the first FAIL. Use it instead of eyeballing directories.

## Pitfalls

- **Don't hand-copy target files.** Clone from the correct source, then specialize the body. Hand-copying surfaces to missing providers or toolsets.
- **Don't trust the model's claim of capability.** Ask the toolchain, not the LLM.
- **Don't start a second gateway for one token.** Two gateways polling one bot token fight each other and one goes dark.
- **Don't treat `profiles/<name>/workspace/` and `plans/` as evidence of work.** Real work often lives in shared project dirs, not the profile dir.
- **Don't assume a profile that is "not running" is safe.** A stopped profile still has a valid token/provider wiring; test it before handing it writes.
- **Enforce one profile per mandate.** A master-controller owns the fleet; it does not also lead a publishing or research division with a different scope.
