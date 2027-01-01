# Examples

Every program here is built, and where it makes sense run, by `tests/test_examples.py`.

Build one from the repository root:

```bash
bin/erac examples/basics/hello.era -o /tmp/hello && /tmp/hello
```

Build them all into `build/examples/`: `make examples`.

| Folder | Programs |
|--------|----------|
| `tour.era` | a quick tour of the whole language |
| `basics/` | hello, variables and input, conditionals, loops, recursion, arrays, format strings, type checking, forward declarations, `+ track` |
| `structs/` | structs, records, methods, constructors |
| `backstage/` | logging, command-line arguments |
| `memory/` | garbage collector statistics and stress tests |
| `interop/` | embedding C with `c { }`, calling libc through `extern track` |
| `multifile/` | a project split over several files (`erac multifile/src/main.era`) |
| `apps/grade_tracker/` | a complete multi-file application |
| `apps/ted.era` | a terminal text editor — buffer/terminal in `c {}`, keys and cursor in Era |
| `apps/ted_era/` | a larger port of `ted` (engine in `c { }`, command layer in Era); see the note below |
| `gtk/` | GTK 3 demos and the beginnings of the Stage library; need `--pkg-config gtk+-3.0` (see [../docs/gtk.md](../docs/gtk.md)) |

Some programs read from standard input (`basics/input.era`, `basics/variables_and_input.era`, `basics/type_checking.era`).

> **`apps/ted_era/` is a work in progress.** It compiles and runs, but a runtime
> crash in the string-buffer helpers (`s_setn`/`s_reserve`) is still being
> debugged — treat it as a porting exercise, not a shipped editor.
