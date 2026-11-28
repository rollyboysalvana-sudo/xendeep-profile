# Assistant Self-Development + User Surveillance

For when the user wants the assistant fleet to **grow on its own** ("tiap asisten bikin
sub-asisten sendiri", "masukan unsur SWOT", "biar aku bisa ikut mengawasi") and to be
**auditable** by the human.

Two separate deliverables, often requested together:

1. **Self-development scaffolding** — the tooling that lets each profile choose what to
   learn. Zork builds the tools; the profiles fill them in.
2. **Surveillance** — a report of what each profile actually *did*, including work
   nobody asked for.

---

## The hard rule: the driver does not fill in the data

The user said it explicitly: **"zork hanya driving mereka"** and **"biarkan mereka bikin
sendiri"**. Building the mechanism is Zork's job; populating SWOT, choosing skills, and
scoring sub-skills is each profile's own job.

Signs you are about to violate this:

- You are writing `swot.py tambah <other-profile> W "..."` from the main session.
- You are choosing which skills a profile should develop.
- The SWOT text reads like your own analysis of them rather than their own account.

What right looks like: build the tool, append a **pointer block** to each profile's
`SOUL.md` (so the profile knows the tool exists), then invoke
`hermes -p <name> -z "<task>"` and let it run the commands itself. A profile that fills
its SWOT with concrete evidence from its own work ("bukti: rapat revisi 2, nolak
50-chapter-per-tingkat, alasan langsung dipakai penulis") is doing it right; one that
writes plausible generalities is not.

Verification that a profile did it itself: the SWOT `bukti` field cites a specific
artifact (file, meeting, chapter) that only that profile worked on.

## Discovery depends on the SOUL.md pointer

A tool nobody knows about is a dead file. Append a short block to every profile's
`SOUL.md` naming the three tools with copy-pasteable commands and the literal string
`<NAMA_KAMU>` substituted per profile. Idempotency check before appending:
`if "swot.py" in isi: skip` — otherwise a re-run doubles the block.

`~/.hermes/SOUL.md` is the default profile's persona file, next to (not inside)
`profiles/`. It takes the same block.

## SWOT → skill routing (the part that makes it actionable)

A SWOT that never changes a decision is decoration. The version that works has four
properties:

- **Weight 1–5** per entry, meaning effect on real work, not interest level.
- **S = proven strength**, W = already-failed weakness, O = a real unserved need, T = a
  threat already visible. Reject entries that are "bisa kalau nanti ada waktu".
- **`--skill <nama-skill>`** on each weakness, so the report can print
  `skill terkait: menulis-prosa (sekarang 88%)` instead of `? (sekarang -%)`.
- **`arah` command** that ranks: W drives training, O drives opportunity taking, S is
  footing, T is a reminder. Ending with one sentence — "latih dulu: X, alasan: ini
  kelemahan yang sudah terbukti menggagalkan" — is what makes it a decision.

Missing the `--skill` link is the first thing to fix; without it the ranking is a list
of complaints rather than a training plan.

## Catalog sizing: start where the work is, redesign on request

The user asked for "100 skill utama, tiap skill minimal 20 sub". First answer was 23 real
areas × 20 sub-skills = 460 entries each — 23 covered everything observed in a day of work
(reading text/web/literary manuscripts, prose/long-form/technical/code writing,
speaking/Indonesian/Telegram, data/code/decision analysis, web/GitHub research, skill
authoring, profile management, visual/EPUB, ops, security, delegation, team
collaboration).

That sizing was **rejected**, and the rejection was correct. The user came back with
**"buat semua skill dalam satu desain besar dan sesuaikan dengan skill yang di butuhkan di
dunia nyata"**, and the 23-area list had a real design flaw: every name described a
*tool* (`membaca-web`, `riset-github`, `membuat-epub`), i.e. skill at operating a computer,
not skill at doing work.

The design that landed: **100 skills × 20 sub-skills = 2,000 entries**, in **10 rumpun of
10**, organised hulu→hilir rather than by tool:

| # | Rumpun | Isi |
|---|---|---|
| 1 | memahami | membaca cepat / mendalam / naskah / data / kode / manusia / konteks / gambar / suasana / peluang |
| 2 | menulis | kalimat, paragraf, deskripsi, dialog, cerita, naskah panjang, teknis, kode, untuk awam |
| 3 | berkomunikasi | menjawab singkat, menjelaskan rumit, negosiasi, kritik, menerima kritik, pesan kerja, bicara depan, lintas budaya, kabar buruk, simpulkan rapat |
| 4 | analisa | angka, penyebab, keputusan, risiko, mutu, sistem, pola, perbandingan, biaya, umpan balik |
| 5 | riset | pertanyaan, sumber, web, perpustakaan, pengguna, verifikasi, pesaing, aturan, kelemahan |
| 6 | visual | tata letak, tipografi, warna, vektor, dokumen, antarmuka, nilai visual, gambar dari kode, presentasi, cetak |
| 7 | produk | rilis, harga, deskripsi, sampul, unggah, luncurkan, layani pembeli, ukur hasil, perbarui, tutup proyek |
| 8 | operasional | shell, proses latar, jaringan, paket, penyimpanan, pemantauan, pencatatan, pemulihan, keamanan akses, otomatisasi |
| 9 | kepemimpinan | bagi tugas, dampingi, putuskan, jaga kepercayaan, kelola waktu, konflik, rekrut, nilai kerja, wakili |
| 10 | pertumbuhan | belajar sendiri, nilai diri, ajari, terima umpan balik, kebiasaan, energi, rencana, fokus, inisiatif, kelola pengetahuan, kembangkan orang, wariskan |

**The naming test that separates the two designs:** a real-world skill names an *outcome*
("menepati hal yang dijanjikan", "membedakan gejala dan penyebab", "menghitung biaya
peluang", "memberi petunjuk bukan jawaban"). A tool skill names a *surface*
("membaca-web", "membuat-epub"). If a skill cannot be judged by pointing at a piece of
finished work, it is not a skill. Sub-skills are the stages a practitioner actually
passes through — dasar → yang menentukan mutu — not a feature list.

Keep a `validasi()` in the design module that hard-fails when the count is not exactly
100, when any skill lacks 20 subs, or when a skill repeats a sub. The first draft landed
at 96 and the validator caught it; without it the design drifts on the next edit.

**Registry shape that survives redesign.** Keep the catalog in its own module
(`desain_skill.py`) and have the tool module import it — then a redesign touches one file.
When the schema changes, reconcile old per-profile `skill-progress.json` files with an
explicit rename map (`membaca-naskah-sastra` → `membaca-naskah`, `menulis-prosa` →
`menulis-kalimat`, …) and carry the old values forward by index into the new 20 subs. Only
4 names matched literally here; without the map every profile would have silently reset to
zero. Preserve each profile's own `target` choices across the migration — Tutu's two picks
were lost and had to be restored by hand.

Scores **fall** when the denominator grows (23 → 100). Say so up front: 18.7% on a 100-skill
catalog is not a regression from 81% on 23, it is a new scale. Never present the drop as
progress lost.

## The `aktif` flag trap

Do **not** derive "active skill" from `persen >= 60` at file-creation time. That marks
21 of 23 skills active for a strong profile and makes the diagnostic fire
"21 skill aktif — melebihi batas 3" for everyone. "Active" means *the profile chose it*.
Implement as: active ⇔ the record has a `target` key, which only `pilih` writes. Then a
migration pass deletes the auto-set `aktif` keys — it cleared 21–23 per profile here and
made Tutu's real work visible (score 37.8 → 47.8) against peers stuck at 0.

## Sub-assistants: one level, capped

Slug convention `<induk>--<nama>` (e.g. `xiaochen--penyunting-dialog`). Creation means
`hermes profile create <slug>`, pin `model.default`, write a `SOUL.md` stating the
specialism and "kamu tidak membuat sub-asisten", seed an empty `skill-progress.json`,
and register in a single `~/.hermes/subasisten.json`. Cap at 5 active per parent;
retire by *status*, never by deleting the profile — the user said
**"tapi jangan si hapus"** about disabled things.

## Surveillance: report work, not statistics

The user asked **"laporkan apa yang mereka lakukan agar aku juga bisa ikut mengawasi"** —
that is not another activity table, it is accountability. Two things make the difference:

1. **Flag work nobody asked for.** Pull recent files with `find … -newermt "-24 hours"`
   excluding `.hermes`, `.venv`, `__pycache__`, `site-packages`. Here that surfaced
   Xiaochen having written an unrequested new novel (`KONSEP.md`, outline, `bab-01.md`,
   plus judging calls to Yan/Bao/Tutu). Inisiatif may be good, but the user must hear it
   from the report, not discover it later.
2. **Dedup replay.** A profile's `messages` rows include history replay: the same
   `write_file` path with identical byte count appears at 15:33 and 16:06. Collapse
   identical (asisten, tool, ringkas) tuples within 180 s or the report is dominated by
   fake duplicates.

Filter which tools count as "changed something": `write_file`, `patch`, `skill_manage`,
`cronjob`, `memory`, `delegate_task`, plus `terminal`. Everything else is noise in an
audit view.

## Report the honest negative

Distinguish "belum dipanggil" (never invoked) from "gagal berkembang" (invoked, no
progress). Five of six profiles sitting at 0 means they were never called, not that they
are failing — say so in the report and in the cron prompt, otherwise the score table
reads as a performance indictment of assistants that were simply idle.

## Schedule

Three separate cadences, not one merged job:

| WIB | Job | Content |
|---|---|---|
| 11:00 | per-assistant + combined activity | PDF + per-persona analysis lens |
| 11:15 | surveillance | what was actually done, unrequested-work flags, PDF |
| 12:00 | development analysis | scores, SWOT state, who to call today, one self-critique |

A 12:00 job that only judges other assistants is half a job — require it to end with a
concrete suggestion for the driver itself.

## Runnable tools (in `/root`, not in the skill)

`katalog_skill.py` (catalog + per-sub scoring), `swot.py` (4 quadrants → `arah`),
`subasisten.py` (create/list/retire), `analisa_perkembangan.py` (score + diagnosis),
`aktivitas_asisten.py` (audit trail + PDF). All stdlib + JSON files, zero dependencies.
