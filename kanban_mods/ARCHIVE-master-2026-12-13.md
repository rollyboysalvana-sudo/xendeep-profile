# ARSIP MASTER — Dashboard + Video + Tim (2026-12-13)

Update: 2026-12-13. Sumber kebenaran kerjaan yang UDAH DIKOMIT / LIVE.
Cek: `curl` / `git log` di bawah, bukan klaim.

---

## A. DASHBOARD (server)

### 1. Kanban Board Dalang — port 8081 (LIVE, commit e827344)
- File: `/root/kanban_board_dalang.py` (Python f-string 1-file, SO_REUSEADDR, auto-respawn kanban_auto.sh)
- Verify: `curl http://localhost:8081/` = 200
- Endpoint (semua 200):
  | Endpoint | Fungsi |
  |---|---|
  | /api/tasks | kanban cards (52) |
  | /api/novels, /api/novel-part, /api/draft, /api/review | tab Baca |
  | /api/ide | tab Ide |
  | /api/monitoring, /api/provider-mgmt | tab Monitor/Providers |
  | /api/ptb, /api/control | tab PTB/Control |
  | /api/schedule | tab Jadwal (novel) |
  | /api/video-schedule | tab Video (baca_video_schedule) |
  | /api/info-header | info-bar header (baca_info_header) |
  | /api/swarm | tab Swarm (baca_swarm) ← BARU |
  | /api/quota-router | router gateway 3-in-1 |
- Panel/Tab: Semua, Novel(baca/ide/jadwal), Sistem(monitor/provmgmt/ptb/control/video/swarm)
- Header: info-bar (update HH:MM | novel N bab | video HH:MM | render status) + auto-refresh 5m
- Git: e827344 (swarm), 74bca0c (video panel), 4a0bc41 (D-04)

### 2. Hermes WebUI — port 8787 (LIVE, proses 7021)
- Repo: `/root/hermes-webui` (nesquena/hermes-webui, Next.js/vanilla, clone)
- Akses: `http://127.0.0.1:8787` (SSH tunnel utk luar)
- Full parity CLI ngomong ke profil xendeep
- Start: `HERMES_WEBUI_PYTHON=/opt/hermes-agent/bin/python3 bootstrap.py --foreground`
- Log: ~/.hermes/webui.log

### 3. OmniRoute / 9router — port 20128 (LIVE, 307)
- Gateway model (v16.4.2), proses 9741
- Router Phase1+2 done: quota_router+quota_fill+exhaustion_predictor+prewarm
- Wiki: /root/kanban_mods/GATEWAY-ROUTER-WIKI.md

### ACUAN DESAIN (referensi, jangan install)
- AgentRails (github rforgeon/AgentRails) = pola KPI-atas ringkas
- SwarmOps (github nesaminua/agent-orchestration-dashboard) = pola mission-control 4-panel
- Dribbble Atrium = batalkan
- Detail: /root/kanban_mods/DASHBOARD-DESIGN-REF.md

---

## B. VIDEO QUOTE NOVEL (Sewa Jiwa)

### Pipeline + template (commit terakhir)
- Template: `/root/.hermes/profiles/tike/skills/tike-video/templates/ffmpeg-v6c-centered.sh`
  - Font Righteous (hook, putih+border merah) / Bungee (CTA "xEndEep"), transisi dissolve halus
- Pool quote: `/root/.hermes/profiles/tike/workspace/hooks_daily_v1.txt` (14, verbatim, tanpa nama tokoh, kata halus meniadakan/pergi)
- Hook file: daily/hook_tiktok.txt(7) / hook_shorts.txt(5) / hook_reels.txt(3)

### Render final 2026-12-12 (ke-TG True)
- tiktok_20261212.mp4 (32s, 26M), shorts_20261212.mp4 (19s, 17M), reels_20261212.mp4 (13s, 10M)
- Jalur C HyperFrames: hf-quotes/renders/hf-quotes_2026-12-12_20-54-43.mp4 (34s, 2M, crossfade+caret CSS-only)

### Cron harian (READY, belum diaktifkan)
- Skrip: `/root/.hermes/profiles/xendeep/scripts/video_daily.py` (313 baris, dry-run lulus 7/7)
- Brief: /root/kanban_mods/CRON-VIDEO-DAILY-BRIEF.md
- State: /root/novel/state/video/schedule.json (riwayat + rotasi + render status)
- Aktivasi: cron job no_agent=True schedule '0 7 * * *'

---

## C. TIM (profil asisten)
| Profil | Peran | Skill | Status |
|---|---|---|---|
| xendeep | Manajer/Orkestrator (gw) | omh-patterns, team-orchestration | aktif |
| riset | Perdalam ide + brief (non-eksekusi) | riset-brief | baru, brief swarm+cron |
| swarm-dash | Eksekusi dashboard+cron | swarm-dash-exec | selesai panel Swarm |
| kurasi | Inventaris skill tim + usulan | kurasi-inventaris | SOUL+skill+HWSW siap, inventaris belum |
| zork | Paralel/teknis | - | - |
| rezer | One-shot builder | - | sering stall tugas besar |
| tike | Maker video novel | tike-video | pipeline beres |
| tim novel | 5 kritikus | role-sage-alkemis | Bao/Yan/Tutu/Sage/Alkemis |

Rule peran (2026-12-13): Xendeep = penampung ide + manager + delegator. 9-step pipeline.
Tim solid: terbaik, smart, berpengalaman, cara kerja efektif, bisa kerja sama.

---

## D. QUE / MENYUSUL (jangan ke-lupa)
- [ ] Aktivasi cron video harian (skrip ready, tinggal cronjob create + approve)
- [ ] Kurasi inventaris (misi1: tabel tim + usulan skill upgrade, gate approval)
- [ ] Panel Swarm: commit e827344 beres; opsional: polakan lagi ala Signoz (link user, belum diproses)
- [ ] Novel daily: cron 82940df0459c + fb1fb65dca9d (2 LLM agent)
- [ ] IDE-PLAN discovered open: D-01 OFM live-sync, D-02 humanizer, D-05, D-06, D-09, D-13

## E. GIT LOG (bukti kerja)
e827344 swarm panel
<template commit> video CTA xEndEep + font
18948e6 video schedule state
74bca0c dashboard video panel + info-bar + auto-refresh 5m
4e5db93 brand Karyakarsa→xEndEep
4a0bc41 IDE-PLAN D-04 HyperFrames implemented
