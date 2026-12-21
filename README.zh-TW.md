<div align="center">

<h1>carrel-dist</h1>

<p><strong>Carrel 發版檔案的公開副本：安裝檔、映像與外掛壓縮檔。</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

[English](README.md) | **繁體中文** | [简体中文](README.zh-CN.md)

</div>

```console
$ curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
$ curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
carrel-v0.81.2-linux-amd64.tar.gz: OK
```

Carrel 站點從這個 repo 的 releases 安裝、升級與裝外掛。不論 Carrel 原始碼 repo 是否公開，各站都照常運作。

## 功能

- **同一份檔案**：每個檔案都跟來源發版的 sha256 相同
- **固定網址**：`https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`
- **也含外掛**：每個外掛發版，例如 `hpc-v0.4.1/hpc.tar.gz`

## 快速開始

```sh
curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` 對發版包印出 `OK`。

## 用法

1. 列出版本：`gh release list -R zyx-tw/carrel-dist`，或 GitHub API `repos/zyx-tw/carrel-dist/releases`。
2. 下載檔案：`https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`。
3. 驗證：每個發版都有 `SHA256SUMS`。
4. 維運工具：`tools/` 放管理員在節點上跑的腳本，例如 `tools/gpu-survey.py`(唯讀的 Proxmox 節點 GPU 量測)。用固定 commit 下載：`https://raw.githubusercontent.com/zyx-tw/carrel-dist/<commit>/tools/<file>`。

## 運作方式

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror, on each release| B[zyx-tw/carrel-dist releases] --> C[Carrel sites]
```

zyx-tw/carrel 每次發版都在自己的發版流程裡跑這個 repo 的 `scripts/mirror.py`，所以原始碼 repo 可以是私有的。它用發版流程的 token 讀原始碼，用只能寫這個 repo 的 token(`CARREL_DIST_TOKEN`)寫入。它用 sha256 比對每個來源發版與這裡的副本，複製 v0.76.0 起的 Carrel 發版與全部外掛發版。發版說明會拿掉指向原始碼 repo 的連結，因為這裡的讀者打不開。

## For AI agents

Facts for coding agents and LLM tools. The rules for changing the code are in [AGENTS.md](AGENTS.md).

- **Summary**: a public copy of Carrel's release files, so sites do not depend on the source repository being public
- **Type**: service
- **Interfaces**: HTTP `https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`
- **Install**: none
- **Run**: `gh workflow run mirror.yml -R zyx-tw/carrel` (source admins)
- **Verify**: `gh release list -R zyx-tw/carrel-dist --limit 3`
- **Config**: none
- **Secrets**: none here; zyx-tw/carrel holds `CARREL_DIST_TOKEN`
- **Limits**: GitHub keeps each file under 2 GiB; the installer image is 1.81 GB

## Development

```sh
git clone https://github.com/zyx-tw/carrel-dist && cd carrel-dist
python3 -I -m unittest discover -s tests -v
```

CI runs the unit tests on every pull request.

## License

[MIT](LICENSE)
