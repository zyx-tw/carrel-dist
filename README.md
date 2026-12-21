<div align="center">

<h1>carrel-dist</h1>

<p><strong>A public copy of Carrel's release files: installers, images and plugin archives.</strong></p>

[![CI](https://img.shields.io/github/actions/workflow/status/zyx-tw/carrel-dist/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/zyx-tw/carrel-dist/actions)
[![Release](https://img.shields.io/github/v/release/zyx-tw/carrel-dist?style=flat-square&sort=semver)](https://github.com/zyx-tw/carrel-dist/releases)
[![License](https://img.shields.io/github/license/zyx-tw/carrel-dist?style=flat-square)](LICENSE)

**English** | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)

</div>

```console
$ curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
$ curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
carrel-v0.81.2-linux-amd64.tar.gz: OK
```

Carrel sites install, upgrade and add plugins from this repository's releases. They keep working whether or not the Carrel source repository is public.

## Features

- **Same files**: every file matches the sha256 of its source release
- **Fixed addresses**: `https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`
- **Plugins too**: every plugin release, such as `hpc-v0.4.1/hpc.tar.gz`

## Quick start

```sh
curl -fsSLO https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/carrel-v0.81.2-linux-amd64.tar.gz
curl -fsSL https://github.com/zyx-tw/carrel-dist/releases/download/v0.81.2/SHA256SUMS | sha256sum -c --ignore-missing
```

`sha256sum` prints `OK` for the archive.

## Usage

1. List releases: `gh release list -R zyx-tw/carrel-dist`, or the GitHub API `repos/zyx-tw/carrel-dist/releases`.
2. Download a file: `https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`.
3. Check it: every release has a `SHA256SUMS` file.
4. Operator tools: `tools/` holds scripts an operator runs on a node, such as `tools/gpu-survey.py`, a read-only GPU survey of a Proxmox node. Download one at a commit: `https://raw.githubusercontent.com/zyx-tw/carrel-dist/<commit>/tools/<file>`.

## How it works

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror, on each release| B[zyx-tw/carrel-dist releases] --> C[Carrel sites]
```

Each zyx-tw/carrel release runs `scripts/mirror.py` from this repository, in its own release workflow, so the source repository can be private. It reads the source with that workflow's token and writes here with a token that can only write this repository (`CARREL_DIST_TOKEN`). It compares each source release with its copy here by sha256, and copies Carrel releases from v0.76.0 and every plugin release. Release notes come without their links into the source, which readers here cannot open.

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
