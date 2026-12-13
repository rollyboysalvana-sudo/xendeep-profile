# Dashboard Design Reference (acuan user)

Target: board :8081 "lebih sederhana, informatif, interaktif, ringan, selalu update dalam 5 menit / by refresh."

## Acuan Visual (dari link user)
- **AgentRails** (github.com/rforgeon/AgentRails) — "dashboard ops agen" Next.js: KPI di atas,
  monitor agen + eksekusi, ringkas "run your day in 10 seconds". Pola yang diadopsi:
  KPI strip di atas, kartu status agen, timeline eksekusi.
- **ClickUp blog** (clickup.com/id/blog/457078) — KPI custom + kartu pra-build + filter.
- **Dribbble Atrium** = batalkan (sulit diakses, user konfirmasi).
- **Agent-Reach** (github Panniantong) = pola internet channel ordered-fallback, bukan dashboard.

## Prinsip Desain
1. KPI strip di atas (1 baris, ringkas): update terakhir | novel aktif | video harian next | provider sehat X/Y
2. Auto-refresh 5 menit (300000ms) + indikator jam terakhir update
3. Panel Video Schedule: sedang di-render + jadwal harian + riwayat (tiktok/shorts/reels + size + TG status)
4. Sederhana: potong tab berlebih, jangan spam fetch semua view
5. Ringan: 1 fetch server-side, bukan N fetch client-side

## State
- /root/novel/state/video/schedule.json — rotasi + riwayat + status render
- Endpoint: GET /api/video-schedule (pola baca_review, disk on-the-fly)
