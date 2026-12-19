#!/usr/bin/env python3
"""Copy Carrel's published releases into this public repository.

Sites download release files from here, so they do not depend on the source
repository being public. Every run compares each source release with its copy
by the sha256 digest GitHub keeps for every file, and copies only what is
missing or changed. A downloaded file must match that digest before it is
uploaded.

Copies Carrel releases (vX.Y.Z) from SINCE on, and every plugin release
(<plugin>-vX.Y.Z). The source repository is private, so its release workflow
runs this script: SOURCE_TOKEN reads the source, GH_TOKEN writes here.

Release notes are copied without their links into the source repository,
which readers here cannot open.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

SOURCE = "zyx-tw/carrel"
SINCE = (0, 76, 0)
CORE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
PLUGIN = re.compile(r"[a-z][a-z0-9-]*-v\d+\.\d+\.\d+")


SOURCE_LINK = re.compile(r"\[([^\]]*)\]\(https://github\.com/(?:zyx-tw|NYCU-WinLab)/carrel/[^)]*\)")
SOURCE_URL = re.compile(r"https://github\.com/(?:zyx-tw|NYCU-WinLab)/carrel/(?:pull|issues)/(\d+)")


def gh(args, run=subprocess.run, token=None):
    env = None if token is None else {**os.environ, "GH_TOKEN": token}
    done = run(["gh", *args], capture_output=True, text=True, env=env)
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {done.stderr.strip()[:500]}")
    return done.stdout


def releases(repo, call=gh):
    """Every published release of repo: {tag: {"body", "assets": {name: sha256}}}."""
    out = {}
    for page in json.loads(call(["api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"]) or "[]"):
        for r in page:
            if r.get("draft") or r.get("prerelease"):
                continue
            assets = {a["name"]: a["digest"].split(":", 1)[1] for a in r.get("assets", [])
                      if a.get("state", "uploaded") == "uploaded" and (a.get("digest") or "").startswith("sha256:")}
            out[r["tag_name"]] = {"body": r.get("body") or "", "assets": assets}
    return out


def public_notes(body):
    """The source release notes, each link into the source replaced by its text."""
    body = SOURCE_URL.sub(r"#\1", SOURCE_LINK.sub(r"\1", body.strip()))
    return (body + "\n\n" if body else "") + f"Copied from {SOURCE}."


def wanted(tag):
    m = CORE.fullmatch(tag)
    return tuple(map(int, m.groups())) >= SINCE if m else bool(PLUGIN.fullmatch(tag))


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sync(dist, call=gh, read=None, tags=None):
    """Copy what is missing or changed, only tags when given.

    call writes dist; read reads the source (call when not given).
    Returns the (tag, name) pairs copied."""
    read = read or call
    have = releases(dist, call)
    copied = []
    for tag, r in sorted(releases(SOURCE, read).items()):
        if not wanted(tag) or not r["assets"] or (tags and tag not in tags):
            continue
        notes = public_notes(r["body"])
        if tag not in have:
            call(["release", "create", tag, "-R", dist, "--title", tag, "--notes", notes])
            have[tag] = {"body": notes, "assets": {}}
        elif have[tag]["body"].strip() != notes:
            call(["release", "edit", tag, "-R", dist, "--notes", notes])
        for name, digest in sorted(r["assets"].items()):
            if have[tag]["assets"].get(name) == digest:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                read(["release", "download", tag, "-R", SOURCE, "-p", name, "-D", tmp, "--clobber"])
                path = Path(tmp) / name
                if sha256(path) != digest:
                    raise RuntimeError(f"{tag}/{name} does not match its source sha256")
                call(["release", "upload", tag, str(path), "-R", dist, "--clobber"])
            copied.append((tag, name))
    return copied


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dist", required=True, help="this repository, owner/name")
    p.add_argument("--tag", action="append", help="copy only this release (repeatable); default every release")
    a = p.parse_args(argv)
    source_token = os.environ.get("SOURCE_TOKEN")
    for tag, name in sync(a.dist, read=lambda args: gh(args, token=source_token), tags=a.tag):
        print(f"copied {tag}/{name}")


if __name__ == "__main__":
    main()
