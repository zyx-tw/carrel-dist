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

## How it works

```mermaid
flowchart LR
  A[zyx-tw/carrel releases] -->|mirror, on each release| B[zyx-tw/carrel-dist releases] --> C[Carrel sites]
```

Each zyx-tw/carrel release starts the mirror workflow, and a schedule every 15 minutes runs it as a fallback. It compares each source release with its copy here by sha256. It copies Carrel releases from v0.76.0 and every plugin release, and writes with this repository's own `GITHUB_TOKEN`.

## For AI agents

Facts for coding agents and LLM tools. The rules for changing the code are in [AGENTS.md](AGENTS.md).

- **Summary**: a public copy of Carrel's release files, so sites do not depend on the source repository being public
- **Type**: service
- **Interfaces**: HTTP `https://github.com/zyx-tw/carrel-dist/releases/download/<tag>/<file>`
- **Install**: none
- **Run**: `gh workflow run mirror -R zyx-tw/carrel-dist`
- **Verify**: `gh release list -R zyx-tw/carrel-dist --limit 3`
- **Config**: none
- **Secrets**: none; the workflow uses its own `GITHUB_TOKEN`
- **Limits**: GitHub keeps each file under 2 GiB; the installer image is 1.81 GB

## Development

```sh
git clone https://github.com/zyx-tw/carrel-dist && cd carrel-dist
python3 -I -m unittest discover -s tests -v
```

CI runs the unit tests on every pull request.

## License

[MIT](LICENSE)
