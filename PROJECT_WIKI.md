# PROJECT WIKI — XENDEEP ECOSYSTEM

**Repository:** `git@github.com:rollyboysalvana-sudo/xendeep-profile.git`  
**Last Updated:** 2026-11-28  
**Maintainer:** Xendeep (Grandmaster) + Optimizer (Autonomous Scanner)

---

## 📋 TABLE OF CONTENTS

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Profiles](#profiles)
4. [Cron Jobs & Automation](#cron-jobs--automation)
5. [Model Management](#model-management)
6. [9router Gateway](#9router-gateway)
7. [Optimizer Profile](#optimizer-profile)
8. [History & Key Decisions](#history--key-decisions)
9. [Troubleshooting](#troubleshooting)
10. [Future Roadmap](#future-roadmap)

---

## 🎯 PROJECT OVERVIEW

**Goal:** Zero-cost, self-optimizing AI agent ecosystem running on local infrastructure.

### Core Principles
- **$0/day target** — Free-tier models only via smart pooling
- **Autonomous** — Watchdogs, auto-rebuild, self-healing
- **Observable** — Every action logged, reported to Telegram
- **Git-backed** — All config, docs, scripts versioned
- **Modular** — Profiles for specific roles (Xendeep, Optimizer, Zork, Critics)

### Stack
| Layer | Technology |
|-------|------------|
| Agent Framework | Hermes Agent (Nous Research) |
| Model Gateway | 9router (localhost:20128) |
| Orchestration | Cron (system) + Hermes cron |
| Language | Python 3.13 + Node.js 26 |
| Transport | Telegram Bot API |
| Storage | SQLite (9router), YAML (Hermes config), JSON (state) |
| Version Control | Git + GitHub (SSH) |

---

## 🏗 ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────┐
│                      TELEGRAM (User)                           │
│  Chat ID: 6846685643  |  Bot: 9149323775:AAHudEr...           │
└────────────────────────────┬────────────────────────────────────┘
                             │ Notifications / Commands
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    HERMES AGENT (xendeep profile)              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  XENDEEP    │  │  OPTIMIZER  │  │  ZORK / CRITICS         │ │
│  │ (Mastermind)│  │ (Scanner)   │  │ (Executors)             │ │
│  └──────┬──────┘  └──────┬──────┘  └───────────┬─────────────┘ │
└─────────┼────────────────┼─────────────────────┼───────────────┘
          │                │                     │
          ▼                ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                      9ROUTER GATEWAY (localhost:20128)         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Provider Connections (19 total, 3 active)               │   │
│  │ • openrouter/opnroute (free pool)                       │   │
│  │ • kilocode/mybeesigmaone@gmail.com                      │   │
│  │ • kilocode/boyninorosal@gmail.com                       │   │
│  │ • 16 dead (isActive=0: codebuddy, qoder, gemini, etc.) │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Combos                                                  │   │
│  │ • My-Combo (27 free models, strategy=fallback)  ← PRIMARY│   │
│  │ • combo-free, combo-safe, combo-programming, etc.      │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow
```
User Request → Hermes (xendeep) → 9router → Provider → Response
                    │
                    ├─→ Optimizer (scans every 30m/1h)
                    ├─→ Penjaga-Token (watchdog every 5m)
                    └─→ Cron Jobs (automation)
```

---

## 👤 PROFILES

### 1. XENDEEP (Grandmaster / Mastermind)
**Path:** `/root/.hermes/profiles/xendeep/`  
**Role:** Main controller, delegator, quality gatekeeper  
**Model:** `My-Combo` (fallback chain) → `kc/nvidia/nemotron-3-ultra-550b-a55b:free`  
**Key Files:**
- `SOUL.md` — Identity, rules, emotional contract
- `config.yaml` — Hermes config, model.default, Telegram creds
- `WIKI.md` — **THIS FILE** (project wiki)
- `scripts/check_gateway.py` — Penjaga-Token v2.1 (watchdog)
- `scripts/rebuild_mycombo.py` — Auto-rebuild My-Combo (6h)
- `scripts/live_test.py` — Live test all combos
- `model_registry.md/.json` — 67 canonical models, 9 providers

**Delegation Map:**
| Task | Delegate |
|------|----------|
| Hermes optimization | Zork (zork--hermes-opt) |
| GitHub research | xendeep--riset-github |
| Novel writing | Bao, Yan, Tutu (critics) |
| Content generation | content-creator-daemon |

---

### 2. OPTIMIZER (Autonomous Scanner)
**Path:** `/root/.hermes/profiles/optimizer/`  
**Role:** Continuous observation, diagnosis, radical idea generation  
**Model:** Inherits from parent (no_agent scripts)  
**Components:**
| File | Schedule | Purpose |
|------|----------|---------|
| `scripts/optimizer_scan.py` | 30 min | Full-stack Python scanner |
| `scripts/optimizer_radical.js` | 1 hour | Node.js AST/dependency analysis |
| `scripts/optimizer_report.py` | On demand | Markdown report generator |
| `scripts/optimizer_nightly_sync.sh` | 01:00 WIB | Git commit + push + Telegram report |
| `state/optimizer-ideas.json` | Persistent | Ranked idea backlog (17 ideas) |
| `reports/*.md` | Per run | Human-readable reports |

**Idea Backlog Categories:**
- 🚀 **Radical** (12): Architecture-changing, high effort/impact
- 🔧 **Practical** (5): Code quality, reliability, immediate wins

---

### 3. ZORK (Infrastructure Executor)
**Path:** `/root/.hermes/profiles/zork/`  
**Role:** Heavy lifting, memory management, server maintenance  
**Model:** `gemini/gemini-3.5-flash-lite` (primary), `cbai/deepseek-v4.1-flash` (fallback)  
**Specialized Profiles:**
- `zork--hermes-opt` — Hermes optimization tasks

---

### 4. CRITICS (Novel Evaluation)
| Critic | Persona | Focus |
|--------|---------|-------|
| **Bao** | Analytical | Structure, logic, pacing |
| **Yan** | Detail-oriented | Consistency, facts, continuity |
| **Tutu** | Humor/Xianxia | Entertainment, genre tropes, flavor |

**Permanent in memory** — auto-loaded for novel generation.

---

### 5. OTHER PROFILES
| Profile | Purpose | Model |
|---------|---------|-------|
| `novel` | Novel writing | `upstage/solar-mini4:free` |
| `webtovel` | Web novel tasks | `combo-safe` |
| `yan` | Yan critic tasks | `cbai/deepseek-v4.1-flash` |
| `bao` | Bao critic tasks | `stepfun/step-3.7-flash:free` |
| `tutu` | Tutu critic tasks | `nvidia/nemotron-3-super-120b-a12b` |
| `xendeep--optimasi-hermes` | Hermes optimization research | `x-ai/grok-4.6` |
| `xendeep--riset-github` | GitHub research | `cbai/deepseek-v4.1-flash` |
| `xendeep--pustakawan` | Librarian/research | `cbai/deepseek-v4.1-flash` |

---

## ⏰ CRON JOBS & AUTOMATION

### Active Jobs (from `hermes cron list`)

| Job ID | Name | Schedule | Mode | Script | Status |
|--------|------|----------|------|--------|--------|
| `0e081a8e5487` | **penjaga-token** | `*/5 * * * *` (5 min) | no_agent | `check_gateway.py` | ⚠️ Failing (ALERT) |
| `b39f19ff83c6` | model-catalog-watcher | `0 8 * * *` (daily 08:00) | no_agent | `model_watcher.py` | ✅ OK |
| `c8a8ca909b82` | 9router-daemon | Every 1 min | no_agent | `9router_daemon.sh` | ❌ Script not found |
| `54b6f224aeca` | content-creator-daemon | Every 60 min | no_agent | `content_creator.py` | ❌ Script not found |
| `ee5953c86e59` | 9router-watchdog | Every 2 min | agent | (none) | ❌ Error (anthropic creds) |
| `fb1fb65dca9d` | novel-dewan-kritikus-generator | `0 9 * * *` (daily 09:00) | agent | (none) | ❌ Error (gemini creds) |
| `3579d94d285c` | optimizer-radical-scan | Every 1 hour | no_agent | `optimizer_radical.js` | ✅ Active |
| `723f91a6d6bd` | optimizer-nightly-sync | `0 18 * * *` (01:00 WIB) | no_agent | `optimizer_nightly_sync.sh` | ✅ Active |
| `4d1568c51df7` | optimizer-scan | Every 30 min | no_agent | `optimizer_scan.py` | ✅ Active |
| `59400d822568` | wiki-sender | Every 1 min | no_agent | `send_wiki.sh` | ✅ Active |

### Script Locations
| Script | Actual Location | Cron References |
|--------|-----------------|-----------------|
| `check_gateway.py` | `/root/.hermes/scripts/` + `/root/.hermes/profiles/xendeep/scripts/` | penjaga-token |
| `9router_daemon.sh` | `/root/.hermes/scripts/` | 9router-daemon |
| `content_creator.py` | `/root/.hermes/scripts/` | content-creator-daemon |
| `optimizer_*.py/js` | `/root/.hermes/profiles/optimizer/scripts/` | optimizer jobs |
| `send_wiki.sh` | `/root/.hermes/scripts/` | wiki-sender |

### Fix Needed
- **9router-daemon** & **content-creator-daemon**: Scripts exist in `/root/.hermes/scripts/` but cron looks in `/root/.hermes/profiles/xendeep/scripts/` → Need to update cron `workdir` or copy scripts
- **penjaga-token**: Failing with "all models failed" — OpenRouter rate limited, Gemini quota exhausted
- **9router-watchdog** & **novel-generator**: Using agent mode but missing provider credentials

---

## 🤖 MODEL MANAGEMENT

### My-Combo (Primary)
**Strategy:** `fallback` (try in order, skip failed)  
**Sticky Round Robin Limit:** 1  
**Auto Switch:** true  
**Models (27, all free-tier):**

| Priority | Model | Provider | Status |
|----------|-------|----------|--------|
| 1 | `nemotron-3-ultra-550b-a55b:free` | **kc** | ✅ Working (~2s) |
| 2-8 | `particle-1`, `ernie-5.5-flash`, `nemotron-3.5`, `nemotron-3-ultra`, `nemotron-nano`, `liquid/lfm`, `openrouter/free` | openrouter | Free pool |
| 9-16 | `nemotron-nano`, `ernie`, `nemotron-3.5`, `nemotron-3.5-super-vl`, `liquid/lfm`, `recursive/flint`, `inclusionai/ling`, `reflection/beam` | **kc** | KiloCode free |
| 17-27 | `big-pickle`, `mimo`, `deepseek-v4.1`, `iceman`, `beam`, `flint-40b`, `nemotron-super-vl`, `jev`, `nemotron-lightning`, `hy4`, `seaglass` | **oc** | OpenCode free |

### Provider Connections (Active = 3)

| Provider | Account | Auth | Priority | Status |
|----------|---------|------|----------|--------|
| openrouter | opnroute | apikey | 1 | ⚠️ Active but **backoffLevel: 15** (rate limited) |
| kilocode | mybeesigmaone@gmail.com | oauth | 1 | ✅ Active |
| kilocode | boyninorosal@gmail.com | oauth | 2 | ✅ Active |

### Dead Providers (16, `isActive=0`)
- codebuddy-intl (2 accounts) — OAuth expired
- qoder (ninorosalv@gmail.com) — 403 Forbidden
- gemini — 429 Quota exceeded
- minimax-code-global — OAuth issues
- nous — Not configured
- anthropic — No credentials
- etc.

### Auto-Rebuild (Integrated in Penjaga-Token)
- **Interval:** 6 hours (21600s)
- **State:** `state/rebuild-mycombo.json` (`last_rebuild` timestamp)
- **Logic:** Fetch `/v1/models` → Filter free (`free` suffix, `oc/`, `kc/` prefix) → Prioritize → Update combo
- **Backup:** DB backed up before each rebuild (`data.sqlite.bak-rebuild-<timestamp>`)

---

## 🌐 9ROUTER GATEWAY

**Endpoint:** `http://localhost:20128/v1`  
**Database:** `/root/.9router/db/data.sqlite`  
**Tables:** `providerConnections`, `combos`, `settings`, `usageDaily`, `apiKeys`

### Key Settings
```json
{
  "comboStrategies": {
    "My-Combo": {
      "strategy": "fallback",
      "stickyRoundRobinLimit": 1,
      "autoSwitch": true
    }
  }
}
```

### Usage (2026-11-28)
- **Requests:** 230
- **Cost:** $0.79 (mostly gemini-3.5-flash-lite before My-Combo switch)
- **Cache Hit:** 86%
- **Peak (2026-11-27):** $7.73 (codebuddy $5.08 + gemini $2.61)

### Watchdog (External Cron)
- **Job:** `ee5953c86e59` (every 2 min)
- **Script:** `/root/.9router/daemon.sh` → restarts 9router if dead
- **Log:** `/root/.9router/watchdog.log` + `/tmp/9router-daemon.log`

---

## 🔭 OPTIMIZER PROFILE

*See detailed section in [WIKI.md](./WIKI.md#optimizer-profile-autonomous-hermes-optimizer)*

### Current Idea Backlog (17 ideas)

**🚀 Radical (12):**
1. Quota-Aware Model Router (very high impact)
2. Semantic Context Compression via Local Embeddings (very high)
3. Replace 9router polling with gRPC streaming (very high)
4. Hermes as a Library, Not a Process (very high)
5. Local tiny router LLM for smart model selection (high)
6. Service Discovery / Config-Driven Endpoints (high)
7. Provider-Agnostic Model Capability Matrix (high)
8. Declarative Skill Composition YAML→Graph (high)
9. Event-Driven Hermes (Webhooks > Polling) (high)
10. In-process scheduler replacing system cron (medium)
11. Git-backed config with semantic merge (medium)
12. Unified SSE/JSON Parser as WASM (high)

**🔧 Practical (5):**
1. Unified Error Handling Middleware (high)
2. Shared JSON/SSE Parser Library (high)
3. Provider Health Scoring & Auto-Rotation (high)
4. Break Circular/Heavy Dependencies (medium)
5. Convert agent cron jobs to no_agent scripts (high) — *Already done for most*

### Nightly Sync (01:00 WIB / 18:00 UTC)
1. Run Python scanner
2. Run Node.js radical engine
3. Generate Markdown report
4. Git commit & push (SSH)
5. Send Telegram summary

---

## 📜 HISTORY & KEY DECISIONS

### 2026-11-28 — Major Milestones

| Time | Decision | Rationale |
|------|----------|-----------|
| Morning | Created Xendeep profile as Grandmaster | Need single controller for multi-agent system |
| Morning | Built Penjaga-Token v2.1 | Hermes model switching was manual, unreliable |
| Morning | My-Combo cleanup 97→27 models | 80 dead entries causing latency (round-robin stuck) |
| Morning | Strategy: round-robin → fallback | Fallback skips dead entries instantly |
| Morning | 16 dead providers → `isActive=0` | Reduce DB noise, faster queries |
| Morning | Auto-rebuild My-Combo integrated into Penjaga-Token | Single watchdog, 6h interval, state persisted |
| Morning | All cron jobs → `no_agent=True` + scripts | Zero token cost, deterministic, faster |
| Morning | Fixed `parse_response` for SSE streaming | 9router returns hybrid JSON+SSE, was breaking |
| Morning | Model Registry created (67 canonical models) | Cross-provider classification proven: same model ≠ same limits |
| Morning | Git repo initialized + SSH key + push | Version control for all config/scripts/docs |
| Morning | **Optimizer profile created** | Autonomous continuous improvement |
| Morning | Cron parser fixed in Optimizer scanner | Now correctly detects 6 jobs, 4 no_agent |
| Morning | Nightly sync cron (01:00 WIB) created + tested | Automated docs + Git + Telegram reporting |

### Key Technical Decisions

| Decision | Why |
|----------|-----|
| **Fallback > Round-Robin** | Round-robin with sticky=1 tries dead entries sequentially → high latency. Fallback jumps immediately. |
| **Free-tier only in My-Combo** | Target $0/day. Paid models in separate combos. |
| **Per-provider model classification** | Same canonical model (e.g., nemotron-3-ultra:free) has different rate limits per provider (kc vs openrouter vs cl). |
| **Penjaga-Token owns rebuild** | Single watchdog = single source of truth. No cron drift. |
| **no_agent cron scripts** | LLM-driven cron wastes tokens, non-deterministic. Scripts = fast, reliable, auditable. |
| **SSH for Git push** | User won't share PAT. SSH key once, then passwordless. |
| **Telegram for all notifications** | User prefers Telegram, single chat ID (6846685643). |

---

## 🔧 TROUBLESHOOTING

### Penjaga-Token ALERT: "all models failed"
**Cause:** All priority combos exhausted (OpenRouter rate limited, Gemini quota full)  
**Fix:**
1. Check `state/penjaga-token.json` for `consecutive_fails`
2. Wait for OpenRouter backoff to decay (`backoffLevel` decreases over time)
3. Or add fresh OpenRouter credits ($10 → 1000 req/day)
4. Verify KiloCode accounts still valid (oauth tokens refresh)

### 9router Daemon Not Found
**Error:** `Script not found: /root/.hermes/profiles/xendeep/scripts/9router_daemon.sh`  
**Fix:** Cron `workdir` is xendeep profile but script in `/root/.hermes/scripts/`  
→ Update cron job `workdir` to `/root/.hermes` or copy script

### OpenRouter backoffLevel High (>10)
**Symptom:** `modelLock_*` timestamps recent, `backoffLevel: 15`  
**Action:** My-Combo fallback handles this (skips to KiloCode/OpenCode models). Monitor — if persistent, remove OpenRouter from active providers.

### Cron Job Not Detected by Optimizer
**Fixed:** Parser now uses `hermes cron list` table output, extracts `Mode: no-agent` → `no_agent`

### Telegram Notifications Not Arriving
**Check:**
1. Bot token valid in `config.yaml` (line 7)
2. Chat ID correct (6846685643)
3. Cron `deliver` field: `telegram:6846685643` (not `all`)
4. Bot not blocked by user

---

## 🗺 FUTURE ROADMAP

### Immediate (This Week)
- [ ] Fix 9router-daemon & content-creator-daemon script paths
- [ ] Fix penjaga-token ALERT (add OpenRouter credits or rely on KiloCode fallback)
- [ ] Fix 9router-watchdog & novel-generator credentials
- [ ] Move Optimizer cron parser to use JSON output (if Hermes adds it)

### Short-term (2 Weeks)
- [ ] Implement **Provider Health Scoring** (idea #3 practical)
- [ ] Build **Unified Error Handling Middleware** (idea #1 practical)
- [ ] Create **Shared JSON/SSE Parser Library** (idea #2 practical)
- [ ] Archive dead providers to separate table (cleanup finding)

### Medium-term (1 Month)
- [ ] **Quota-Aware Model Router** (radical #1) — Track quota in Redis, route intelligently
- [ ] **Semantic Context Compression** (radical #2) — Local embeddings for 80% token reduction
- [ ] **Local Tiny Router LLM** (radical #5) — 1B param model for model selection
- [ ] **Declarative Skill Composition** (radical #8) — YAML→DAG workflow engine

### Long-term (Quarter)
- [ ] **Hermes as Library** (radical #4) — Embed in-process, eliminate IPC
- [ ] **Event-Driven Architecture** (radical #9) — Webhooks > Polling
- [ ] **gRPC Streaming to Providers** (radical #3) — Persistent connections
- [ ] **Git-Backed Config** (radical #11) — Config as repo, PR-based changes

---

## 📁 QUICK REFERENCE: KEY FILES

```
/root/.hermes/profiles/xendeep/
├── SOUL.md                           # Xendeep identity
├── config.yaml                       # Hermes + Telegram config
├── WIKI.md                           # THIS FILE
├── model_registry.md/.json           # 67 models, 9 providers
├── analysis-9router-2026-11-28.md    # Deep analysis
├── scripts/
│   ├── check_gateway.py              # Penjaga-Token v2.1
│   ├── rebuild_mycombo.py            # My-Combo auto-rebuild
│   ├── live_test.py                  # Combo health check
│   ├── deactivate_dead.py            # Provider cleanup
│   ├── model_registry.py             # Classification script
│   └── ...
├── state/
│   ├── penjaga-token.json            # Watchdog state
│   └── rebuild-mycombo.json          # Rebuild timestamp

/root/.hermes/profiles/optimizer/
├── SOUL.md                           # Optimizer identity
├── scripts/
│   ├── optimizer_scan.py             # 30m scanner
│   ├── optimizer_radical.js          # 1h radical engine
│   ├── optimizer_report.py           # Report generator
│   └── optimizer_nightly_sync.sh     # 01:00 WIB sync
├── state/
│   ├── scan-opt-*.json               # Scan history
│   └── optimizer-ideas.json          # Idea backlog
└── reports/
    └── optimizer-report-*.md         # Generated reports

/root/.hermes/scripts/
├── check_gateway.py                  # Penjaga-Token (cron copy)
├── 9router_daemon.sh                 # 9router daemon
├── content_creator.py                # Content generator
├── send_wiki.sh                      # Wiki → Telegram
└── ...

/root/.9router/
├── db/data.sqlite                    # Main DB
├── db/data.sqlite.bak-*              # Backups
├── daemon.sh                         # 9router daemon
└── watchdog.log                      # Watchdog log
```

---

## 🔗 USEFUL COMMANDS

```bash
# Run optimizer manually
cd /root/.hermes/profiles/optimizer
python3 scripts/optimizer_scan.py
node scripts/optimizer_radical.js
python3 scripts/optimizer_report.py

# View latest report
cat reports/optimizer-report-*.md | head -100

# Check idea backlog
cat state/optimizer-ideas.json | jq '.ideas[] | {title, impact, effort, radical, status}'

# Check cron jobs
/opt/hermes-agent/bin/hermes cron list

# Check 9router health
curl -s http://localhost:20128/health
curl -s http://localhost:20128/v1/models | jq '.data | length'

# Git sync
cd /root/.hermes/profiles/xendeep
git add -A && git commit -m "msg" && git push

# Penjaga-Token manual run
python3 /root/.hermes/scripts/check_gateway.py --verbose

# View watchdog state
cat /root/.hermes/profiles/xendeep/state/penjaga-token.json
```

---

## 📝 MAINTENANCE NOTES

- **Wiki updated by:** Optimizer nightly sync (auto) + Xendeep (manual)
- **Git commits:** Nightly sync auto-commits optimizer scans + WIKI.md changes
- **Telegram reports:** Every nightly sync + cron job failures
- **Model Registry:** Re-run `model_registry.py` when 9router models change significantly
- **Dead Providers:** Review monthly — purge if `updatedAt` > 30 days old

---

*Last sync: 2026-11-28 10:56 UTC — Optimizer scan opt-1795863400*  
*Maintained by Xendeep (Grandmaster) & Optimizer (Autonomous Scanner)*