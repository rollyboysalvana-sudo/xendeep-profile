# Multi-Persona Debate Teams Across Profiles

How to build a team of separate Hermes profiles that genuinely argue with each other, and then have a chair profile synthesize their output into a document. Worked example: Xiaochen (`webtovel`) chairing `yan` / `bao` / `tutu` through a two-round story-concept debate that produced `/root/novel/konsep/sewa-jiwa.md`.

## When to use this shape

- User asks for "teman"/teammates with **different mindsets** to brainstorm with a primary assistant.
- User asks that one member be the **pencatat / note-taker / chair** who writes the final artifact.
- The work benefits from isolation: each member has its own memory, sessions, and config, so their biases don't bleed into each other.

This is explicitly *not* `delegate_task` fan-out. Delegated subagents share the parent's model and a temp context; separate profiles persist, can be invoked ad hoc later, and can each own a Telegram bot. Choose profiles when the user says "profile sendiri", "teman", or wants personalities that survive across sessions.

## Step 1 — create one profile per persona

```bash
for p in yan bao tutu; do
  /opt/hermes-agent/bin/hermes profile create $p --clone --no-alias \
    --description "Anggota tim konsep cerita"
done
```

`--clone` inherits model + config. `--no-alias` avoids the proot wrapper loop.

## Step 2 — put the personality in SOUL.md, not in the prompt

The whole point of using profiles is that the personality is **already loaded** on every invocation. A SOUL.md that works has these blocks, in this order:

1. **Name + self-identification line** — "Nama kamu **Yan**. Kalau ditanya siapa kamu, perkenalkan diri sebagai Yan."
2. **Role in the team** — one paragraph, named after the chair who calls them.
3. **Kepribadian** — the surface texture: how loud, how funny, how childish, punctuation and emoji policy. Say explicitly what they *never* do ("tidak pernah memakai tanda seru", "banyak tanda seru dan emoji secukupnya").
4. **Cara berpikir** — the actual cognitive move, phrased as a question they always ask ("di mana ini bakal jebol", "bagaimana kalau", "aku mau baca terus nggak ya").
5. **Pertanyaan bawaannya** — 3–4 literal questions in their voice. This is the highest-leverage block; it's what makes the debate sound like three different people.
6. **Yang dia benci** — a bullet list of concrete failure modes, so the critique is specific.
7. **Kesalahannya yang harus dia sadari** — deliberate self-awareness of their own bias.
8. **Aturan wajib** (for critics only) — a hard counterweight against their bias, e.g. "wajib akui minimal satu hal yang kuat, kalau tidak bantahanmu tidak dihitung".
9. **Gaya bahasa** + 2–3 example lines in their voice.

Verified-distinct check after writing SOUL.md:

```bash
for p in yan bao tutu; do
  echo "=== $p ==="
  timeout 120 /opt/hermes-agent/bin/hermes -p $p -z "Siapa nama kamu, dan apa peranmu? Jawab singkat, pakai gaya bicara khas kamu."
done
```

If two personas answer in the same register, the SOUL.md blocks are too abstract — rewrite blocks 3 and 5 with concrete phrasing and literal sample sentences.

## Step 3 — the chair's skill drives the debate

The chair profile owns a skill (e.g. `tim-konsep-cerita` under `webtovel/skills/novel/`) that describes the team table, the rounds, and the synthesis template. Because personas live in SOUL.md, the chair's prompts only need to carry **the material**, not the personality.

## Step 4 — run rounds as parallel shell invocations, never as one giant context

```bash
BRIEF="<identical brief for every member>"

/opt/hermes-agent/bin/hermes -p bao  -z "BAHAN: $BRIEF ... tugas ..." > /tmp/rapat_bao_1.txt 2>&1 &
P1=$!
/opt/hermes-agent/bin/hermes -p yan  -z "BAHAN: $BRIEF ... tugas ..." > /tmp/rapat_yan_1.txt 2>&1 &
P2=$!
/opt/hermes-agent/bin/hermes -p tutu -z "BAHAN: $BRIEF ... tugas ..." > /tmp/rapat_tutu_1.txt 2>&1 &
P3=$!
wait $P1 $P2 $P3
```

Then round 2 feeds each member the **other members' round-1 files** via `$(cat /tmp/rapat_*_1.txt)` and asks for a revision, a re-attack, or a re-scoring. Two rounds is the sweet spot; a third starts repeating.

Rules that matter:

- **Brief must be byte-identical for all members.** Unequal briefs make the debate meaningless.
- **Redirect to files, always `2>&1`.** These runs produce 1–6 KB each; letting that into the parent context is wasteful and it buries the results.
- **Never pass a whole previous round inline for more than ~6 KB** — the long concatenated prompt is what made one member run 10 minutes with an empty output file. Cap what you paste: extract the 5–8 decisive lines from each file instead of `$(cat)`-ing everything. Re-run that member alone with the condensed prompt.
- Round 2 must ask for **specific** reactions, not a general re-essay: "which criticism do you accept and fix, which do you reject and why, rewrite the logline".

## Step 5 — synthesize as the chair, and report the disagreements

The chair writes the artifact. Structure that worked:

```markdown
# Konsep Dasar: <Judul>
## Logline
## Apa yang Diambil dari <rujukan>      (the one thing worth keeping)
## Dunia & Aturan                        (including how each critic's hole was closed)
## Karakter Inti                         (each entry notes which critique it repairs)
## Konflik Inti
## Struktur Awal (Arc 1)                 (chapter-by-chapter, hook + first payoff called out)
## Yang Sengaja Dihindari                (table: jebakan | kenapa dibuang)
## Catatan Pasar                         (retention scores, drop risks)
## Suara Minoritas                       (losing idea preserved + why it lost + where it could return)
```

Three habits make the output trustworthy:

1. **Attribute every change to the critic who forced it.** "Perbaikan dari kritik Yan: …" — the user must be able to see the debate did work.
2. **Preserve the losing idea** under *Suara Minoritas* with why it lost and what arc it could return in.
3. **Keep the harshest unresolved objection visible**, even if only partly answered. Yan's "why doesn't the warden just suspect the family?" stayed in the doc as an open weakness.

Also deliver the **raw transcript** as a plain `.txt` next to the synthesized document — users often want to read the argument itself. Concatenate the round files with section banners:

```bash
cd /tmp && { for f in bao_1 yan_1 tutu_1 bao_2 yan_2 tutu_2; do
  echo "=========================================================="
  echo "MEMBER - ROUND"; echo "=========================================================="
  cat rapat_$f.txt; echo; echo
done; } > /root/rapat_konsep_cerita.txt
```

## Cost and gateway decision

Each invocation is a full agent session (~30–120 s). Three in parallel is fine; that's also the ceiling worth using.

**Do not start a gateway per persona.** One running gateway ≈ 180 MB RSS. Before offering to run N gateways, check headroom with `free -m`; on a 7.7 GB phone with ~2 GB free, three extra gateways is a real risk, not a footnote. Default recommendation: **chair gets the gateway, personas stay CLI-invoked.** Their bots can still exist (`getMe` works, DM works) without a polling gateway — a bot only needs a gateway if it must read group messages unattended.

Do not try to disable a profile's gateway with `hermes -p <p> config set gateway.enabled false` — it isn't a recognized key (Hermes warns and saves it anyway, which then pollutes config.yaml). Simply don't start it, and `config unset` the key if you already set it.

## Pitfalls

- **Persona names in prompts are not reliable.** An early version of this team was implemented with `delegate_task` and fully-spelled-out mindset paragraphs in `context`. It worked, but every future run would have to re-paste ~800 words of personality. Profiles + SOUL.md is the durable version. If you inherit a delegate_task version, migrate it.
- **A single member can hang while its siblings finish.** Symptom: output file 0 bytes, process alive for 10+ minutes. Cause seen here: a very long concatenated prompt. Kill that PID (`kill -9`), condense the prompt, re-run that one. The round is still usable — you only owe that member a re-run.
- **`wait $P1 $P2 $P3` in a `bash -lic` background process may print `tcsetattr: Permission denied`.** Harmless; check the output files instead of the shell's status line.
- **Poll for file size, not for process exit**, when a foreground tool wait keeps getting interrupted:
  ```bash
  for i in $(seq 1 15); do [ -s /tmp/rapat_tutu_2.txt ] && break; sleep 10; done
  ```
- **Don't let the chair invent ideas.** The chair's job is to find the intersection and write it down. If the chair also proposes, its bias contaminates the synthesis — state this explicitly in the chair's skill.
- **A chair that only averages opinions produces mush.** Keep at least one idea in the final doc that is bolder than the consensus; name it as the winner and say why.
