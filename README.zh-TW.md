<div align="center">

<h1>carrel-dist</h1>

<p><strong>Carrel 的安裝檔、外掛壓縮檔與發版索引，放在同一個公開位址。</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

[English](README.md) | **繁體中文** | [简体中文](README.zh-CN.md)

</div>

```console
$ curl -fsSL https://dl.carrel.zyx.tw/index.json | jq -r .latest
v0.81.2
```

Carrel 站點從 `https://dl.carrel.zyx.tw` 安裝、升級與裝外掛。不論 Carrel 原始碼 repo 是否公開，這個位址都能用。

## 功能

- **固定位址**：每一版的每個檔案都在 `dl.carrel.zyx.tw/<tag>/<file>`
- **驗過的副本**：每個檔案都跟來源發版的 sha256 相同
- **單一索引**：`index.json` 列出每一版、每個檔案的 sha256 與大小

## 快速開始

```sh
curl -fsSLO https://dl.carrel.zyx.tw/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://dl.carrel.zyx.tw/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` 對發版包印出 `OK`。

## 用法

| 位址 | 內容 |
|---|---|
| `https://dl.carrel.zyx.tw/<tag>/<file>` | 某一版的一個檔案，例如 `hpc-v0.4.1/hpc.tar.gz` |
| `https://dl.carrel.zyx.tw/latest/<file>` | 最新一個完整 Carrel 發版的一個檔案 |
| `https://dl.carrel.zyx.tw/index.json` | 每一版、它的檔案、sha256 與大小 |

## 設定

| 項目 | 設定什麼 | 預設 |
|-----|------|---------|
| `mirror.json` 的 `source` | 發版的來源 repo | `zyx-tw/carrel` |
| `mirror.json` 的 `since` | 複製的最舊 Carrel 版本；外掛發版全部複製 | `v0.76.0` |
| `SOURCE_TOKEN` secret | 來源改私有後，讀來源用的唯讀 token | 未設定 |

## 運作方式

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror workflow, every 15 minutes| B[zyx-tw/carrel-dist releases and index.json]
  B --> C[dl.carrel.zyx.tw redirects] --> D[Carrel sites]
```

mirror workflow 用 sha256 比對每個來源發版與這裡的副本，只複製缺少或變更的檔案。它用這個 repo 自己的 `GITHUB_TOKEN` 寫入。`dl.carrel.zyx.tw` 是 gateway 上的轉址(zyx-tw/network)，檔案搬到別的儲存時，各站不用改。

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
