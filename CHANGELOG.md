# Changelog

## 0.1.0

First public release.

- Pure-Crush POSIX path manipulation with **zero capabilities**: strings in,
  strings out, no filesystem access and no working-directory lookups.
- `join`, `normalize`, `dirname`, `basename`, `extension` / `stem`, `split`,
  `components`, `is_absolute` and `relative`, following Python `posixpath`
  (`join`, `normpath`, `split`, `splitext`, `isabs`, `relpath`) and
  `pathlib.PurePosixPath.parts` for `components`.
- `extension` keeps its dot (`.gz`), and dotfiles have no extension:
  `.bashrc` -> `""`, `a.tar.gz` -> `.gz`, `a.` -> `.`.
- Deliberate differences from `posixpath`, documented in the README and
  asserted in the suite: `normalize("")` is `""`; a leading run of slashes is
  one root (`//a` -> `/a`); `relative` is lexical and cwd-free (leading `..`
  stays a segment, a mixed pair roots the relative side at `/`, an empty path
  counts as `.`).
- Character-based, not byte-based: indices come from `str.char_at` and text is
  rebuilt by joining characters, because `str.len` counts bytes and
  `str.substring` slices bytes (and aborts the process on a boundary inside a
  multi-byte character, crush-ast#632). Non-ASCII paths (`#über`, `日本語`,
  emoji) are covered by the suite and the generated table.
- Behaviour checked against Python: `tools/gen_cases.py` records 586 calls
  over paths built from `/ . .. a b.c` and empty segments into
  `tests/data/posixpath_cases.crush`, and the suite replays all of them. The
  50 cases that hit a documented difference are excluded from the table and
  covered by hand-written assertions.
- Tests run through a small `tests/` package that depends on this library by
  path and on crush-test `v0.1.1` by git.
