# Changelog

## 1.0.0

Repository reorganisation and a round of fixes on top of the new-syntax compiler.

### Layout
- `compiler/` is now the `erac` Python package; the CLI is `erac/cli.py` and the C runtime lives in `erac/runtime/`.
- Examples are grouped by topic (`basics/`, `structs/`, `backstage/`, `memory/`, `interop/`, `multifile/`, `gtk/`, `apps/`); duplicates and prebuilt binaries were removed.
- Documentation rewritten around the current syntax; old planning notes moved to `docs/history/`.
- Added `scripts/migrate_syntax.py` (old to new syntax) and `scripts/check_doc_samples.py` (compile every program in the docs).

### Added
- `erac -l LIB` and `erac --pkg-config PKG` to link libraries, which makes GTK programs buildable.
- `tests/test_examples.py`: builds and runs every example (GTK ones under `xvfb-run` when available).
- Tests for the Backstage library and string escapes.

### Fixed
- `[a, b]` array literals starting with a variable were a parse error.
- The type checker rejected `sqrt`, `pow`, `abs`, `random`, `length`, `substring`, `toUpper`, `toLower`, `split` and `contains`, although the runtime implements them.
- `[Backstage split: ...]` crashed (`free()` on garbage-collected memory).
- `\n`, `\r` and `\t` in string literals produced invalid C.
- The `gtk/02_stage_module` example crashed because it never called `gtk_init`.
