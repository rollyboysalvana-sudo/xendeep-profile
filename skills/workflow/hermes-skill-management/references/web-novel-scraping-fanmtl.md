# Web Novel Scraping — fanmtl.com

Pattern for building a "read + analyze a web novel" assistant skill: a rate-limited fetcher script, a literal-content-to-clean-paragraph extractor, and a report generator.

## Site structure (verified)

| Purpose | URL pattern |
|---|---|
| Genre browse | `https://www.fanmtl.com/list/<genre>/all-<sort>-<page>.html` |
| Novel page | `https://www.fanmtl.com/novel/<slug>.html` |
| Chapter list (paginated, ~100/page) | `https://www.fanmtl.com/novel/<slug>_<n>.html` |
| Chapter content | same as above — **`_<n>` is the chapter number**, not a page index |
| Numeric-ID variant | `https://www.fanmtl.com/novel/<digits>.html` |
| Search | `https://www.fanmtl.com/search/?keyword=<urlencoded>` |

Chapter body lives in `div.chapter-content`. Slugs look like `i-can-copy-talents` or `kks13269`.

Note: `fanmtl.com` resolves fine through Cloudflare, but `_<n>` URLs are chapters — a naive assumption that they are chapter-list pages leads to extracting the wrong div.

## Extraction recipe

1. Regex-grab the `chapter-content` div up to the next `chapternav` / `recommends` / `footer` div.
2. Strip `<script>`/`<style>`, convert `<br>` and `</p>` to newlines, drop remaining tags, `html.unescape`.
3. Drop lines matching ad patterns — fanmtl appends promo text at chapter end:
   `Feilu`, `anniversary`, `VIP coupon`, `Charge \d`, `to rush immediately`, `Event Period`,
   `Read latest`, `Please bookmark`, `chapter, fastest updates`, `Support us`, `sponsored`.
4. A ~1400–1600 word chapter is normal; if a chapter yields < 100 words, the div selector broke — stop and report, don't emit an empty file.

## Required politeness

- 1.5s delay between requests, set by the script (share one `_last` timestamp across all calls).
- Real desktop User-Agent + `Accept-Language`.
- On HTTP 403/503 → raise and **stop**. Cloudflare blocks escalate if you retry-loop.
- Cap batch size (the script hard-fails above 50 chapters per invocation; keep runtime-use at ≤10 unless the user asks).
- Never fabricate content for a chapter that failed to fetch.

## Report structure that worked

Separate **story quality** from **translation quality** as first-class, separately-scored dimensions. MTL translations are the norm here and their defects (swapped character names, inconsistent power-level terms, broken punctuation, literal Mandarin idioms) get misread as authorial weakness.

Dimensions: translation quality / plot & hook / pacing / character / tropes & originality / verdict + numeric scores.

## PDF generation

`reportlab` via a dedicated venv (`PEP 668` blocks global pip):

```bash
python3 -m venv /root/.venv-pdf
/root/.venv-pdf/bin/pip install reportlab pypdf
/root/.venv-pdf/bin/python build_report_pdf.py data.json out.pdf
```

Drive the generator from a JSON intermediate (`{novels: [...], ringkasan: [...], kesimpulan: ...}`) so the agent fills content and the script owns layout. Verify the produced PDF is non-empty by extracting text with `pypdf` — page count alone does not prove the content rendered.
