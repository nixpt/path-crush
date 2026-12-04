#!/usr/bin/env python3
"""Generate the posixpath parity table for path-crush.

For every case, the expected value comes from Python's posixpath (and
pathlib.PurePosixPath.parts for components). Cases that hit one of the
documented deliberate differences are left out of the table - they are
asserted by hand in tests/test_path.crush - and this script reports how many
were skipped and why.

    python3 tools/gen_cases.py
"""

import os
import posixpath
import random
import tempfile
from pathlib import Path
from pathlib import PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "data" / "posixpath_cases.crush"
SEED = 20261203

UNARY_OPS = ["normalize", "dirname", "basename", "extension", "stem", "is_absolute", "components", "split"]

SEED_PATHS = [
    "",
    "/",
    "//",
    "///",
    "a",
    "a/",
    "/a",
    "/a/",
    "a/b",
    "/a/b/",
    ".",
    "./",
    "..",
    "../",
    "a/..",
    "a/../b",
    "../a",
    "/../a",
    "a//b",
    "a/./b",
    "/a//b/./c/..",
    "//a",
    "//a/b",
    "a.",
    ".bashrc",
    "a.tar.gz",
    "d.d/f",
    "d.d/f.g",
    "x/y/../..",
    "./a",
    "...",
    "a..b",
    ".a.b",
    "/a/b/c.d/e.f",
    "src/lib/../main.crush",
    "a/b/c/",
    # Non-ASCII: str.len is byte-based and str.substring slices bytes, so
    # these catch any index that was computed in bytes (crush-ast#632).
    "#über",
    "über/日本語",
    "日本語/ファイル.txt",
    "🎉/x.tar.gz",
    "dir/é",
    "aé",
    "ü.",
    "/über/日本語/..",
    "日本語//./a/../b",
    "/über/🎉.txt",
    "emoji🎉dir/🙂🙂/f.tar.gz",
]

SEGMENTS = ["", ".", "..", "a", "b.c", "d.d", "/"]


def random_path(rng):
    count = rng.choice([1, 1, 2, 2, 3, 3, 4])
    text = "/".join(rng.choice(SEGMENTS) for _ in range(count))
    roll = rng.random()
    if roll < 0.3:
        return "/" + text
    if roll < 0.4:
        return "//" + text
    return text


# --- Divergences from posixpath --------------------------------------------
#
# path-crush differs on purpose in three places, so those cases cannot be
# compared row for row; tests/test_path.crush asserts the intended answers.

CWD_PROBE = None


def cwd_probe():
    """Two existing directories at different depths, to detect relpath cases
    whose answer depends on the process cwd (leading ".." in a relative path,
    or one absolute and one relative argument)."""
    global CWD_PROBE
    if CWD_PROBE is None:
        base = tempfile.mkdtemp(prefix="path-crush-probe-")
        deeper = os.path.join(base, "a", "b")
        os.makedirs(deeper)
        CWD_PROBE = (base, deeper)
    return CWD_PROBE


def relpath_is_cwd_independent(path, start):
    answers = set()
    here = os.getcwd()
    try:
        for directory in cwd_probe():
            os.chdir(directory)
            answers.add(posixpath.relpath(path, start))
    finally:
        os.chdir(here)
    return len(answers) == 1


def divergence(op, args):
    """Return a reason string when this case is a documented difference."""
    p = args[0]
    if op == "normalize":
        if p == "":
            return "normalize of the empty string"
        if p.startswith("//"):
            return "leading run of slashes"
    if op in ("split", "dirname"):
        head = p[: p.rfind("/") + 1]
        if len(head) > 1 and set(head) == {"/"}:
            return "leading run of slashes"
    if op == "components":
        if p.startswith("//"):
            return "leading run of slashes"
    if op == "relative":
        start, path = args
        if start == "" or path == "":
            return "relpath of the empty string"
        if not relpath_is_cwd_independent(path, start):
            return "relpath depends on the cwd"
    return None


def expected(op, args):
    p = args[0]
    if op == "join":
        return posixpath.join(args[0], args[1])
    if op == "normalize":
        return posixpath.normpath(p)
    if op == "dirname":
        return posixpath.dirname(p)
    if op == "basename":
        return posixpath.basename(p)
    if op == "extension":
        return posixpath.splitext(p)[1]
    if op == "stem":
        return posixpath.splitext(p)[0]
    if op == "is_absolute":
        return posixpath.isabs(p)
    if op == "split":
        head, tail = posixpath.split(p)
        return {"dir": head, "base": tail}
    if op == "components":
        return list(PurePosixPath(p).parts)
    if op == "relative":
        return posixpath.relpath(args[1], args[0])
    raise SystemExit("unknown op " + op)


# --- Crush literals --------------------------------------------------------


def crush_string(text):
    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\t", "\\t")
        .replace("\r", "\\r")
    )
    return '"' + escaped + '"'


def crush_literal(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return crush_string(value)
    if isinstance(value, list):
        return "[" + ", ".join(crush_literal(x) for x in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join('"%s": %s' % (k, crush_literal(v)) for k, v in value.items()) + "}"
    raise TypeError("cannot render %r" % (value,))


def main():
    rng = random.Random(SEED)

    paths = list(SEED_PATHS)
    seen = set(paths)
    while len(paths) < len(SEED_PATHS) + 20:
        candidate = random_path(rng)
        if candidate in seen:
            continue
        seen.add(candidate)
        paths.append(candidate)

    pairs = []
    pair_seen = set()
    while len(pairs) < 50:
        pair = (rng.choice(paths), rng.choice(paths))
        if pair in pair_seen:
            continue
        pair_seen.add(pair)
        pairs.append(pair)

    cases = []
    for p in paths:
        for op in UNARY_OPS:
            cases.append((op, [p]))
    for a, b in pairs:
        cases.append(("join", [a, b]))
        cases.append(("relative", [a, b]))

    rows = []
    skipped = {}
    for index, (op, args) in enumerate(cases):
        reason = divergence(op, args)
        if reason is not None:
            skipped[reason] = skipped.get(reason, 0) + 1
            continue
        value = expected(op, args)
        rows.append(
            '    rows.push({"id": "%03d", "op": "%s", "args": %s, "expected": %s})'
            % (index, op, crush_literal(args), crush_literal(value))
        )

    lines = [
        "// Generated by tools/gen_cases.py from Python posixpath - do not edit.",
        "// Each row is one call: op(args) must equal expected. Cases that hit a",
        "// documented difference from posixpath are not here; tests/test_path.crush",
        "// asserts those by hand.",
        "",
        "pub fn count() {",
        "    return %d" % len(rows),
        "}",
        "",
        "pub fn cases() {",
        "    let rows = []",
    ]
    lines.extend(rows)
    lines.append("    return rows")
    lines.append("}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    by_op = {}
    for op, _ in cases:
        by_op[op] = by_op.get(op, 0) + 1
    print("wrote %s" % OUT.relative_to(ROOT))
    print("%d rows (from %d cases)" % (len(rows), len(cases)))
    for op in UNARY_OPS + ["join", "relative"]:
        print("  %-12s %d" % (op, by_op.get(op, 0)))
    for reason in sorted(skipped):
        print("  skipped %-34s %d" % (reason + ":", skipped[reason]))
    print("table size: %d bytes" % OUT.stat().st_size)


if __name__ == "__main__":
    main()
