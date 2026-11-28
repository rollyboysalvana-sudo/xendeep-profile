---
name: karyakarsa-automation
description: 'Automate content publishing and browser workflows for Karyakarsa using Python Playwright headless scripts. Use when you need to: (1) access Karyakarsa platform programmatically, (2) handle headless browser tasks and record session states, (3) manage local draft text files for publication.'
license: MIT
metadata:
  author: xendeep
  version: "1.0.0"
---

# Karyakarsa Automation & Publishing

Framework for browser automation and content delivery to Karyakarsa.

## Core Principle

**Headless reliability over visual interaction.** Since standard server environments lack graphical X11 displays, use Playwright in `headless=True` mode for automated page probes, screenshots, and session verification.

## Multi-Agent Editorial Board Pattern
Untuk novel serial 500 part Nusantara di Karyakarsa, naskah wajib melalui dewan kritikus bertingkat sebelum dipublikasikan:
1. **Bao**: Analitik, matematis, logis, agak sarkas.
2. **Yan**: Serius, suka bedah detail sesuatu dengan sangat mendalam.
3. **Tutu**: Ceria, kocak, anti-klenik, Xianxia addict (mengidolakan Wang Lin, Han Li, penulis Er Gen).

1. **Prepare Content:** Store chapter texts locally under plain text files (e.g., `test_chapter.txt`).
2. **Execute Automation:** Run Playwright headless scripts via isolated Python virtual environments (`venv`).
3. **Verify State:** Capture snapshots or screenshots to confirm proper target routing (`/feed` or dashboard).

## Common Mistakes

| Mistake | Why It Fails | Fix |
|---|---|---|
| Launching `headless=False` on a headless Linux server | Fails due to missing X11 `$DISPLAY` server or dbus | Always use `headless=True` or `xvfb-run` |
| Direct interactive login without human handling | Cloudflare and CAPTCHA challenge automated logins | Use clipboard copy methods and allow manual fallback if needed |

## Quick Diagnostic

| Question | If No | Action |
|---|---|---|
| Does Playwright launch successfully? | Missing Chromium binaries | Run `playwright install chromium` |
| Is the environment isolated? | Pip permission errors (PEP 668) | Use Python virtual environments (`venv`) |
