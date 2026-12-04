# path

Pure POSIX path manipulation for Crush in pure Crush, with **zero
capabilities**: strings in, strings out. No filesystem access, no working
directory, no globbing — just the string rules from Python's `posixpath`.

## Use

Add it to your `capsule.toml`:

```toml
[[dependencies]]
name = "path"
git  = "https://github.com/nixpt/path-crush"
tag  = "v0.1.0"
```

then `import path` in your program:

```crush
import path

fn main() {
    let full = path.join("src", "lib/../main.crush")
    print(path.normalize(full))          // src/main.crush
    print(path.dirname(full))            // src/lib/..
    print(path.basename(full))           // main.crush
    print(path.extension(full))          // .crush
    print(path.stem(full))               // main
    print(path.components(full))         // [src, lib, .., main.crush]
    print(path.relative("/a/b", "/a/b/c")) // c
}
```

## API

| Call | Result |
| --- | --- |
| `join(a, b)` | `posixpath.join`: `b` wins when it is absolute, otherwise one `/` between them; no normalization |
| `normalize(p)` | collapse `//`, `.` and `..`; keep a leading `..` on a relative path |
| `dirname(p)` | everything before the last `/` (with no trailing slash, except the root) |
| `basename(p)` | everything after the last `/` |
| `extension(p)` | the suffix **including its dot** — `.gz`, `""`, `.` |
| `stem(p)` | the path without that suffix |
| `is_absolute(p)` | `true` when the path starts with `/` |
| `relative(from, to)` | lexical relative path from `from` to `to` |
| `split(p)` | `{"dir": ..., "base": ...}`, as `posixpath.split` |
| `components(p)` | the segments; `["/", ...]` for an absolute path |

## Semantics

`normalize` is the workhorse:

```
/a//b/./c/..   -> /a/b
a/b/../c       -> a/c
/../a          -> /a        .. at the root is dropped
../a           -> ../a      leading .. on a relative path is kept
a/../..        -> ..
a/             -> a         trailing slashes go
```

`dirname` and `basename` split at the last slash without normalizing, so
`dirname("a/./b")` is `a/.` and `basename("a/b/")` is `""` — a trailing slash
means an empty base (POSIX `basename(1)` would print `b`; call `normalize`
first if that is what you want).

`extension` follows `posixpath.splitext`, where a leading dot belongs to the
name and the extension is whatever follows the last dot after the last slash:

```
a.tar.gz   stem a.tar   extension .gz
.bashrc    stem .bashrc extension ""
a.         stem a       extension .
d.d/f      stem d.d/f   extension ""
```

`components` follows `pathlib.PurePosixPath.parts`: `.` and repeated slashes
disappear, `..` is kept, and an absolute path starts with `/`.

`relative` normalizes both sides, drops the shared prefix and walks up with
`..`; equal paths give `.`.

All indexing is by **character**, not by byte: Crush's `str.len` counts bytes
while `str.char_at` counts characters, and `str.substring` slices bytes and
aborts the process when an index lands inside a multi-byte character
(crush-ast#632). Every function here works on the array returned by
`str.char_at`, so `über`, `日本語` and emoji are split, sliced and compared
correctly; the parity table includes such paths.

## Differences from Python

The tests compare against `posixpath`; these are the deliberate differences,
and every one of them is asserted in `tests/test_path.crush`.

- **`normalize("")` is `""`.** `posixpath.normpath("")` invents `"."`. An
  empty path stays empty here, which keeps `join`/`normalize` chains honest;
  `normalize(".")` is still `"."`.
- **A run of leading slashes is one root.** `normalize("//a")` is `/a` and
  `dirname("//a")` is `/`, where `posixpath` keeps the double slash
  (`normpath("//a") == "//a"`, `split("//a")[0] == "//"`) because POSIX lets
  `//` mean something implementation-defined. `components("//a")` is
  `["/", "a"]` where `pathlib` gives `["//", "a"]`.
- **`relative` never looks at the working directory.** It is computed from the
  strings alone:
  - two relative paths compare segment by segment, and a leading `..` stays a
    segment — `relative("../a", "b")` is `"../../b"`, while `posixpath.relpath`
    resolves the `..` against the real cwd and its answer changes with it;
  - a mixed pair reads the relative side as rooted at `/` —
    `relative("/a", "b")` is `"../b"`;
  - an empty path counts as `.` — `relative("a", "")` is `".."`, where
    `posixpath.relpath` raises `ValueError`.

Everything else — `join`, `normalize` of non-empty paths, `split`, `dirname`,
`basename`, `splitext`, `isabs`, `components`, and `relative` whenever
`posixpath` gives a cwd-independent answer — matches Python exactly.

## Tests

```sh
./run-tests.sh
```

The runner audits `src/path.crush` for capabilities, runs the suite and then
`crush-pkg check`. The suite lives in its own small package, `tests/`, whose
`capsule.toml` depends on `..` (this library) and on
[crush-test](https://github.com/nixpt/crush-test) `v0.1.1`; `capsule.lock`
pins the resolved commit. `crush-pkg run` inside `tests/` fetches and runs it.
Set `CRUSH_RUN` / `CRUSH_PKG` to use different binaries.

`tests/data/posixpath_cases.crush` is generated, not hand-written: 377 calls
across the ten functions — paths built from `/ . .. a b.c` and empty segments
plus a curated set of edge cases — each recorded with the answer from Python's
`posixpath` (and `pathlib` for `components`). The suite replays every row and
fails on any difference. 43 more cases are skipped by the generator because
they hit one of the differences above (14 leading-slash cases, 26 where
`posixpath.relpath` depends on the cwd, 3 empty-string cases); those are the
hand-written assertions.

To regenerate:

```sh
python3 tools/gen_cases.py
```

Part of the Crush capsule libraries, listed in the [capsules](https://github.com/nixpt/capsules) index.

## License

Licensed under either of [MIT](LICENSE-MIT) or [Apache License 2.0](LICENSE-APACHE) at
your option.
