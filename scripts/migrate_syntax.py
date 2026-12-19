#!/usr/bin/env python3
"""
migrate_syntax.py - convert pre-1.x Era source to the current syntax.

Old syntax                          New syntax
----------------------------------  ------------------------------------------
track add(int a, int b) -> int      track int a, int b(add) -> int
track main(void) -> int             track void(main) -> int
extern track puts(string s) -> int  extern track string s(puts) -> int
sing("x = %d", x)                   [Backstage sing: "x = %d", x]
Backstage.input("name? ")           [Backstage input: "name? "]
Backstage.now()                     [Backstage now]

Works on .era files and on Markdown files (only fenced code blocks and
inline `code` spans are touched; prose is left alone).

Usage:
    migrate_syntax.py PATH [PATH ...]        # rewrite in place
    migrate_syntax.py --check PATH [...]     # report only, exit 1 if changes needed
    migrate_syntax.py --stdout FILE.era      # print result instead of writing
"""

import argparse
import re
import sys
from pathlib import Path

TYPE_WORDS = {"void", "int", "double", "string", "bool", "list"}

# `track name(params)` where `name` is NOT a type keyword. In the new syntax a
# track header looks like `track void(main)` or `track int a, int b(add)`, so
# an identifier directly followed by `(` that is not a type word is old style.
TRACK_RE = re.compile(r"\btrack\s+([A-Za-z_]\w*)\s*\(")

# Names that Backstage provides as bare calls in old code.
BARE_BACKSTAGE = {"sing", "log"}


def _skip_string(src: str, i: int) -> int:
    """src[i] is a quote; return index just past the closing quote."""
    quote = src[i]
    i += 1
    while i < len(src):
        if src[i] == "\\":
            i += 2
            continue
        if src[i] == quote:
            return i + 1
        i += 1
    return i


def _matching_paren(src: str, open_idx: int) -> int:
    """Index of the ')' matching the '(' at open_idx, or -1."""
    depth = 0
    i = open_idx
    while i < len(src):
        c = src[i]
        if c in "\"'":
            i = _skip_string(src, i)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _convert_tracks(src: str) -> str:
    out, pos = [], 0
    for m in TRACK_RE.finditer(src):
        name = m.group(1)
        if name in TYPE_WORDS or m.start() < pos:
            continue
        open_idx = m.end() - 1
        close_idx = _matching_paren(src, open_idx)
        if close_idx == -1:
            continue
        params = src[open_idx + 1:close_idx].strip()
        if params in ("", "void"):
            params = "void"
        out.append(src[pos:m.start()])
        out.append(f"track {params}({name})")
        pos = close_idx + 1
    out.append(src[pos:])
    return "".join(out)


def _message_send(obj: str, method: str, args: str) -> str:
    args = args.strip()
    return f"[{obj} {method}: {args}]" if args else f"[{obj} {method}]"


def _convert_backstage_calls(src: str) -> str:
    # Backstage.method(args)  ->  [Backstage method: args]
    # sing(args) / log(args)  ->  [Backstage sing: args]
    pattern = re.compile(
        r"(?<![\w.\[])(?:(Backstage)\s*\.\s*([A-Za-z_]\w*)|(sing|log))\s*\("
    )
    out, pos = [], 0
    while True:
        m = pattern.search(src, pos)
        if not m:
            break
        open_idx = m.end() - 1
        close_idx = _matching_paren(src, open_idx)
        if close_idx == -1:
            out.append(src[pos:m.end()])
            pos = m.end()
            continue
        method = m.group(2) or m.group(3)
        inner = src[open_idx + 1:close_idx]
        # Convert nested calls inside the arguments first.
        inner = _convert_backstage_calls(inner)
        out.append(src[pos:m.start()])
        out.append(_message_send("Backstage", method, inner))
        pos = close_idx + 1
    out.append(src[pos:])
    return "".join(out)


def convert_era(src: str) -> str:
    """Convert one chunk of Era source text."""
    return _convert_backstage_calls(_convert_tracks(src))


FENCE_RE = re.compile(r"^(```|~~~)([^\n]*)\n(.*?)^\1[ \t]*$", re.S | re.M)
INLINE_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
SKIP_LANGS = {"bash", "sh", "shell", "console", "python", "py", "c", "h", "json",
              "yaml", "yml", "toml", "text", "txt", "make", "diff", "sql"}


def convert_markdown(text: str) -> str:
    def fence(m):
        lang = m.group(2).strip().lower()
        body = m.group(3)
        if lang in SKIP_LANGS:
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}\n{convert_era(body)}{m.group(1)}"

    # Protect fenced blocks, then do inline spans on the remaining prose.
    parts, pos = [], 0
    for m in FENCE_RE.finditer(text):
        prose = text[pos:m.start()]
        parts.append(INLINE_RE.sub(lambda i: "`" + _inline(i.group(1)) + "`", prose))
        parts.append(fence(m))
        pos = m.end()
    parts.append(INLINE_RE.sub(lambda i: "`" + _inline(i.group(1)) + "`", text[pos:]))
    return "".join(parts)


def _inline(code: str) -> str:
    # Only touch spans that clearly are Era code.
    if re.search(r"\btrack\s+\w+\s*\(|\bsing\s*\(|\bBackstage\s*\.\s*\w+\s*\(", code):
        return convert_era(code)
    return code


def convert_file(path: Path):
    old = path.read_text(encoding="utf-8")
    if path.suffix == ".era":
        new = convert_era(old)
    elif path.suffix in (".md", ".markdown"):
        new = convert_markdown(old)
    else:
        return old, old
    return old, new


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Migrate old Era syntax to the current syntax.")
    ap.add_argument("paths", nargs="+", help=".era / .md files or directories")
    ap.add_argument("--check", action="store_true", help="report files that need changes; do not write")
    ap.add_argument("--stdout", action="store_true", help="print converted text instead of writing")
    args = ap.parse_args(argv)

    files = []
    for p in map(Path, args.paths):
        if p.is_dir():
            files += sorted(list(p.rglob("*.era")) + list(p.rglob("*.md")))
        else:
            files.append(p)

    needs = 0
    for f in files:
        old, new = convert_file(f)
        if old == new:
            continue
        needs += 1
        if args.stdout:
            sys.stdout.write(new)
        elif args.check:
            print(f"would change: {f}")
        else:
            f.write_text(new, encoding="utf-8")
            print(f"migrated: {f}")
    if args.check and needs:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
