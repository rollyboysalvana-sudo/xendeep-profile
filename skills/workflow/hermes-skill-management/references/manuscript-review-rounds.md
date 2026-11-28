# Multi-Reader Review of a Finished Manuscript

How to get a written manuscript critiqued by the user's persona profiles and benchmarked against named Indonesian authors. Worked example: *Sewa Jiwa* (26 ch, 50.995 words) reviewed by all four personas — Yan, Bao, Tutu, Xiaochen.

The user's ask arrives as three numbered steps: *"1. minta ke empat orang asisten baca, 2. review gaya bahasa menurut mereka, 3. bandingkan dengan gaya penulisan <author list>"*. Treat it as one deliverable, not three.

---

## 1. Sample, don't ship the whole thing

No persona needs 51k words. Pick 3 chapters that span the arc — **opening, middle, closing** — and copy them to neutral filenames so the brief is short and every reader sees the same text:

```bash
cp bab-01.md /tmp/sampel_A.md   # opening — the hook
cp bab-13.md /tmp/sampel_B.md   # middle  — the sag
cp bab-26.md /tmp/sampel_C.md   # closing — the payoff
```

~6.000 words total is enough to judge voice, pacing and ending. Say which chapters you sampled in the report — a reader of the report needs to know the verdict is extrapolated.

---

## 2. One brief file, four parallel invocations

Write the brief to a file and pass it with `"$(cat /tmp/brief.md)"`. Do **not** inline it per persona — it drifts and inflates prompts.

The brief must contain, in this order:

1. **What the text is** — path, genre, one-sentence premise, narrator name and POV. Personas have no memory of the manuscript.
2. **Exact file paths** to read, plus an instruction to use `read_file` on all three.
3. **Three deliverables**, numbered to match the user's request: style review, author comparison, 1–10 scores.
4. **Where to save** — `tulis hasilmu ke /tmp/review_{NAMA}.md pakai write_file`.

### The save-to-file clause is mandatory

Without an explicit output path a persona answers in stdout, and stdout from four concurrent `-z` runs interleaves into unusable mush. With it, you get four separate files you can read at your own pace and diff against each other. It also survives a kill.

### Ask for the same three scores from everyone

```
(a) kekuatan gaya bahasa   (b) orisinalitas suara   (c) daya tarik pembaca awam
```

Identical rubrics across all readers turn four opinions into a **table**. That table is the report. Four reviewers landing on style 7 / originality 8 / mainstream appeal 5–6 independently is a diagnosis; four paragraphs of prose is not.

### Name the comparison authors precisely

Give each author a one-line descriptor in the brief, or the persona reviews a different writer than the user meant:

```
- ZARA SETIA (penulis horor/supranatural, atmosfer kelam, detail sensorik)
- GOL A GONG (novel populer, alur cepat, dialog tajam)
- BASTIAN TITO (Wiro Sableng, aksi rakyat, humor beringas)
- ANDREA HIRATA (Laskar Pelangi — narator hangat, metafora sederhana, detail membumi)
```

---

## 3. Launch in two background batches

Six `-z` processes at once (4 reviews + the skill-research job) saturate a local provider and trip the retry trap in `long-manuscript-generation.md`. Two batches of two, each `background=true, notify_on_complete=true`:

```bash
timeout 600 $HERMES -p yan -z "$B" > /tmp/rev_yan.log 2>&1
timeout 600 $HERMES -p bao -z "$B" > /tmp/rev_bao.log 2>&1
```

---

## 4. Merge the reviews into a verdict, not a transcript

The user does not want four walls of text. The valuable report is the **convergence**:

1. **The score table** — all personas, three columns.
2. **What they agreed was good**, quoting the sharpest line from each.
3. **What they agreed was bad** — and here the agreement is the finding. Four independent readers flagging the same repeated phrase means the phrase is the defect, not a stylistic choice.
4. **The author comparison as a table** with Sama / Beda columns, then the single most quotable distinction.
5. **Three concrete fixes**, ordered, each traceable to a named reviewer.

### Author-comparison shape that lands

Every comparison in the worked session resolved into one sentence the user could act on:

- vs Bastian Tito → *"Naskah ini adalah Wiro Sableng yang depresi."* (same folk-spiritual skeleton, zero comedy, zero physical action)
- vs Zara Setia → *"Zara mengejar rasa takut. Naskah ini mengejar rasa sepi."*
- vs Hirata → *"Hirata metafora menerangkan; ini menutupi."*
- vs Gol A Gong → *"Gol A Gong gerak lewat peristiwa; ini gerak lewat refleksi."*

Look for these axes rather than a list of features: **temperature** (warm/cold), **what the metaphor does** (explains / conceals), **what moves the scene** (event / reflection), **what the reader is meant to feel** (fear / loneliness).

---

## 5. Defects that recur in machine-drafted manuscripts

Every reviewer in the worked session independently found the same four. Check for them before reporting grades:

| Defect | Tell | Fix |
|---|---|---|
| **Retrospective crutch** | one signature phrase ("Aku baru tahu artinya bertahun-tahun kemudian") 8× in 3 chapters | cap at 2×, first and last chapter |
| **Announced withholding** | "Aku tidak akan menjelaskan …" 3× in one chapter | replace with a scene that shows it through the body |
| **Metaphor pile-up** | 5 vehicles for one feeling inside one chapter | keep one, cut the rest |
| **Single rhetorical register** | a 13-year-old, a market vendor and a wizard all speak in clipped aphorisms | give one character a wrong, rambling, or boring voice |

That last one is the hardest for a model to fix by itself, and it is what most cheapens a draft — the reviewers called it *"itu suara penulis, bukan suara Bu Tuti."*

The structural finding usually outranks the line-level ones. In the worked session the most actionable note was: **"setiap bab harus punya satu hal yang berubah di dunia luar, bukan hanya di dalam dada narator."** Lead with it.

---

## 6. Researching author style as a skill

When the user asks to *"riset oleh <persona>"* the comparison authors into a reusable skill, the persona needs:

- The exact skill name and the category it belongs to.
- A **YAML frontmatter block written out** — a persona will otherwise invent a description or omit the frontmatter entirely, and a skill folder without valid frontmatter is invisible to Hermes.
- An instruction to **verify facts with web search** and not invent years/titles for lesser-known authors.
- Permission to write `references/Contoh_Kalimat.md` with **original pastiche sentences marked "bukan kutipan asli, contoh tiruan"** — a persona asked for author examples will otherwise emit real quotations, which is a copyright problem in a shipped skill.
- A closing report requirement: line count of `SKILL.md` plus the list of files created, so you can verify it actually landed instead of trusting the summary.

Verify with `find ~/.hermes/skills/<name> -name SKILL.md` — not by trusting the run's self-report.

---

## Pitfalls

- **Do not let a persona review the manuscript in its own specialty only.** Tell it the genre and premise; a horror-leaning reader will otherwise grade a melancholic novel as failed horror.
- **Personas answer in Indonesian when the brief is Indonesian** — state the output language explicitly if the user wants English, and vice versa.
- **A persona may save the file but also narrate the whole review to stdout.** Read the file, not the log; the log often duplicates content and is 3× longer.
- **Different personas will score the same defect differently.** Xiaochen gave 5 on mainstream appeal where the other three gave 6 — report the range, don't average it into false precision.
- **Report where the reviewers disagreed, not just where they agreed.** Tutu valued originality at 9; that divergence is useful signal about which reader the book serves.
