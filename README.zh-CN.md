[English](README.md) · **简体中文**

# meta-rules-dat（10ta fork）

[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 fork：每天从仍在维护的上游构建一小组精选的 sing-box 规则集（`.srs`，另附可直接阅读的 `.json`）。

```text
https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.srs    ← use in sing-box
https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.json   ← same content, plain text
```

## 目录

- [💡 为什么](#-为什么)
- [🚀 快速开始](#-快速开始)
- [🔧 配置](#-配置)
- [🧠 工作原理](#-工作原理)
- [🔀 上游与差异](#-上游与差异)
- [📁 项目结构](#-项目结构)
- [🔨 开发](#-开发)
- [📚 文档地图](#-文档地图)
- [📄 许可](#-许可)

## 💡 为什么

本仓库服务的配置原先用的是 `blackmatrix7/ios_rule_script`（bm7）的服务分类列表。该仓库已于 2026-10-27 归档，列表从此不再更新。现在每个规则集都改由 `geosite` / `geoip` 数据构建，这些数据由 MetaCubeX 每天从 v2fly 和 Loyalsoldier 重新生成。上游没有对应维护版本的列表，以冻结文件的形式保存在本仓库。

## 🚀 快速开始

1. 从 [rules/manifest.json](rules/manifest.json) 里选一个规则集名，例如 `Telegram`。
2. 加入 sing-box 配置：

   ```json
   {
     "tag": "Telegram",
     "type": "remote",
     "format": "binary",
     "url": "https://raw.githubusercontent.com/10ta/meta-rules-dat/sing/rs/Telegram.srs"
   }
   ```

3. 运行 `sing-box check -c config.json`，配置有效时没有任何输出。

想看规则集的内容，把同一个地址里的 `.srs` 换成 `.json` 打开即可。

## 🔧 配置

[rules/manifest.json](rules/manifest.json) 里的每个键会生成 `rs/<键名>.srs` 和 `rs/<键名>.json`。

| 字段 | 含义 |
|---|---|
| `from` | 取并集的来源：`geosite:<name>`、`geoip:<name>`（MetaCubeX 的 `geo/`）、`local:<name>`（`rules/local/<name>.json`） |
| `exclude` | 并集之后要剔除的来源（可选） |
| `domain_only` | 去掉 IP 条目，供 DNS 规则使用（即 `-Resolve` 系列） |
| `min` | 可接受的最少条目数；低于它时构建失败，不发布 |
| `adguard` | `required` / `optional` 过滤列表地址，用 `sing-box rule-set convert --type adguard` 转换 |

## 🧠 工作原理

[.github/workflows/build.yml](.github/workflows/build.yml) 在三种情况下运行：每天 06:17（UTC+8）定时、手动触发、以及推送改动了 `rules/`、`scripts/` 或这个 workflow 本身时。

1. 克隆 MetaCubeX 的 `sing` 分支（geosite、geoip、asn）。
2. 安装最新正式版 sing-box。
3. 运行 [scripts/compose.py](scripts/compose.py)：合并各来源，写出 `.json`，编译出 `.srs`。出现以下任一情况时构建失败：某个规则集低于 `min`；某个规则集比上次发布缩水一半以上；任何一个编译失败。
4. 只有规则集确实有变化时，才强推 `sing` 分支。分支布局：
   - `rs/`：自有规则集；
   - `bm7/`：`rs/` 的副本，供旧地址继续使用；
   - `geo/`、`geo-lite/`、`asn/`：镜像自上游。
5. 通过 API 重新启用 workflow，避免仓库 60 天没有提交后，GitHub 停掉定时任务。

## 🔀 上游与差异

| | MetaCubeX/meta-rules-dat | 本 fork |
|---|---|---|
| geosite / geoip 数据 | 由 v2fly、Loyalsoldier 等构建 | 镜像 MetaCubeX `sing` 分支，不再自己重建 |
| `.dat` / `.db` / `.mmdb`、`meta` 分支、release | 发布 | 不发布（旧的 `release`、`meta` 分支保持原样） |
| 服务分类规则集 | — | `rs/`，由 [rules/manifest.json](rules/manifest.json) 构建 |
| bm7 列表 | 仍从已归档的仓库读取 | 改用 geosite / geoip；替代不了的部分冻结在 [rules/local/](rules/local/) |

本 fork 不合并上游的 `master`。每次构建都通过上游发布的 `sing` 分支跟进上游。

## 📁 项目结构

```text
.github/workflows/build.yml   daily build and publish
rules/manifest.json           what to publish and from which sources
rules/local/*.json            frozen bm7 lists, supplements and own lists (sing-box source format)
scripts/compose.py            merge, check, write .json, compile .srs
```

## 🔨 开发

前置要求：Python 3.9 及以上、`PATH` 里有 sing-box、本地有一份 MetaCubeX 的 `geo/` 目录。

```bash
git clone --depth 1 --branch sing --filter=blob:none --sparse https://github.com/MetaCubeX/meta-rules-dat.git upstream
git -C upstream sparse-checkout set geo
python3 scripts/compose.py --manifest rules/manifest.json --local rules/local --geo upstream/geo --out out
```

成功时会打印一张表，列出各规则集的条目数，`out/` 里是生成的 `.json` 和 `.srs`。注意 `adg` 这一项需要下载约 35 MB 的过滤列表。

## 📚 文档地图

- [AGENTS.md](AGENTS.md)：给 AI 编码代理和维护者看的说明。
- [rules/manifest.json](rules/manifest.json)：发布的规则集清单。

## 📄 许可

GPL-3.0，继承自 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)，见 [LICENSE](LICENSE)。规则数据的权利归各上游项目：v2fly/domain-list-community、Loyalsoldier、blackmatrix7/ios_rule_script，以及 manifest 里列出的各 AdGuard 过滤列表。
