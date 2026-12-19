#!/usr/bin/env python3
"""Copy Carrel's published releases into this repository.

Sites download from https://dl.carrel.zyx.tw, which redirects here, so they
never depend on the source repository being public. Every run compares each
source release with its copy here by the sha256 digest GitHub keeps for every
asset, and copies only what is missing or changed. A downloaded asset must
match the source digest before it is uploaded. Then it writes index.json:
every copied release with its assets, the list carrel-cli.py upgrades from.

Copies core releases (vX.Y.Z) from the "since" tag in mirror.json, and every
plugin release (<plugin>-vX.Y.Z).
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
PLUGIN = re.compile(r"([a-z][a-z0-9-]*)-v(\d+)\.(\d+)\.(\d+)")
# The release workflow uploads this one last: a core release without it is
# still being built, so it does not become "latest" yet.
LAST = "carrel-installer-amd64.iso.sha256"


def gh(args, run=subprocess.run, token=None):
    env = {**os.environ, "GH_TOKEN": token} if token else None
    done = run(["gh", *args], capture_output=True, text=True, env=env)
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {done.stderr.strip()[:500]}")
    return done.stdout


def releases(repo, call=gh):
    """Every published release of repo: [{"tag", "published_at", "body", "assets": {name: {"sha256", "size"}}}]."""
    out = []
    pages = json.loads(call(["api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"]) or "[]")
    for page in pages:
        for r in page:
            if r.get("draft") or r.get("prerelease"):
                continue
            assets = {}
            for a in r.get("assets", []):
                digest = a.get("digest") or ""
                if a.get("state", "uploaded") == "uploaded" and digest.startswith("sha256:"):
                    assets[a["name"]] = {"sha256": digest.split(":", 1)[1], "size": a["size"]}
            out.append({"tag": r["tag_name"], "published_at": r.get("published_at"), "body": r.get("body") or "", "assets": assets})
    return out


def key(tag):
    m = CORE.fullmatch(tag)
    if m:
        return ("", *map(int, m.groups()))
    m = PLUGIN.fullmatch(tag)
    if m:
        return (m.group(1), *map(int, m.groups()[1:]))
    return None


def wanted(tag, since):
    k = key(tag)
    if k is None:
        return False
    return bool(k[0]) or k >= key(since)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def notes(source, release):
    body = release["body"].strip()
    line = f"Copied from {source} {release['tag']}; every file matches its source sha256."
    return f"{body}\n\n{line}" if body else line


def sync(source, dist, since, call=gh, read=None, work=None):
    """Copy what is missing or changed. Returns the list of (tag, name) copied.
    read is the gh for the source repository: its own token once it is private."""
    read = read or call
    have = {r["tag"]: r for r in releases(dist, call)}
    # GitHub can mark a new release "latest" whatever --latest says: put the
    # mark back on the newest complete release after each one is created.
    keep = latest([{"tag": t, "assets": r["assets"]} for t, r in have.items()])
    copied = []
    for r in sorted(releases(source, read), key=lambda r: (key(r["tag"]) or ("~",))):
        if not wanted(r["tag"], since) or not r["assets"]:
            continue
        tag = r["tag"]
        if tag not in have:
            call(["release", "create", tag, "-R", dist, "--title", tag, "--notes", notes(source, r), "--latest=false"])
            have[tag] = {"assets": {}}
            if keep:
                call(["release", "edit", keep, "-R", dist, "--latest"])
        for name, asset in sorted(r["assets"].items()):
            if have[tag]["assets"].get(name, {}).get("sha256") == asset["sha256"]:
                continue
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                read(["release", "download", tag, "-R", source, "-p", name, "-D", tmp, "--clobber"])
                path = Path(tmp) / name
                if sha256(path) != asset["sha256"]:
                    raise RuntimeError(f"{tag}/{name} does not match its source sha256")
                call(["release", "upload", tag, str(path), "-R", dist, "--clobber"])
            copied.append((tag, name))
    return copied


def latest(index):
    """The newest core release that is complete here."""
    done = [r["tag"] for r in index if CORE.fullmatch(r["tag"]) and LAST in r["assets"]]
    return max(done, key=key) if done else None


def write_index(dist, path, call=gh):
    index = sorted(releases(dist, call), key=lambda r: key(r["tag"]) or ("~",))
    index = [{"tag": r["tag"], "published_at": r["published_at"], "assets": r["assets"]} for r in index if key(r["tag"])]
    text = json.dumps({"v": 1, "latest": latest(index), "releases": index}, indent=1, sort_keys=True) + "\n"
    old = path.read_text() if path.exists() else ""
    path.write_text(text)
    return text != old, latest(index)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dist", required=True, help="this repository, owner/name")
    p.add_argument("--index", default=str(ROOT / "index.json"))
    a = p.parse_args(argv)
    config = json.loads((ROOT / "mirror.json").read_text())
    token = os.environ.get("SOURCE_TOKEN")
    read = (lambda args: gh(args, token=token)) if token else None
    for tag, name in sync(config["source"], a.dist, config["since"], read=read):
        print(f"copied {tag}/{name}")
    changed, newest = write_index(a.dist, Path(a.index))
    if newest:
        gh(["release", "edit", newest, "-R", a.dist, "--latest"])
    print(f"latest {newest}; index {'changed' if changed else 'unchanged'}")


if __name__ == "__main__":
    main()
