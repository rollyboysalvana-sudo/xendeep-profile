# Drafting a Long Manuscript (>50k words) with a Profile-Scoped Writer

How to turn a finished concept into a full-length manuscript when the "writer" is another Hermes profile (`hermes -p <profile> -z "..."`) running on a local model. Worked example: *Sewa Jiwa* → 26 chapters, 50.995 words, 4 parts, one profile (`webtovel`/Xiaochen), no gateway.

The failure modes here are **not** creative. They are orchestration: the profile silently writes nothing, the model ignores the style brief, the word-count target is met by inflating one chapter, and the final report claims a number that was never measured.

---

## 1. Preflight: check the profile's model BEFORE blaming the prompt

**This is the #1 cause of "the writer produced nothing".**

A cloned profile can be pinned to a different — often much weaker — model than the one you are chatting with. Symptom: `hermes -p <p> -z "..."` runs for 8 minutes, log file stays 0 bytes, no output file appears, and no error is printed.

```bash
grep -A4 "^model:" ~/.hermes/profiles/<name>/config.yaml
```

In the worked session `webtovel` was pinned to `oc/nemotron-3.5-super-vl-free` (a free VL model) while the main profile used `cbai/deepseek-v4.1-flash`. The weak model **could not persist files at all** — it narrated that it had saved them. Fix:

```bash
/opt/hermes-agent/bin/hermes -p <name> config set model.default "<model-id>"
```

Verify with a 3-sentence write test that ends in `wc -w` on the file. Do not start a 26-chapter run until that probe passes **and the file actually exists on disk**.

### Run the preflight after the FIRST silent failure, not the fourth

The trap in practice is not discovering the check — it is **rationalising a failure as slowness**. In the worked session three separate runs were launched and killed (a 3.5k-char part prompt, a per-chapter loop, a single 3-sentence test) over ~25 minutes before the model was even looked at. Each failure was explained away as "the local model is slow" because the process was alive and RAM looked fine.

Rule: **one silent failure = preflight time.** A live process, a normal `wchan`, and available RAM are all evidence the process exists, none are evidence the model can do the work. Before blaming latency, the prompt size, or the provider's speed, spend thirty seconds on:

```bash
grep -A4 "^model:" ~/.hermes/profiles/<name>/config.yaml        # right model?
ls -la <workdir>/<expected-output-file>                          # file actually created?
wc -c /tmp/<writer>.log                                          # any capture at all?
```

The tell that it is a model problem rather than a latency problem: **zero bytes everywhere** — empty log, no file, no error line, no partial tool call. A merely slow model streams tool calls and partial text. A model that cannot use tools produces a perfectly quiet void.

Also check the error log for the retry trap:

```bash
tail -20 ~/.hermes/profiles/<name>/logs/errors.log
```

`RateLimitError … Retrying API call in 600s` means you are about to wait ten minutes per attempt. Shorten the prompt or lower concurrency; do not raise the timeout.

---

## 2. Write the two brief documents first, not in the prompt

Long style briefs do not survive being pasted into a `-z` argument — they get truncated, or they inflate the prompt until the model stalls. Put them on disk and point the writer at them:

| File | Contains |
|---|---|
| `<workdir>/konsep.md` | world, characters, power rules, ladder, arc structure |
| `<workdir>/pakem-<style>.md` | the mandatory storytelling style, as rules + good/bad examples |
| `<workdir>/grand-topik-per-part.md` | part structure: per part a **grand topic**, a question set, chapter list, and the **price** paid at the end |

The writer then only needs: "read these three files, write chapters N–M, here is what changes in each chapter."

### The style document is worth writing by hand

A named-style request ("tell it like *Laskar Pelangi*") is useless as a phrase and useful as a rulebook. Distil it into numbered rules **with a wrong/right table per rule**, because the model copies the right column:

- First-person retrospective narrator, warm, self-mocking, never self-pitying
- Grounding detail (smell, small sound, texture, odd habit) — not grand description
- Humour inside grief: the saddest thing told the funniest way
- Short standalone sentences interleaved with long flowing ones; uneven rhythm
- Characters introduced by **repeated habit**, not adjective ("Bang Jek always bargains twice — first for himself, second for you")
- Comparisons drawn from the poor household's world: bills, fridge hum, spoon, machete, rusty tap
- *"I only understood what that meant years later"* — the legitimate way to deliver exposition without an info-dump
- Chapter endings: one short dangling line, never a conclusion
- Explicit **antipattern table**: no purple prose every line, no formal dialogue, never write "Raka was sad"

Then a 4-line **worked opening sample** in the target voice. It anchors the register better than any adjective.

---

## 3. Generate chapter-by-chapter via a bash loop, never one giant prompt

A single prompt asking for 26 chapters produces nothing usable. A per-chapter loop with a `timeout` and a skip-if-exists guard is the reliable shape.

```bash
for i in 1 2 3 …; do
  F="$DIR/bab-$(printf %02d $i).md"
  [ -s "$F" ] && { echo "bab $i exists, skip"; continue; }   # resumable
  timeout 700 $HERMES -p <profile> -z "$KONTEKS

$GAYA

TUGAS: Tulis BAB $i. Target 1.800-2.000 kata.
ISI BAB $i: ${BAB[$i]}
Simpan ke $F pakai write_file. Setelah selesai jalankan wc -w $F dan laporkan angkanya." >> /tmp/bab_writer.log 2>&1
  sleep 3
done
```

Why this shape:

- **`declare -A BAB`** holds the per-chapter "what changes" line. Bash associative arrays keep the script readable and make chapters independently re-runnable.
- **`timeout 700`** bounds a hung model call so the loop moves on instead of stalling the whole run.
- **`[ -s "$F" ] && continue`** makes the script idempotent. Crashes, kills, and phone sleeps are survivable — re-run the same script and it resumes.
- **`sleep 3`** between calls avoids tripping the local provider's rate limiter.
- **One part per script** (6–7 chapters). Easier to verify, and you can review part 1's voice before committing to 20 more chapters.
- Run it with `background=true, notify_on_complete=true` and poll with `wc -w` on the glob every ~3 minutes.

### Context block: compress, don't quote

Each per-chapter prompt re-states a ~1.2k-character `KONTEKS` block (world, protagonist, cast, terminology, ending-state of the previous part) and a `GAYA` block (the style rules in condensed bullet form). Keeping the full concept doc out of the prompt is what prevents the hang described in `concept-revision-rounds.md` — but **do not let the block drift**: it must carry the state at the *end of the previous part* (who left, what was lost), or the model re-writes a scene you already have.

---

## 4. Verify with measurements, not with the writer's claim

The writer will report a word count. Measure it yourself, every time:

```bash
wc -w /root/novel/naskah/<proj>/bab-*.md     # per-chapter table + total
```

A per-chapter table is a linter. It exposes:

- **thin chapters** (a chapter at 900 words while the rest are 2000 — expand it)
- **runaway chapters** (3000+ words where 2000 was asked — usually the part finale, often fine, but check)
- **total drift** (target 50k, got 39k → add chapters, don't pad)

Then grep the invariants the user cares about — one grep per rule:

```bash
for f in bab-*.md; do
  echo "$f: $(grep -o -i '\baku\b' "$f" | wc -l) aku | $(grep -c -i 'yuan qi' "$f") banned-term"
done
```

The `aku` count is a cheap proxy for "is this actually first person". A chapter with 10 `aku` among 2000 words has slipped into third person — the model will do this intermittently even with the rule in the brief. The banned-term count catches terminology regressions (the user renamed *Yuan Qi* → *esensi spiritual*; a later chapter re-introducing the old term is a real defect).

**Beware the shrinking total.** If `wc -w` on the glob *decreases* between polls, the writer rewrote an existing chapter shorter. This is usually benign self-revision, but check the per-chapter table — if the number for a finished chapter changed, the run is not purely additive and your earlier verification is stale.

---

## 5. Part structure: a grand topic and a price, per part

The user asked for "grand topik per part". A part is not "chapters 1–6"; it is a **question** plus a **cost**:

| Part | Grand topic | Price paid at the end |
|---|---|---|
| 1 | How far will someone go with nothing but themselves? | he loses anonymity |
| 2 | Why do people hide their talent? | he loses the ability to feel |
| 3 | Does taking from someone put you in debt to them? | he loses the person he protected |
| 4 | What is left worth fighting for? | he loses who he used to be |

Three rules that made this structure work:

- **The price must be a loss, not a reward.** It ties directly to the loss-driven ladder in `concept-revision-rounds.md`: the character does not level up, he pays.
- **The thematic part gets the most chapters.** Part 2 carried the novel's thesis ("many people out there have talent and hide it"), so it got 7 chapters and the largest word budget.
- **Chapter count × word target must be checked against the total before writing.** 26 × 1900 ≈ 49k; the actual run overshot to 51k because finales ran long. Decide the multiplication up front and state it in the plan doc.

Also, in the plan doc, commit to what does **not** happen: "the protagonist climbs exactly one tier of eight across the whole manuscript." Stating the non-event prevents later chapters from racing up the ladder and is what keeps the progression feeling expensive.

---

## 6. PDF assembly

Small A5 novel-style PDF with `reportlab` from the dedicated venv (`/root/.venv-pdf`), one chapter per page-break, title page with chapter count and word total. Points worth keeping:

- **Register a TTF family properly** with `registerFontFamily`, or bold/italic markers render as literal markup or silently fall back.
- **Escape `& < >`** in every paragraph — a stray `&` in prose raises a `paraparser` error mid-build and you lose the whole PDF.
- **`firstLineIndent` for every paragraph except the first of a chapter** — that single rule is most of what makes it look like a book.
- **Verify with `pypdf`** before sending: page count, first-page text, one middle page, last page. A PDF that builds is not a PDF that is correct.
- **Font licensing:** Verdana is not freely redistributable and is usually absent on Linux/Android. When the user asks for it, offer **DejaVu Sans** (a direct Vera/Verdana-lineage descendant already on the box) rather than hunting a download. Ask before substituting.

```bash
/root/.venv-pdf/bin/python buat_pdf_naskah.py <out.pdf>
```

---

## 7. Cover art without an image model

When the user asks for a front cover, **check for an image generation provider before promising artwork**:

```bash
/opt/hermes-agent/bin/hermes plugins list | grep -i image   # openai / fal / deepinfra / krea
/opt/hermes-agent/bin/hermes config get image_gen
```

Bundled image plugins ship `not enabled` and need an API key. If none is wired, do not stall and do not promise a generated illustration — **draw the cover with `reportlab` as vector graphics**. It is fast, licence-clean, resolution-independent, and gives a cover that actually matches the manuscript's own motifs instead of a generic AI fantasy cover.

Recipe that worked (A5, 148×210 mm):

| Step | How |
|---|---|
| Background gradient | stack ~90 single-colour `c.rect` bands; reportlab has no gradient primitive |
| Horizon glow | descending-alpha `c.circle` loop (60 rings) in the accent colour |
| Skyline | per-building `c.rect` + small window rects at ~25% density |
| Water | `c.beginPath()` polyline of `sin(x)` offsets, repeated 4–6 times with decreasing y and alpha |
| Central object | a motif from the story (a keris: straight blade path, cold highlight down one edge, rust speckles at the base) |
| "Vibration" rings | concentric `c.circle` strokes with alpha falling to near zero |
| Particles | 100+ tiny circles with random alpha |
| Text | registered TTF title, a rule line, tagline, one quoted opening line, and a footer |

Non-obvious points:

- **reportlab's y-axis is bottom-up.** Title near `H * 0.845`, footer near `15 * mm`. Reasoning in top-down CSS coordinates gets everything mirrored.
- **Seed the RNG** (`random.seed(<year in the story>)`) so re-runs are reproducible and you can tweak one element without the whole texture changing.
- **Render to PNG with `pdftoppm`** and *look at it* with `vision_analyze` before sending: `pdftoppm -png -r 300 -singlefile cover.pdf cover.png`. Two rounds of visual critique caught a footer colliding with the central object and oversized rings being clipped at the frame edge — neither was visible in the code.
- **Ship both files**: the vector `.pdf` for print and a 300 dpi `.png` for chat. State the print caveats (bleed 3 mm, CMYK conversion) instead of implying the RGB PDF is press-ready.
- **Footer label:** a cover for a finished work says `NOVEL`, not `NASKAH` (manuscript = working draft label).

### Typography when the user asks for a "dark" feel

A dark cover does not mean grey text. When the user says *"font yang terkesan dark"*, keep the typeface heavy and condensed, not the colour dim:

- **Display faces available on Android** (`/system/fonts/`): `BarlowSemiCondensed-Black.ttf` (condensed + very heavy — reads as hard/industrial), `Bebas-Regular.ttf` (tall condensed caps), `NotoSerif-Bold.ttf` (stern serif). Register them as separate names; do not overwrite the body font.
- **Emboss, don't glow.** Draw the string 4× in pure black at ±0.3 mm offsets, then once in the accent colour on top. Gives the "stamped into the dark" look without a light halo.
- **Contrast floor:** small caps-on-dark text fails legibility long before it fails "mood". A first attempt at `#8A4520` on a `#0B1416` background was described by `vision_analyze` as "almost invisible in thumbnail". `#E07B3C` on the same background passed. Rule: if the accent is darker than ~50% luminance against a near-black field, lighten it and thicken the weight — never lighten by adding opacity.
- **Wide letter-spacing compounds the problem** — spacing plus small size plus low contrast is three strikes. Fix by raising size/weight, not by removing spacing.
- **Always re-run the `vision_analyze` loop after a colour change** and ask specifically "is this line readable?" rather than "is this good?" — the generic question returns praise; the specific one returns the contrast verdict.
- **The line the critic flags is often not the one you changed.** Last session the accent footer passed, but the 7.4 pt pale quote line above it was the genuine legibility risk. Ask for the weakest element, not just the edited one.

### Iterating on a cover the user has already approved in principle

Users critique covers in one dimension at a time ("make the skyline gradation extreme", "make the font feel dark", "change this footer line to X"). Keep every constraint you have already satisfied in the code and change only the axis named — a rewrite that fixes the new complaint while resetting earlier fixes costs a full review cycle.

- **Change only the named axis.** Existing palettes, emboss, sparkline rules and text hierarchy stay untouched unless the complaint is about them.
- **Check the change against the text-safe zone.** Rising skyline heights is the classic violation. After enlarging any silhouette, confirm the tallest element still clears the small type by a visible margin; last session two towers at 62/68 mm pushed into the tagline band and had to come down to 52/56 mm. The visual critic reports this as "no collision, but no breathing room" — treat that as a fail.
- **Do the width arithmetic.** Condensed display fonts at the requested size may not fit the 148 mm page; `drawCentredString` does not wrap and the excess runs off both edges silently. Measure with `pdfmetrics.stringWidth(text, font, size)` against `W - 2*margin` before rendering.
- **Vision critique every round**, and ask about the axis you just changed *and* the weakest remaining element in the same question.

---

## Pitfalls

- **Never report a word count the writer claimed.** Run `wc -w` on the files and quote that number. If the total misses the target, say by how much.
- **A 0-byte log plus a live `python3` process is not progress.** Check `etime` in `ps`; if a single chapter exceeds ~7 minutes, the model is stalled — kill and retry that chapter alone with a shorter brief.
- **Do not start writing before the profile's model is verified.** Diagnosing a bad model after 20 chapters means either keeping inconsistent prose or rewriting everything.
- **`pkill -9 -f "p -p <profile> -z"` patterns can match your own shell** — anchor on the profile name and quote it, and re-check with `ps` afterwards.
- **The writer may rewrite a chapter it already finished.** Treat the files as the source of truth on every poll, not your memory of the last table.
- **Tell the user plainly where the voice drifts.** Chapters written with the full concept in context are stronger than mid-run chapters with the compressed block. Say which ones, rather than presenting the manuscript as uniform.
