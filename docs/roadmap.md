# Roadmap

The goal is to write real GTK applications in Era. This is the order that gets there, based on what blocks it today (details in [known-issues.md](known-issues.md)).

1. **Chained member access** (`a.b.c`, `a.b.method()`, `ps[0].x`). Needed for any non-trivial widget tree; touches the parser, type checker and transpiler.
2. **Function pointers or closures**, so Era code can be a GTK signal handler or the application's `activate` callback. This is the main blocker for interactive GTK apps.
3. **Array parameters** that generate valid C, and a proper `list[T]`.
4. **`let` type inference** (currently crashes) and **`else if`**.
5. **Stage**: turn `examples/gtk/Stage.era` into an importable library (windows, boxes, buttons, labels, entries, signals) once 1 and 2 land.
6. **Error handling**: a way to raise errors, so `try`/`catch` does something.

Older, longer planning notes are kept in [history/](history/).
