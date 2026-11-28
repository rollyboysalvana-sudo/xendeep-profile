---
name: 9router-management
description: Manage 9router SQLite database passwords and settings for user recovery, plus crash diagnosis and auto-restart watchdog.
---

# 9router Management

## Resetting 9router Password via SQLite

When 9router login is lost or locked out, update the SQLite database directly using Python.

### Steps:
1. Locate the SQLite database: `~/.9router/db/data.sqlite`
2. Run a Python one-liner to update the settings JSON password field with a bcrypt hash (e.g., `admin123` hash):
```python
import sqlite3, json
db = sqlite3.connect('/root/.9router/db/data.sqlite')
rid, data = db.execute('SELECT id, data FROM settings').fetchone()
d = json.loads(data)
d['password'] = '$2b$10$m.FXbHtGJOQcgK0Ung6IhO7.j99yhyGkna5/e//WabqBB9PP6/uYe' # admin123
db.execute('UPDATE settings SET data=? WHERE id=?', (json.dumps(d), rid))
db.commit()
```

## Detecting Why 9router Crashes

- **9router rarely survives as a daemon in PRoot** (`~/.hermes` / Termux-style environment). The app server (`app/server.js`) boots fine but exits under load, and there is no systemd user instance to supervise it.
- Always check with the multi-tool, not one command:
  - `ps aux | grep 9router` — is the process alive?
  - `curl -s -m 2 http://localhost:20128/v1/models` — is the gateway responding?
  - `tail /tmp/9router-daemon.log` — last error from the backgrounded launch.

## Auto-Restart Watchdog (Recommended)

Because 9router crashes repeatedly and the exact root cause is not yet isolated, treat it as transient and keep a watchdog on it. The pattern used from this session:

**Cron job** `9router-watchdog`, every 2 minutes:
```bash
if ! pgrep -f 9router >/dev/null; then
  echo "ALARM: 9router DOWN at $(date)" >> /root/.9router/watchdog.log
  nohup /root/.nvm/versions/node/v26.13.1/bin/9router >> /root/.9router/watchdog.log 2>&1 &
  echo "RESTARTED at $(date)" >> /root/.9router/watchdog.log
fi
```

This keeps 9router alive in environments where systemd user services do not work (PRoot lacks `$DBUS_SESSION_BUS_ADDRESS`). Do not assume `systemctl --user enable 9router` works here.

## Common Failure Signals

| Symptom | Likely cause |
|---|---|
| `curl localhost:20128` returns nothing (exit 7) | Gateway down; process died after boot |
| `9router` CLI exits with timeout (exit 124) | App server (`app/server.js`) started then died |
| `ps` shows no 9router but DB file is present | Runtime crash, watchdog restarting it |
| `data.sqlite-wal` / `data.sqlite-shm` present | SQLite WAL mode active; not a crash, normal |

## Running 9router Directly (Bypassing the Unreliable Launcher)

In this Proot/Termux-style box the packaged `9router` launcher frequently leaves the Next.js app server running with no listener. A more trustworthy invocation is to run `app/server.js` directly and let a watchdog own the process:

```bash
# Start directly (not the 9router launcher)
cd /root/.9router
nohup /root/.nvm/versions/node/v26.13.1/bin/node \
  /root/.nvm/versions/node/v26.13.1/lib/node_modules/9router/app/server.js \
  > /tmp/9router-daemon.log 2>&1 &

# OR use the small wrapper script
/root/9router-run.sh
```

Verification (multi-tool, not one command):
```bash
ps -eo pid,ppid,stat,etime,cmd | grep -E "server.js|9router" | grep -v grep
curl -s -m 3 -o /dev/null -w "http=%{http_code}\n" http://localhost:20128/v1/models
tail -5 /tmp/9router-daemon.log
```

## Watchdog (Recommended)

Create a cron job `9router-watchdog` every 2 minutes:

```bash
if ! pgrep -f 9router >/dev/null; then
  echo "ALARM: 9router DOWN at $(date)" >> /root/.9router/watchdog.log
  cd /root/.9router
  nohup /root/.nvm/versions/node/v26.13.1/bin/node \
    /root/.nvm/versions/node/v26.13.1/lib/node_modules/9router/app/server.js \
    >> /root/.9router/watchdog.log 2>&1 &
  echo "RESTARTED at $(date)" >> /root/.9router/watchdog.log
fi
```

Do not assume `systemctl --user enable 9router` works in PRoot (`$DBUS_SESSION_BUS_ADDRESS` is unset). A supervisor `9router` program (`autorestart=true`) is an alternative. The watchdog pattern may be the correct long-hold fix until the proot port-binding bug is isolated.
