#!/usr/bin/env python3
"""
check_profile_access.py — audit that a target Hermes profile carries the
access facets it inherited from a source default.

Usage:
    python3 scripts/check_profile_access.py <profile-name> [source]

Exit code 0 = all required facets present.  Prints PASS/FAIL lines.
"""
import os
import sys
import yaml  # type: ignore


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def read_env(path):
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def env_keys(env):
    return set(env.keys())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 1:
        print("usage: check_profile_access.py <target> [source]")
        return 2
    target, source = args[0], args[1] if len(args) > 1 else "default"

    base = os.path.expanduser("~/.hermes/profiles")
    tgt = os.path.join(base, target)
    src = os.path.join(base, source)

    print(f"== Access audit: target={target}  source={source}  (base={base}) ==")
    fails = 0

    def line(label, ok, detail=""):
        nonlocal fails
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f"  ({detail})" if detail else ""))
        fails += 0 if ok else 1

    # .env
    tgt_env = read_env(os.path.join(tgt, ".env"))
    src_env = read_env(os.path.join(src, ".env"))
    line(".env exists", os.path.exists(os.path.join(tgt, ".env")), os.path.join(tgt, ".env"))
    line(".env presence", bool(tgt_env), f"{len(tgt_env)} keys")
    line(".env matches source",
         set(tgt_env) >= set(src_env) - {"HERMES_SESSION_ID"},
         f"src missing in tgt={sorted(set(src_env) - set(tgt_env)) or 'none'}")

    # model block
    tgt_cfg = load_yaml(os.path.join(tgt, "config.yaml"))
    src_cfg = load_yaml(os.path.join(src, "config.yaml"))
    line("config.yaml parses", isinstance(tgt_cfg, dict))
    line("model.provider inherited",
         tgt_cfg.get("model", {}).get("provider") == src_cfg.get("model", {}).get("provider"),
         f"src={src_cfg.get('model', {}).get('provider')} tgt={tgt_cfg.get('model', {}).get('provider')}")
    line("model.default inherited",
         tgt_cfg.get("model", {}).get("default") == src_cfg.get("model", {}).get("default"),
         f"src={src_cfg.get('model', {}).get('default')} tgt={tgt_cfg.get('model', {}).get('default')}")

    # facet blocks
    for key in ("custom_providers", "platform_toolsets", "agent", "browser",
                "display", "tts", "onboarding", "approvals", "session_reset"):
        line(f"config.{key} present", bool(tgt_cfg.get(key)),
             f"src_keys={list(src_cfg.get(key, {}).keys())}")

    # skills
    tgt_sk = skills_dir(tgt)
    src_sk = skills_dir(src)
    line("skills populated", len(tgt_sk) > 0, f"{len(tgt_sk)} skills")
    line("skills superset of source", set(tgt_sk) >= set(src_sk),
         f"src={len(src_sk)} tgt={len(tgt_sk)}")

    # cron
    tgt_cron = os.path.isdir(os.path.join(tgt, "cron"))
    src_cron = os.path.isdir(os.path.join(src, "cron"))
    line("cron directory", tgt_cron, f"src={src_cron}")

    # SOUL
    line("SOUL exists", os.path.exists(os.path.join(tgt, "SOUL.md")))

    # profile.yaml description
    prof_cfg = load_yaml(os.path.join(tgt, "profile.yaml"))
    line("profile.yaml description non-empty", bool(prof_cfg.get("description")))

    print(f"== RESULT: {'ALL PASS' if fails == 0 else str(fails) + ' FAIL(s)'} ==")
    return 0 if fails == 0 else 1


def skills_dir(path):
    d = os.path.join(path, "skills")
    if not os.path.isdir(d):
        return []
    return [x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))]


if __name__ == "__main__":
    sys.exit(main())
