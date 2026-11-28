---
name: troubleshoot-hermes-dashboard
version: 1.0.0
description: Fix headless serve vs dashboard port 9119 conflict when web UI shows headless backend error
category: devops
---

# Troubleshoot Hermes Dashboard — Port 9119 Conflict

## Trigger
Error JSON: `{"error":"Headless backend (hermes serve): web UI disabled — use hermes dashboard for the browser UI."}`

## Root Cause
`hermes serve` (headless API backend) binds port 9119 and stays resident. `hermes dashboard` needs the same port for the web UI. If `serve` starts first, dashboard fails to bind.

## Fix

1. **Kill the headless serve process**
   ```bash
   ps aux | grep "hermes serve" | grep -v grep
   kill -9 <PID>
   ```

2. **Start dashboard on the same port**
   ```bash
   hermes dashboard --port 9119 --skip-build
   ```
   - `--skip-build` avoids npm build (slow, may fail in CI/Termux).
   - Dashboard also serves the API, so `serve` is not needed separately.

3. **Verify**
   ```bash
   curl -sS -o /dev/null -w "%{http_code}\n" http://127.0.0.1:9119
   # Expected: 200
   ```

## Prevention
- Never run `hermes serve` and `hermes dashboard` together on the same port.
- If you need both API + web UI, use `dashboard` only (it includes the API).
- If you need API-only (gateway, cron), use `serve` and accept no web UI.

## Pitfalls
- `hermes dashboard` without `--port` may pick a different port if 9119 is taken. Check output for `HERMES_DASHBOARD_READY port=...`.
- Browser cache may show old error. Hard refresh (Ctrl+Shift+R) or incognito.
- On Termux/Proot, bind is `127.0.0.1` only. Access from same device or tunnel.

## One-liner (emergency)
```bash
kill -9 $(pgrep -f "hermes serve") 2>/dev/null; sleep 1; hermes dashboard --port 9119 --skip-build
```