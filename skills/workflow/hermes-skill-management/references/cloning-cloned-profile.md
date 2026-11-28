# Cloning a cloned profile

`hermes profile create <name> --clone-from <src>` copies `config.yaml`, `.env`,
`SOUL.md`, and `skills` from `<src>` — but it does **not** remap the persona. The
new profile still reads as `<src>` (same name, same SOUL identity) until you
rewrite its `SOUL.md` explicitly. It also carries over the source
`config.yaml`'s `model.*` block, including any gateway or local-model
reference.

When `<name>` is meant to be a different assistant from `<src>`:

1. Rewrite `SOUL.md` so the persona name, role, voice, and boundaries match
   `<name>` (see the `SOUL.md` section in the parent skill).
2. If `<name>` needs a different model/provider than `<src>`, edit its
   `config.yaml` (`model.provider`, `model.base_url`, `model.default`) and
   verify with a short write test ending in `wc -w`.
3. Verify the whole profile actually runs before reporting it ready:

```bash
/opt/hermes-agent/bin/hermes -p <name> -z "Siapa nama kamu? Jawab singkat."
```

The pass criterion: the profile introduces itself with `<name>`, not the
source. Zero-byte output after a few minutes is a model/tool preflight
failure, not silence.

## Why carry the source config?

A `--clone-from` never touches `model.*` in `config.yaml`. If `<src>` is wired
to the local 9router (`base_url: http://127.0.0.1:20128/v1`, provider `custom`),
the clone is also wired to the router — even if `<name>` is meant to use a
different provider. Check with `grep -A8 '^model:' ~/.hermes/profiles/<name>/config.yaml`
and rewrite with `write_file` or `patch` if the provider/base_url is wrong.
