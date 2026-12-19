<div align="center">

<h1>carrel-dist</h1>

<p><strong>Carrel's installers, plugin archives and release index, at one public address.</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

**English** | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)

</div>

```console
$ curl -fsSL https://dl.carrel.zyx.tw/index.json | jq -r .latest
v0.81.2
```

Carrel sites install, upgrade and add plugins from `https://dl.carrel.zyx.tw`. That address works whether or not the Carrel source repository is public.

## Features

- **Fixed addresses**: every file of every release at `dl.carrel.zyx.tw/<tag>/<file>`
- **Checked copies**: every file matches the sha256 of its source release
- **One index**: `index.json` lists every release with the sha256 and size of each file

## Quick start

```sh
curl -fsSLO https://dl.carrel.zyx.tw/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://dl.carrel.zyx.tw/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` prints `OK` for the archive.

## Usage

| Address | Gives |
|---|---|
| `https://dl.carrel.zyx.tw/<tag>/<file>` | one file of one release, such as `hpc-v0.4.1/hpc.tar.gz` |
| `https://dl.carrel.zyx.tw/latest/<file>` | one file of the newest complete Carrel release |
| `https://dl.carrel.zyx.tw/index.json` | every release, its files, their sha256 and size |

## Configuration

| Key | Sets | Default |
|-----|------|---------|
| `source` in `mirror.json` | the repository releases come from | `zyx-tw/carrel` |
| `since` in `mirror.json` | the oldest Carrel release copied; plugin releases are all copied | `v0.76.0` |
| `SOURCE_TOKEN` secret | a read-only token for the source, once it is private | unset |

## How it works

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror workflow, every 15 minutes| B[zyx-tw/carrel-dist releases and index.json]
  B --> C[dl.carrel.zyx.tw redirects] --> D[Carrel sites]
```

The mirror workflow compares every source release with its copy here by sha256, and copies what is missing or changed. It writes with this repository's own `GITHUB_TOKEN`. `dl.carrel.zyx.tw` is a redirect on the gateway (zyx-tw/network), so the files can move to other storage without a change on any site.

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
