#!/usr/bin/env python3
"""
Check that every complete Era program in the Markdown docs still compiles.

A "complete program" is a fenced code block containing `era Name {`. Each one is
lexed, parsed, type-checked and transpiled to C. Blocks that `use` another
module (anything but Backstage) are skipped because they need other files.
Blocks opened with ```era-fragment are never checked.

    python3 scripts/check_doc_samples.py docs
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from erac.lexer import Lexer  # noqa: E402
from erac.parser import Parser  # noqa: E402
from erac.transpiler import transpile_to_c  # noqa: E402
from erac.type_checker import type_check  # noqa: E402

FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```", re.S | re.M)
ERA_DECL = re.compile(r"^\s*era\s+\w+\s*\{", re.M)


def main(root: str) -> int:
    checked = failed = 0
    for md in sorted(Path(root).rglob("*.md")):
        if "history" in md.parts:
            continue  # archived notes, not kept in sync
        text = md.read_text(encoding="utf-8")
        for m in FENCE.finditer(text):
            lang, body = m.group(1).strip(), m.group(2)
            if lang not in ("", "era") or not ERA_DECL.search(body):
                continue
            line = text[:m.start()].count("\n") + 2
            try:
                program = Parser(Lexer(body).tokenize()).parse()
                if any(i.module != "Backstage" for i in program.imports):
                    continue
                errors = type_check(program)
                if errors:
                    raise ValueError("type error: " + errors[0])
                transpile_to_c(program)
                checked += 1
            except Exception as exc:  # noqa: BLE001
                checked += 1
                failed += 1
                print(f"FAIL {md}:{line}: {str(exc)[:120]}")
    print(f"{checked} sample(s) checked, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "docs"))
