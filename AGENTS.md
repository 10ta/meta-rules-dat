# AGENTS.md

## Project overview

- meta-rules-dat (10ta fork): publishes sing-box rule sets to the `sing` branch, built daily from MetaCubeX geosite/geoip plus frozen local lists. Human docs: [README.md](README.md).
- Type: fork (D) + resource pack (E). Runs on GitHub Actions only.
- Stack: Python 3 (stdlib only), sing-box CLI, bash in the workflow.
- Consumers: the owner's sing-box configs, which reference `https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/<Name>.srs`, the older `sing/bm7/<Name>.srs`, and `sing/geo/...`.

## Commands

| Task | Command |
|---|---|
| Get upstream data | `git clone --depth 1 --branch sing --filter=blob:none --sparse https://github.com/MetaCubeX/meta-rules-dat.git upstream && git -C upstream sparse-checkout set geo` |
| Build locally | `python3 scripts/compose.py --manifest rules/manifest.json --local rules/local --geo upstream/geo --out out` |
| Build with shrink check | add `--prev <dir with previous rs/*.json>` |
| Inspect a published set | open `.../sing/rs/<Name>.json` (same content as the `.srs`) |
| Publish | push to `master` (paths `rules/**`, `scripts/**`, workflow), or run the workflow manually |

## Repository map

- `rules/manifest.json`: every published rule set and its sources. To add or change a set, start here.
- `rules/local/`: sing-box source-format JSON; the top-level `_note` key says where each file came from.
  - Frozen bm7 snapshots: `Hijacking`, `HijackingPlus`, `BlockHttpDNSPlus`, `FakeLocation*`, `WeChat`.
  - `*-extra`: supplements on top of a geosite set.
  - Own lists: `Telegram{SG,US,NL}`, `Douyin`, `NetEaseMusic`.
- `scripts/compose.py`: union / exclude / domain_only, count checks, writes `.json`, compiles `.srs`.
- `.github/workflows/build.yml`: clone upstream, compose, assemble `publish/`, force-push `sing` when changed, keepalive.

## Conventions

- Published names are case-sensitive and are part of the URLs that configs use. Never rename a manifest key without migrating the configs.
- Local files keep the sing-box source format (`{"version": 2, "rules": [...]}`), sorted lists, 2-space indent.
- Commits: `feat:`, `fix:`, `chore:` prefixes; author `10ta <84114181+10ta@users.noreply.github.com>`.

## Architecture & invariants

- Data flow: MetaCubeX `sing` branch → `compose.py` (+ `rules/local`) → `publish/` → `sing` branch (force-push, single commit).
- `bm7/` on the `sing` branch is a copy of `rs/`. Keep it until no config references `sing/bm7/`, then drop the `cp -a out publish/bm7` line.
- The build must fail rather than publish partial data: `min` per set, `--max-shrink 0.5`, compile errors, upstream geosite count ≥ 1000.

## Do not

- Do not reintroduce the old geo build (v2fly/Loyalsoldier → dat/db) unless MetaCubeX stops publishing; it duplicated upstream.
- Do not publish the AdGuard source text (~35 MB); only `adg.srs`.
- Do not use top-of-hour cron times.
- Do not add non-default rule keys (ports, logical rules) to local files; `compose.py` rejects them on purpose.

## Before you finish

- [ ] The local build prints the table and exits 0.
- [ ] For changed sets, compare old and new `.json` (published `sing/rs/<Name>.json` against `out/<Name>.json`).
- [ ] If you changed commands, layout or manifest fields, update `README.md`, `README.zh-CN.md` and this file together.

## Gotchas

- `sing-box rule-set convert --type adguard` prints thousands of DEBUG lines to stderr; that is normal.
- Decompiled `.srs` lists come back in a different order than the `.json`; compare as sets.
- geosite `openai` / `google-gemini` lack third-party login and asset domains; the `*-extra` files supply them.
