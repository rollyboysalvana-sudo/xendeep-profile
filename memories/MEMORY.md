Environment: Linux PRoot (Termux-style, no systemd user instance). Node via nvm v26.13.1 at /root/.nvm/versions/node/v26.13.1. 9router gateway localhost:20128. 9router crashul berulang; watchdog cron ee5953c86e59 (every 2m) me-restart, logged /root/.9router/watchdog.log + /tmp/9router-daemon.log. 9router-management skill updated with crash diagnosis + auto-restart pattern.
§
User suka output file PDF, bukan teks chat saja. Kirim via MEDIA: <path>.
§
User ingin novel diterjemahkan ke Bahasa Indonesia; nama diri & istilah dunia JANGAN diterjemahkan (pakai placeholder token sebelum kirim ke translator).
§
Gateway AI lokal Hermes di http://localhost:20128/v1 (OpenAI-compatible, key di /root/.hermes/profiles/xendeep/config.yaml). Endpoint /v1/models terbuka; chat butuh Bearer key. Gateway paksa SSE streaming walau stream:false — parser harus handle JSON + chunks 'data:'. Tak ada endpoint kuota publik, jadi kuota diukur via test call kecil. `hermes` di PATH error proot — selalu pakai /opt/hermes-agent/bin/hermes + HERMES_PROFILE=xendeep. Model tercepat terpilih: gemini/gemini-3.5-flash-lite.
§
User peduli token: tanya 'boros token ga' sebelum tugas besar. Prefer proses di terminal/background, bukan context LLM.
§
User dislikes chasing speed under time pressure. When processes get interrupted or slow, prefers "slow down", one step at a time, verify before continuing — rapid retries are what cause the cutoffs.
§
Watchdog 'penjaga-token' v2 aktif via cron no_agent (tiap 5m, 0 token) dengan hysteresis (FAIL_THRESHOLD=2), cooldown (900s), dan auto-recovery. State: `state/penjaga-token.json`. Telegram status baca dari `~/.hermes/profiles/xendeep/gateway_state.json`.
§
User suka pengembangan aplikasi modular (multi-provider, multi-akun pool, TUI interaktif dengan rich, dan background daemon service dengan pencarian/healthcheck endpoint via internet).
§
User menulis novel cultivation Nusantara untuk karyakarsa.com, memilih unggah manual.
§
Dewan Kritikus Novel (permanen): Bao (analitik/sarkas), Yan (serius/detail), Tutu (kocak/Xianxia addict). Wajib review tiap bab.