# Running Revision Rounds on an Already-Synthesized Concept

How to take a finished concept document and run a **new** debate round for a batch of directed revision requests, without the team re-litigating or producing mush. Worked example: the *Sewa Jiwa* story concept (`/root/novel/konsep/sewa-jiwa.md`) went through Revision 2 with five simultaneous author requests.

## When to use this shape

- A concept doc already exists and the user comes back with **directed revisions** ("make the flow smoother", "add X", "replace term Y", "base the power ladder on novel Z").
- The requests are **design constraints from the author**, not open questions. The team's job is to fit them without breaking what already works — not to re-brainstorm the premise.
- Requests arrive **incrementally** (one or two at a time, over several messages) while a round is still running.

## Pattern 1 — accumulate the request queue, run one batch

Requests often trickle in mid-round. Do not start a fresh round per message; that burns 3 sessions per line of feedback and produces documents that contradict each other.

- Keep a running list of the outstanding requests.
- If a round is already in flight, **let it finish** — then run the next round with the full accumulated list.
- Every member gets the identical accumulated brief (byte-identical, same rule as the first round).
- Example accumulation across one session: smooth-flow → Nusantara mysticism → Raka's vibration → rename *Yuan Qi* → spiritual ladder. All five went into a single Revision-2 brief.

**Terminology changes are the exception — just apply them immediately.** "Replace X with Y" is a mechanical edit of the doc, not a debate topic. Grep for the old term, patch it, and mention it in the reply so the user knows it landed. Do not spend three agent sessions debating a rename.

## Pattern 2 — one question per member, shaped to their bias

Revision rounds work best when each member is asked the **same set of requests** but from their own angle, with the question phrased in their voice:

| Member | The angle that produces usable output |
|---|---|
| Visionary / comic | "Give me 3 different versions of this mechanic, then pick one and say why" — forces alternatives instead of one answer |
| Contrarian / serious | "What does *this specific wording* let you get away with? When does it fail?" — attacks the phrasing, not the intent |
| Market judge / childish | "How many of these new terms can I hold before I get bored? Give me a number." — they will actually give a number |

The childish/market member giving a **hard number** ("max 3 new terms in the first 3 chapters") is enormously more useful than a paragraph of vibes, and it can be quoted verbatim in the final doc as a constraint.

## Pattern 3 — the three critiques that always fire on a revision round

These are not optional noise; they are the structural risks of the request types themselves. Bake them into the brief so the doc answers them rather than being ambushed by them.

**"Make the flow smoother"** → the contrarian will correctly say *smooth means frictionless, and frictionless is a travel itinerary, not a plot*. Pre-empt by defining smoothness as a rule, not a feeling:

> Every scene must change one of three things — **stakes, information, or relationship**. If a scene changes none, cut it.
> Smooth ≠ safe. Each chapter must still close on something unfinished.

Then append a **cause-chain** (not a timeline) to the doc:

> **Because** Nara nearly died → Raka needs fast money → **because of that** he enters the rental market → **because of that** the signal is sent → …

Written with "karena itu", each step being the consequence of the previous. This is what makes the flow legible, and it satisfies both critics at once.

**"Add local folklore / mysticism"** → two failure modes get called out every time:
- *Decoration*: the element is named, then the story proceeds as if it didn't exist. The fix test: **does the element force a character to choose between two bad options?** If not, it's scenery.
- *Glossary dump*: too many new terms early. The market judge will cap it. Obey the cap — pick **two** elements, not ten, and list the rejected ones with reasons in the doc so the user sees the discipline.

Also check that the mysticism **attaches to the existing power system** (in the example: spiritual essence is not energy but something *with intent*, which is why dealing with it requires ritual — that makes the folklore structural, not cosmetic).

**"Give the protagonist a new perception ability"** → the contrarian will fire three canonical holes. Answer all three explicitly, in the doc:

1. **"Why doesn't he already know about the person closest to him?"** — If the ability is passive, closeness makes it background noise. Turn the hole into a *scene*: what wakes him is the vibration **stopping**.
2. **"Doesn't everyone he touches become a threat?"** — Separate passive sensing from active use. Sensing is free; *disclosing* requires deliberate copying at a cost.
3. **"Is it a power or a curse?"** — Pick one out loud. Market judge framing: *"penasaran kalau dijadiin kutukan, bosan kalau dijadiin detektor gratis."* A curse gets a price (he absorbs other people's emotions and loses track of his own).

Add: **why doesn't every practitioner have it?** Give it an origin that pays off later (it's residue from his first accidental copy).

## Pattern 4 — ladder / progression systems modelled on slow-burn cultivation novels

When the user says "make the power levels like *Renegade Immortal* / Han Li", the risk is a two-column table that reads like a spreadsheet. Three defences:

- **Ladder length vs. reader load.** The contrarian will attack "levels only add numbers"; the market judge will cap recall. Resolution: build the full ladder (8 tiers) for internal use but group it into **three named regions** the reader must remember (in the example: *Wong / Wali / Hyang*). The tiers exist in the world; the reader carries three words.
- **Advancement must be triggered by loss, not by resource gathering.** This is the single most important fix. "Tier 4 requires killing your own heart. Tier 5 requires forgetting your name. Tier 6 requires leasing out your soul." Restated for the doc: **this isn't a ladder of power, it is a ladder of loss.** It answers "levels feel like a spreadsheet" and it matches the source novels' melancholy.
- **Reconcile the two systems explicitly.** A slow ladder plus a fast gimmick (copying talents) will fight for screen time. Make one the sub-system of the other: *copying is not a shortcut up the ladder — it's how he survives, and surviving is what forces him up.*

Preserve the source novel's *character logic*, not just its structure: Han Li survives by caution, not strength. Then immediately honour the market judge's condition — *"menarik kalau dia kabur buat siap-siap; kalau cuma lari tanpa dapat apa-apa, aku berhenti"* → **every retreat must yield something**: information, a new talent, or a name.

## Pattern 5 — write Revision 2 as a full document, not a diff

Overwrite the concept file with a complete new version. Open it with a short **"Perubahan di revisi ini"** list mapping 1:1 to the user's requests — that's the receipt that each one landed.

Then keep the structure that already worked, and add:

- A section per new mechanic, each ending with *which critique it closes*.
- A dedicated **"Yang TIDAK dipakai (dan kenapa)"** list for the folklore elements that were rejected — this is what proves the team curated instead of decorating.
- An expanded **"Yang Sengaja Dihindari"** table with one new row per trap the round killed (vibration-as-free-detector, ladder-as-spreadsheet, mysticism-as-decoration, Cina-style tier names).
- The **open weakness** still visible at the end. Keep the harshest unanswered objection in the doc even after Revision 2 — it's the next arc's homework.

Deliver both files again: the synthesised `.md` **and** a fresh concatenated transcript `.txt` with per-member, per-section banners. Users read the argument as often as the conclusion.

## Pitfalls

- **Don't let revision rounds reopen the premise.** If a member starts re-pitching an alternative story, the brief was too open. The brief must say "revise the existing concept" and quote the current doc.
- **A 0-byte output file is the norm for the slowest persona**, not an error signal — it recurs across rounds even with condensed prompts. Poll file size with a loop, and if it exceeds ~5 minutes alone, kill and re-run that one member with a shorter prompt (drop the quoted document, keep only the request list and a 5-line summary of the concept).
- **Renames and small factual edits don't belong in the debate.** Apply them directly and say so. Debating a rename yourself looks like the team is padding its work.
- **Cap how much prior content you inline.** Pasting the entire concept doc into three prompts is what causes the hang. Quote the request list in full; summarise the doc.
