# Kapasitas Provider & Strategi Skalakan dengan Nambah Akun

Detail pemakaian nyata 9router lokal (audit SQLite, 2026-11-26). Dipakai untuk menentukan
**provider mana yang paling haus** dan ke mana harus nambah akun (Gmail) agar dapat kuota baru.

## Distribusi pemakaian per provider (3.397 request, 25-26 Nov)

| Provider | Request | % | Kesimpulan |
|---|---|---|---|
| `codebuddy-intl` | 2.716 | 80% | 🥇 paling haus — dari 2 akun OAuth (1358/1358), keduanya `priority` aktif |
| `opencode` | 466 | 14% | 1 akun |
| `gemini` | 86 | 2.5% | 1 akun API key |
| `openrouter` | 52 | 1.5% | API key |
| `cline` | 30 | 1% | OAuth |
| `minimax-code-global` | 26 | <1% | OAuth |
| `kilocode` | 18 | <1% | 2 akun |
| `nous` | 3 | <1% | — |

**Pola:** semua request tercatat di key yang sama `sk-3e8...` (satu machineId) → tidak ada key
asing. Puncak jam 03:00-05:00 UTC adl proses cron/profil sendiri (Xiaochen fanmtl), bukan orang luar.

## Aturan praktis skala (nambah Gmail kuota baru)

1. **Provider paling haus = target nambah akun dulu.** codebuddy-intl menyumbang 80% traffic,
   tapi baru pegang 2 akun → paling cepat jebol. Bikin 1-2 akun Gmail lagi → inject → beban
   round-robin langsung tersebar.
2. Provider lain jauh dari penuh (kilocode, nous, minimax) → jangan buang akun ke sana dulu.
3. Urutan prioritas nambah akun: **codebuddy-intl → opencode → gemini** → sisanya nanti.

## Kenapa "Model is unavailable" di combo (bukan dicuri)

- Gempria **free tier = batas harian per model/projek**, mis. `generate_content_free_tier_requests`
  limit **20 req/hari** per model. Error `RESOURCE_EXHAUSTED` + `RetryInfo retryDelay` (mis. 12h13m)
  = akun free gemuk dipakai sampai batas, bukan kena hack.
- Akun-akun free `codebuddy-intl` juga kena rate-limit harian sendiri; beda akun = kuota terpisah.

## Cara audit pemakaian per provider

```bash
/root/.venv-pdf/bin/python - <<'EOF'
import sqlite3
c=sqlite3.connect('/root/.9router/db/data.sqlite'); c.row_factory=sqlite3.Row
import collections
prov=collections.Counter(r['provider'] for r in c.execute("SELECT provider FROM usageHistory"))
for p,n in prov.most_common(): print(f"{p:<28} {n}")
EOF
```
