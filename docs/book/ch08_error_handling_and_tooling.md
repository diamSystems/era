# Chapter 8 – Error Handling & Tooling

Even with a concise language, programs fail. Era currently offers basic compile-time diagnostics and a lightweight `try/catch/finally` syntax for runtime issues. Tooling such as formatters and linters is still evolving, but you can assemble a productive workflow today.

---

## 8.1 Compiler Diagnostics

`erac` reports error counts with line/column references. Typical messages:

```
Type checking failed with 1 error(s):
  • Undefined variable: 'count'
```

Tips:
- Read the first error first; later ones can be side effects.
- Use `--keep-c` to inspect generated C when debugging transpilation.
- `-v` prints each pipeline stage for deep dives.

---

## 8.2 Runtime Error Handling

Syntax:

```era
try {
    // risky code
} catch (string message) {
    [Backstage sing: "Error: %s", message].
} finally {
    [Backstage sing: "Done"].
}
```

- `catch` parameter currently receives a string description.
- Exceptions can be thrown via Backstage helpers or your own C code calling `era_throw` (future feature).

Example – safe division:

```era
use Backstage.

era SafeMath {
    track double a, double b(divide) -> double {
        if b == 0.0 {
            [Backstage sing: "Cannot divide by zero"].
            return 0.0.
        }
        return a / b.
    }
}
```

Because Era lacks `throw`, we often guard manually as above.

---

## 8.3 Logging & Debugging

- Use `sing` liberally during development.
- Wrap reusable logging helpers in a `Log` era (info/warn/error tracks).
- Drop into C for advanced logging (e.g., syslog or platform-specific sinks).

---

## 8.4 Tooling Pipeline

### Formatters / Linters

Currently manual. Suggested approach:
1. Use an editor with Era-specific snippets (VS Code extension WIP).
2. Run `scripts/lint.sh` (placeholder) to check formatting conventions (line length, indentation).
3. Add `pre-commit` hooks invoking `erac --transpile-only` to catch syntax errors before committing.

### Example Script

This repository already ships a checker for Markdown docs, and `make test` builds every example:

```bash
python3 scripts/check_doc_samples.py docs   # compile every complete program in the docs
make examples                               # build every example
```

---

## 8.5 Profiling & Performance

1. Use `--cc "gcc -pg"` to enable gprof instrumentation.
2. Embed timers via `[Backstage now]` or custom C helpers (see Chapter 7).
3. Optimize hotspots by moving inner loops into C blocks and exposing lean Era wrappers.

---

## 8.6 Exercises

1. **Guarded Calculator** – Wrap all user input in `try` blocks, prompt again on failure.
2. **Logger Module** – Implement `Log.info`, `Log.warn`, `Log.error` tracks with timestamped output.
3. **Build Script** – Write a shell or Era-based build orchestrator that compiles multiple targets sequentially and stops on failure.
