# Migrating from the old syntax

Earlier versions of Era used C-like function and call syntax. If you have old code (or an old checkout), convert it with the migration tool:

```bash
python3 scripts/migrate_syntax.py path/to/old_code/    # rewrites .era and .md files in place
python3 scripts/migrate_syntax.py --check src/         # list files that still need changes
python3 scripts/migrate_syntax.py --stdout old.era     # preview without writing
```

| Old | New |
|-----|-----|
| `track add(int a, int b) -> int` | `track int a, int b(add) -> int` |
| `track main(void) -> int` | `track void(main) -> int` |
| `track new(int x) -> Point` (in a struct) | `track int x(new) -> Point` |
| `extern track puts(string s) -> int` | `extern track string s(puts) -> int` |
| `sing("x = %d", x)` | `[Backstage sing: "x = %d", x]` |
| `Backstage.input("name? ")` | `[Backstage input: "name? "]` |
| `Backstage.now()` | `[Backstage now]` |

Calling your own tracks is unchanged: `add(1, 2)` still works, and `[add 1, 2]` is the new equivalent.

In Markdown files the tool only touches fenced code blocks and inline `code`, never prose. Always review and build the result: the tool changes syntax, not behaviour, and cannot know about code that relied on features that no longer exist.
