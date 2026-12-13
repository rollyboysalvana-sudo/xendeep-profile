# ARSIP KERJA 2026-12-12/13 (video + dashboard)

## DELIVERABLE SUDAH DIKOMIT (siap lanjut, JANGAN re-kerja)
### Video quote novel Sewa Jiwa (semua ke-TG True)
- Pool quote: /root/.hermes/profiles/tike/workspace/hooks_daily_v1.txt (14 quote, verbatim, tanpa nama tokoh, kata halus: meniadakan/pergi)
- Template final: /root/.hermes/profiles/tike/skills/tike-video/templates/ffmpeg-v6c-centered.sh
  - font Righteous (hook 64px, putih + border merah), CTA Bungee "xEndEep", transisi dissolve halus
- Render final:
  - tiktok_20261212.mp4 (32s, 26M), shorts_20261212.mp4 (19s, 17M), reels_20261212.mp4 (13s, 9.8M)
  - Jalur C HyperFrames: hf-quotes/renders/hf-quotes_2026-12-12_20-54-43.mp4 (34s, 2M, crossfade+caret CSS-only, data-no-timeline)
- State: /root/novel/state/video/schedule.json (riwayat + rotasi + render status)

### Dashboard :8081 (board kanban_board_dalang.py) — WIRE-IN SELESAI, commit 74bca0c
- Helper Python: baca_video_schedule() / baca_info_header() (Zork)
- Endpoint: GET /api/video-schedule, GET /api/info-header
- Tab "🎬 Video" + view div + info-bar header
- JS: muatVideo/renderVideoPanel/startVideoRefresh + muatInfoBar/startAutoRefresh (30s panel, 5m info-bar)
- terapkanView data-driven (10 view)
- Verify: curl /api/video-schedule=200, /api/info-header=200, markers HTML ada
- Commit: 74bca0c (wire-in) + 18948e6 (state update)

## MODUL YANG MASIH MENGGANTI (tambahkan nanti, pelan-pelan, sesuai acuan SwarmOps)
- Panel "Swarm/Mission Control" di board (pola SwarmOps: stat cards + agent map + message stream + active tasks)
  - Source data asli (bukan mock):
    - cron jobs: /root/.hermes/profiles/xendeep/cron/jobs.json (18 job: gateway-watchdog 3m, optimizer-scan 30m, provider-quota-fill 30m, dll)
    - provider health: /root/kanban_mods/provider_health_report.json (aihorde score 100, v1 latency)
    - gateway :20128 (OmniRoute) — cek HTTP
    - video schedule: /root/novel/state/video/schedule.json
    - 5 kritikus tim novel (Bao/Yan/Tutu/Sage/Alkemis)
  - Pola: KPI strip di atas (ala AgentRails), ringan, auto-refresh 5m
- Cron harian 1 video/hari semua platform + auto-kirim TG (pipeline: pool hook -> render 3 format -> ffprobe verify -> kirim TG -> update schedule.json -> dashboard)

## REFERENSI ACUAN DASHBOARD
- /root/kanban_mods/DASHBOARD-DESIGN-REF.md
- AgentRails (github.com/rforgeon/AgentRails) = KPI-atas ringkas
- SwarmOps (github.com/nesaminua/agent-orchestration-dashboard) = pola panel mission-control
- Dribbble Atrium = batalkan

## RULE PERAN XENDEEP (2026-12-13)
Xendeep = penampung ide + manager + delegator. JANGAN eksekusi sendiri. Delegasi ke tim.
