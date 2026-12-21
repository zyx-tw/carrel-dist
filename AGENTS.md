# carrel-dist

Rules for changing this repository. Read [README.md](README.md) first.

- Never upload a file by hand. Only `scripts/mirror.py`, run by zyx-tw/carrel's release workflow, writes releases, so every file matches its source sha256.
- Never delete a release or a file here: sites and old versions download them by address.
- Keep `scripts/mirror.py` on the Python standard library and `gh`.
- This repository has no workflow that reads the source: the source is private.
- Test with the fake GitHub in `tests/test_mirror.py`; never point a test at a real repository.
- Sites and old Carrel versions name these addresses: never rename the repository.
- `tools/` holds copies of operator scripts from the source's `scripts/`, byte for byte. Change one only by pull request with the source's new copy, and never move or delete one: operators download them by commit address.
