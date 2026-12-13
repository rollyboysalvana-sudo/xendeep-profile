# Layer 3 — Architect Design Briefs (untuk review mastermind)

## Idea #3: Quota-Aware Model Router
**Status:** RISK — perlu redesign 9router, bukan incremental
**Design doc dibutuhkan:**
- Data model: track per-provider quota dari response headers (X-RateLimit-*)
- Strategi: predict exhaustion (moving average 30m), pre-warm fallback
- Implementasi: patch ke 9router `router()` sebelum dispatch
- Effort estimasi: 2-3 sesi + regression test
**Blocker:** 9router = symlink OmniRoute — perlu cek apakah OmniRoute support quota headers

## Idea #4: Semantic Context Compression via Local Embeddings
**Status:** HIGH VALUE — hemat 80% token di long conversation
**Design doc dibutuhkan:**
- Embedding model: sentence-transformers (all-MiniLM-L6-v2, 22M params) — local, CPU-only
- Pipeline: tiap 10 messages → compress ke vector → retrieve top-K relevant saat context window full
- Storage: SQLite FTS5 (sudah ada di kanban.db pattern)
- Effort estimasi: 1-2 sesi
**Blocker:** install sentence-transformers + torch — cek resource tersedia

## Idea #1: Replace 9router Polling with gRPC Streaming
**Status:** RADICAL — jangan eksekusi dulu
**Alasan reject sementara:**
- OmniRoute = HTTP-only, tidak support gRPC
- Cost/benefit tidak sebanding dengan effort (very high)
- Tunda sampai OmniRoute support atau ganti stack
**Keputusan: REJECT sampai ada sinyal dari upstream**

## Idea #2: Hermes as a Library (in-process)
**Status:** RADICAL — butuh perubahan fundamental Hermes core
**Tidak bisa di eksekusi oleh tim Xendeep** — ini feature Hermes Agent, bukan project kita
**Aksi:** Submit proposal ke Hermes Agent (Nous Research) via GitHub issues
**Status: PARKED — out of scope**
