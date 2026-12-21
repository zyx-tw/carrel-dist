<div align="center">

<h1>carrel-dist</h1>

<p><strong>Carrel 发版文件的公开副本：安装文件、镜像与插件压缩包。</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

</div>

```console
$ curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
$ curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
carrel-v0.81.2-linux-amd64.tar.gz: OK
```

Carrel 站点从这个 repo 的 releases 安装、升级与装插件。不论 Carrel 源代码 repo 是否公开，各站都照常运行。

## 功能

- **同一份文件**：每个文件都与来源发版的 sha256 相同
- **固定网址**：`https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`
- **也含插件**：每个插件发版，例如 `hpc-v0.4.1/hpc.tar.gz`

## 快速开始

```sh
curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` 对发版包打印 `OK`。

## 用法

1. 列出版本：`gh release list -R zyx-tw/carrel-dist`，或 GitHub API `repos/zyx-tw/carrel-dist/releases`。
2. 下载文件：`https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`。
3. 验证：每个发版都有 `SHA256SUMS`。
4. 运维工具：`tools/` 放管理员在节点上运行的脚本，例如 `tools/gpu-survey.py`(只读的 Proxmox 节点 GPU 测量)。用固定 commit 下载：`https://raw.githubusercontent.com/zyx-tw/carrel-dist/<commit>/tools/<file>`。

## 工作方式

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror, on each release| B[zyx-tw/carrel-dist releases] --> C[Carrel sites]
```

zyx-tw/carrel 每次发版都在自己的发版流程里跑这个 repo 的 `scripts/mirror.py`，所以源码 repo 可以是私有的。它用发版流程的 token 读源码，用只能写这个 repo 的 token(`CARREL_DIST_TOKEN`)写入。它用 sha256 比对每个来源发版与这里的副本，复制 v0.76.0 起的 Carrel 发版与全部插件发版。发版说明会去掉指向源码 repo 的链接，因为这里的读者打不开。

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
