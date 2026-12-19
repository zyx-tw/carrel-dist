# carrel-dist

Rules for changing this repository. Read [README.md](README.md) first.

- Never upload a file by hand. Only the mirror workflow writes releases, so every file matches its source sha256.
- Never delete a release or a file here: sites and old versions download them by address.
- Keep `scripts/mirror.py` on the Python standard library and `gh`.
- Test with the fake GitHub in `tests/test_mirror.py`; never point a test at a real repository.
- An address change goes to the `dl.carrel.zyx.tw` block of `gateway/Caddyfile` in zyx-tw/network first.
