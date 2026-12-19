<div align="center">

<h1>carrel-dist</h1>

<p><strong>Carrel 的安装文件、插件压缩包与发版索引，放在同一个公开地址。</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

</div>

```console
$ curl -fsSL https://dl.carrel.zyx.tw/index.json | jq -r .latest
v0.81.2
```

Carrel 站点从 `https://dl.carrel.zyx.tw` 安装、升级与装插件。不论 Carrel 源代码 repo 是否公开，这个地址都能用。

## 功能

- **固定地址**：每一版的每个文件都在 `dl.carrel.zyx.tw/<tag>/<file>`
- **验过的副本**：每个文件都与来源发版的 sha256 相同
- **单一索引**：`index.json` 列出每一版、每个文件的 sha256 与大小

## 快速开始

```sh
curl -fsSLO https://dl.carrel.zyx.tw/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://dl.carrel.zyx.tw/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` 对发版包打印 `OK`。

## 用法

| 地址 | 内容 |
|---|---|
| `https://dl.carrel.zyx.tw/<tag>/<file>` | 某一版的一个文件，例如 `hpc-v0.4.1/hpc.tar.gz` |
| `https://dl.carrel.zyx.tw/latest/<file>` | 最新一个完整 Carrel 发版的一个文件 |
| `https://dl.carrel.zyx.tw/index.json` | 每一版、它的文件、sha256 与大小 |

## 配置

| 项目 | 设置什么 | 默认 |
|-----|------|---------|
| `mirror.json` 的 `source` | 发版的来源 repo | `zyx-tw/carrel` |
| `mirror.json` 的 `since` | 复制的最旧 Carrel 版本；插件发版全部复制 | `v0.76.0` |
| `SOURCE_TOKEN` secret | 来源改私有后，读来源用的只读 token | 未设置 |

## 工作方式

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror workflow, every 15 minutes| B[zyx-tw/carrel-dist releases and index.json]
  B --> C[dl.carrel.zyx.tw redirects] --> D[Carrel sites]
```

mirror workflow 用 sha256 比对每个来源发版与这里的副本，只复制缺少或变更的文件。它用这个 repo 自己的 `GITHUB_TOKEN` 写入。`dl.carrel.zyx.tw` 是 gateway 上的转址(zyx-tw/network)，文件搬到别的存储时，各站不用改。

## For AI agents

Facts for coding agents and LLM tools. The rules for changing the code are in [AGENTS.md](AGENTS.md).

- **Summary**: a public copy of Carrel's release files, served at dl.carrel.zyx.tw
- **Type**: service
- **Interfaces**: HTTP `https://dl.carrel.zyx.tw`
- **Install**: none
- **Run**: `gh workflow run mirror -R zyx-tw/carrel-dist`
- **Verify**: `curl -fsSL https://dl.carrel.zyx.tw/index.json | jq .latest`
- **Config**: `mirror.json`
- **Secrets**: `SOURCE_TOKEN` (optional, read-only on the source repository), in the repository's Actions secrets
- **Limits**: GitHub keeps each file under 2 GiB; the installer image is 1.81 GB

## Development

```sh
git clone https://github.com/zyx-tw/carrel-dist && cd carrel-dist
python3 -I -m unittest discover -s tests -v
```

CI runs the unit tests on every pull request.

## License

[MIT](LICENSE)
