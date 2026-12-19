import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("mirror", Path(__file__).resolve().parents[1] / "scripts" / "mirror.py")
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)
SRC, DIST = mirror.SOURCE, "me/dist"


class FakeGitHub:
    """Two repositories of releases, driven through the gh arguments mirror.py uses."""

    def __init__(self, files):
        self.files = files  # {(repo, tag, name): bytes}; name "" marks an empty release
        self.notes = {}  # {(repo, tag): body}; "notes" when not set
        self.uploaded = []
        self.edited = []
        self.calls = []  # (repo, verb) of every call

    def release(self, repo, tag):
        assets = [{"name": n, "digest": "sha256:" + hashlib.sha256(d).hexdigest(), "state": "uploaded"}
                  for (r, t, n), d in sorted(self.files.items()) if r == repo and t == tag and n]
        return {"tag_name": tag, "body": self.notes.get((repo, tag), "notes"), "assets": assets}

    def __call__(self, args):
        if args[0] == "api":
            repo = "/".join(args[3].split("/")[1:3]).split("?")[0]
            self.calls.append((repo, "list"))
            tags = sorted({t for (r, t, _n) in self.files if r == repo})
            return json.dumps([[self.release(repo, t) for t in tags]])
        verb, tag, rest = args[1], args[2], args[3:]
        repo = rest[rest.index("-R") + 1]
        self.calls.append((repo, verb))
        if verb == "create":
            self.files[(repo, tag, "")] = b""
            self.notes[(repo, tag)] = rest[rest.index("--notes") + 1]
        elif verb == "edit":
            self.notes[(repo, tag)] = rest[rest.index("--notes") + 1]
            self.edited.append(tag)
        elif verb == "download":
            name, out = rest[rest.index("-p") + 1], Path(rest[rest.index("-D") + 1])
            (out / name).write_bytes(self.files.get(("bad", tag, name), self.files[(repo, tag, name)]))
        elif verb == "upload":
            path = Path(rest[0])
            self.files[(repo, tag, path.name)] = path.read_bytes()
            self.uploaded.append((tag, path.name))
        return ""


class MirrorTest(unittest.TestCase):
    def setUp(self):
        self.gh = FakeGitHub({
            (SRC, "v0.75.0", "SHA256SUMS"): b"old",
            (SRC, "v0.76.0", "carrel-v0.76.0-linux-amd64.tar.gz"): b"core",
            (SRC, "hpc-v0.4.1", "hpc.tar.gz"): b"plugin",
            (SRC, "notes-only", "x"): b"x",
        })

    def test_copies_wanted_releases_once(self):
        copied = mirror.sync(DIST, call=self.gh)
        self.assertEqual(sorted(copied), [("hpc-v0.4.1", "hpc.tar.gz"), ("v0.76.0", "carrel-v0.76.0-linux-amd64.tar.gz")])
        self.assertEqual(mirror.sync(DIST, call=self.gh), [])

    def test_recopies_a_changed_file(self):
        mirror.sync(DIST, call=self.gh)
        self.gh.files[(SRC, "hpc-v0.4.1", "hpc.tar.gz")] = b"rebuilt"
        self.assertEqual(mirror.sync(DIST, call=self.gh), [("hpc-v0.4.1", "hpc.tar.gz")])
        self.assertEqual(self.gh.files[(DIST, "hpc-v0.4.1", "hpc.tar.gz")], b"rebuilt")

    def test_refuses_a_download_that_does_not_match(self):
        self.gh.files[("bad", "hpc-v0.4.1", "hpc.tar.gz")] = b"tampered"
        with self.assertRaises(RuntimeError):
            mirror.sync(DIST, call=self.gh)
        self.assertNotIn(("hpc-v0.4.1", "hpc.tar.gz"), self.gh.uploaded)

    def test_reads_the_source_and_writes_here_with_separate_callers(self):
        reads = []

        def read(args):
            reads.append(args)
            return self.gh(args)

        writes_before = len(self.gh.calls)
        mirror.sync(DIST, call=self.gh, read=read)
        source = [c for c in self.gh.calls[writes_before:] if c[0] == SRC]
        self.assertEqual(len(source), len(reads))
        self.assertTrue(reads)
        self.assertTrue(all("-R" not in a or a[a.index("-R") + 1] == SRC for a in reads))

    def test_copies_only_the_named_tags(self):
        copied = mirror.sync(DIST, call=self.gh, tags=["hpc-v0.4.1"])
        self.assertEqual(copied, [("hpc-v0.4.1", "hpc.tar.gz")])

    def test_notes_drop_links_into_the_source(self):
        self.gh.notes[(SRC, "v0.76.0")] = (
            "## [0.76.0](https://github.com/zyx-tw/carrel/compare/v0.75.0...v0.76.0)\n"
            "* fix ([#12](https://github.com/NYCU-WinLab/carrel/issues/12)) ([abc](https://github.com/zyx-tw/carrel/commit/abc))\n"
            "* see [carrel-dist](https://github.com/zyx-tw/carrel-dist/releases)\n"
            "* the table is in https://github.com/zyx-tw/carrel/pull/1496.")
        mirror.sync(DIST, call=self.gh)
        notes = self.gh.notes[(DIST, "v0.76.0")]
        self.assertNotIn("github.com/zyx-tw/carrel/", notes)
        self.assertNotIn("NYCU-WinLab/carrel", notes)
        self.assertIn("## 0.76.0", notes)
        self.assertIn("(#12) (abc)", notes)
        self.assertIn("the table is in #1496.", notes)
        self.assertIn("(https://github.com/zyx-tw/carrel-dist/releases)", notes)

    def test_rewrites_old_notes_once(self):
        mirror.sync(DIST, call=self.gh)
        self.gh.notes[(DIST, "v0.76.0")] = "old copy with [a link](https://github.com/zyx-tw/carrel/pull/1)"
        mirror.sync(DIST, call=self.gh)
        self.assertEqual(self.gh.edited, ["v0.76.0"])
        mirror.sync(DIST, call=self.gh)
        self.assertEqual(self.gh.edited, ["v0.76.0"])


if __name__ == "__main__":
    unittest.main()
