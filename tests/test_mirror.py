import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("mirror", Path(__file__).resolve().parents[1] / "scripts" / "mirror.py")
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


class FakeGitHub:
    """Two repositories of releases, driven through the gh arguments mirror.py uses."""

    def __init__(self, files):
        self.files = files  # {(repo, tag, name): bytes}
        self.created = []
        self.uploaded = []

    def release(self, repo, tag):
        assets = [{"name": n, "size": len(d), "digest": digest(d), "state": "uploaded"}
                  for (r, t, n), d in sorted(self.files.items()) if r == repo and t == tag and n]
        return {"tag_name": tag, "draft": False, "prerelease": False, "published_at": "2026-12-19T00:00:00Z", "body": "notes", "assets": assets}

    def __call__(self, args):
        if args[0] == "api":
            repo = args[3].split("/")[1] + "/" + args[3].split("/")[2]
            tags = sorted({t for (r, t, _n) in self.files if r == repo})
            return json.dumps([[self.release(repo, t) for t in tags]])
        verb, tag, rest = args[1], args[2], args[3:]
        repo = rest[rest.index("-R") + 1]
        if verb == "create":
            self.created.append((repo, tag))
            self.files[(repo, tag, "")] = b""
        elif verb == "edit":
            self.latest = tag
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
            ("src/c", "v0.75.0", "SHA256SUMS"): b"old",
            ("src/c", "v0.76.0", "carrel-v0.76.0-linux-amd64.tar.gz"): b"core",
            ("src/c", "v0.76.0", mirror.LAST): b"iso",
            ("src/c", "v0.77.0", "carrel-v0.77.0-linux-amd64.tar.gz"): b"building",
            ("src/c", "hpc-v0.4.1", "hpc.tar.gz"): b"plugin",
            ("src/c", "notes-only", "x"): b"x",
        })

    def test_copies_wanted_releases_once(self):
        copied = mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        self.assertEqual(sorted(copied), [("hpc-v0.4.1", "hpc.tar.gz"), ("v0.76.0", mirror.LAST),
                                          ("v0.76.0", "carrel-v0.76.0-linux-amd64.tar.gz"), ("v0.77.0", "carrel-v0.77.0-linux-amd64.tar.gz")])
        self.assertEqual(mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh), [])

    def test_recopies_a_changed_asset(self):
        mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        self.gh.files[("src/c", "hpc-v0.4.1", "hpc.tar.gz")] = b"rebuilt"
        self.assertEqual(mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh), [("hpc-v0.4.1", "hpc.tar.gz")])
        self.assertEqual(self.gh.files[("me/dist", "hpc-v0.4.1", "hpc.tar.gz")], b"rebuilt")

    def test_a_new_release_does_not_take_the_latest_mark(self):
        mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        self.gh.files[("src/c", "v0.78.0", "carrel-v0.78.0-linux-amd64.tar.gz")] = b"next"
        mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        self.assertEqual(self.gh.latest, "v0.76.0")

    def test_refuses_a_download_that_does_not_match(self):
        self.gh.files[("bad", "hpc-v0.4.1", "hpc.tar.gz")] = b"tampered"
        with self.assertRaises(RuntimeError):
            mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        self.assertNotIn(("hpc-v0.4.1", "hpc.tar.gz"), self.gh.uploaded)

    def test_index_latest_is_the_newest_complete_core_release(self):
        mirror.sync("src/c", "me/dist", "v0.76.0", call=self.gh)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.json"
            changed, newest = mirror.write_index("me/dist", path, call=self.gh)
            self.assertTrue(changed)
            self.assertEqual(newest, "v0.76.0")
            index = json.loads(path.read_text())
            self.assertEqual([r["tag"] for r in index["releases"]], ["v0.76.0", "v0.77.0", "hpc-v0.4.1"])
            self.assertEqual(index["releases"][2]["assets"]["hpc.tar.gz"]["sha256"], hashlib.sha256(b"plugin").hexdigest())
            self.assertEqual(mirror.write_index("me/dist", path, call=self.gh), (False, "v0.76.0"))


if __name__ == "__main__":
    unittest.main()
