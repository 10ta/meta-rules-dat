**English** · [简体中文](README.zh-CN.md)

# meta-rules-dat (10ta fork)

A fork of [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) that publishes a small, curated set of sing-box rule sets (`.srs` plus readable `.json`) built daily from maintained upstreams.

```text
https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.srs    ← use in sing-box
https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.json   ← same content, plain text
```

## Contents

- [💡 Why](#-why)
- [🚀 Quick Start](#-quick-start)
- [🔧 Configuration](#-configuration)
- [🧠 How It Works](#-how-it-works)
- [🔀 Upstream & Differences](#-upstream--differences)
- [📁 Project Structure](#-project-structure)
- [🔨 Development](#-development)
- [📚 Documentation](#-documentation)
- [📄 License](#-license)

## 💡 Why

The configs this repo serves used service lists from `blackmatrix7/ios_rule_script` ("bm7"). That repository was archived on 2026-10-27, so those lists no longer change. This fork now builds each rule set from `geosite` / `geoip` data that MetaCubeX regenerates every day from v2fly and Loyalsoldier. Lists with no maintained equivalent are kept as frozen files in this repo.

## 🚀 Quick Start

1. Pick a rule set name from [rules/manifest.json](rules/manifest.json), for example `Telegram`.
2. Add it to a sing-box config:

   ```json
   {
     "tag": "Telegram",
     "type": "remote",
     "format": "binary",
     "url": "https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.srs"
   }
   ```

3. Run `sing-box check -c config.json`. It prints nothing when the config is valid.

To see what a rule set contains, open the same URL with `.json` instead of `.srs`.

## 🔧 Configuration

Each key in [rules/manifest.json](rules/manifest.json) becomes `rs/<key>.srs` and `rs/<key>.json`.

| Field | Meaning |
|---|---|
| `from` | Sources merged by union: `geosite:<name>`, `geoip:<name>` (MetaCubeX `geo/`), `local:<name>` (`rules/local/<name>.json`) |
| `exclude` | Sources whose entries are removed after the union (optional) |
| `domain_only` | Drop IP entries, for rule sets used in DNS rules (the `-Resolve` sets) |
| `min` | Smallest entry count accepted; below it the build fails and nothing is published |
| `adguard` | `required` / `optional` filter-list URLs converted with `sing-box rule-set convert --type adguard` |

## 🧠 How It Works

[.github/workflows/build.yml](.github/workflows/build.yml) runs in three cases: daily at 06:17 UTC+8, on manual dispatch, and on pushes that touch `rules/`, `scripts/` or the workflow itself.

1. Clone the MetaCubeX `sing` branch (geosite, geoip, asn).
2. Install the latest stable sing-box.
3. Run [scripts/compose.py](scripts/compose.py). It merges the sources, writes `.json`, and compiles `.srs`. The build fails if any of these happens: a set is below its `min`; a set shrank by more than half since the last publish; any compile fails.
4. Force-push the `sing` branch, only if any rule set changed. Branch layout:
   - `rs/`: own rule sets;
   - `bm7/`: a copy of `rs/`, so old URLs keep working;
   - `geo/`, `geo-lite/`, `asn/`: mirrored from upstream.
5. Re-enable the workflow through the API, so GitHub does not suspend the schedule after 60 days without commits.

## 🔀 Upstream & Differences

| | MetaCubeX/meta-rules-dat | This fork |
|---|---|---|
| geosite / geoip data | Built from v2fly, Loyalsoldier and others | Mirrored from MetaCubeX `sing`, not rebuilt |
| `.dat` / `.db` / `.mmdb`, `meta` branch, release | Published | Not published (the old `release` and `meta` branches are left as they are) |
| Service rule sets | — | `rs/`, built from [rules/manifest.json](rules/manifest.json) |
| bm7 lists | Still read from the archived repo | Replaced by geosite / geoip; leftovers frozen in [rules/local/](rules/local/) |

The fork does not merge upstream `master`. It follows upstream through its published `sing` branch, every build.

## 📁 Project Structure

```text
.github/workflows/build.yml   daily build and publish
rules/manifest.json           what to publish and from which sources
rules/local/*.json            frozen bm7 lists, supplements and own lists (sing-box source format)
scripts/compose.py            merge, check, write .json, compile .srs
```

## 🔨 Development

Prerequisites: Python 3.9+, sing-box in `PATH`, a local copy of the MetaCubeX `geo/` directory.

```bash
git clone --depth 1 --branch sing --filter=blob:none --sparse https://github.com/MetaCubeX/meta-rules-dat.git upstream
git -C upstream sparse-checkout set geo
python3 scripts/compose.py --manifest rules/manifest.json --local rules/local --geo upstream/geo --out out
```

Success prints a table of rule sets with their entry counts, and `out/` holds the `.json` and `.srs` files. The `adg` entry downloads about 35 MB of filter lists.

## 📚 Documentation

- [AGENTS.md](AGENTS.md): notes for AI coding agents and maintainers.
- [rules/manifest.json](rules/manifest.json): the list of published rule sets.

## 📄 License

GPL-3.0, inherited from [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat). See [LICENSE](LICENSE). Rule data belongs to its upstream projects: v2fly/domain-list-community, Loyalsoldier, blackmatrix7/ios_rule_script, and the AdGuard filter lists named in the manifest.
