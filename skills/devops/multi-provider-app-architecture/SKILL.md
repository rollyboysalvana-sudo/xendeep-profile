---
name: multi-provider-app-architecture
version: 1.0.0
description: Architecture and patterns for building local multi-account provider pools, web discovery search, zero-dependency dashboards, and auto-rotation engines in Hermes profiles.
---

# Multi-Provider App Architecture & Local Port Conventions

## Trigger
Building or maintaining local custom tools, dashboards, or multi-account gateway rotation apps inside Hermes profiles.

## Core Patterns
1. **Multi-Account Pool & Auto-Rotation**:
   - Store configs in JSON (`~/.config/multi_prov/config.json`).
   - Implement transparent auto-rotation upon hitting error codes `429`, `401`, or `403`.
2. **Zero-Dependency Web Dashboards**:
   - Avoid heavy external web frameworks (`fastapi`, `uvicorn`) when port conflicts or missing dependencies occur. Use Python's built-in `http.server` combined with static HTML/JS (e.g., Chart.js via CDN).
3. **Port Allocation Rules**:
   - **Never bind port 9119** for custom apps or local dashboards — that port is reserved exclusively for Hermes headless serve / dashboard. Use alternative ports like `8999` or `8080`.
4. **Web Discovery & Health Checking**:
   - Track request latency (`delay_ms`) and perform parallel/batch health checks on default or discovered provider URLs.
5. **Multi-Agent Task Orchestration Pattern**:
   - For multi-agent CLI apps, use a structured pipeline where specialized agents (`Researcher`, `Coder`, `Reviewer`) are coordinated sequentially or in parallel by an `Orchestrator` using the local multi-provider engine.

## Pitfalls
- Binding occupied ports leads to `Address already in use` or conflicts with Hermes core services.
- Hardcoding API keys in code instead of using stateful JSON pool configs.
