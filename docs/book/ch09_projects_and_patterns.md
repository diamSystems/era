# Chapter 9 – Projects & Patterns

This final chapter assembles everything into complete applications and highlights patterns you can reuse. Each project demonstrates best practices, directory layouts, and suggestions for extension.

---

## 9.1 CLI Suite – “Pearl Tools”

Structure:

```
projects/pearl_tools/
├── clean.era
├── version.era
├── shared/logger.era
└── shared/argparse.era
```

Concepts used:
- Relative imports (`use ..shared.Logger.`)
- Backstage system calls (`Backstage.system`)
- Records for configuration/state
- Exercise: add subcommands dynamically by scanning `projects/pearl_tools/*.era`

---

## 9.2 HTTP Monitor

Goal: poll an API endpoint and alert when latency spikes.

Key pieces:
- C block embedding `libcurl` or `libhttp-parser`
- Era logic to average response times, store history arrays, and trigger warnings.
- Write results to file via `Backstage.writeFile`.

> Advanced exercise: spawn multiple worker tracks (future concurrency API) or integrate with OS notification systems via C helpers.

---

## 9.3 GUI Demos

Use GTK or Raylib wrappers from Chapter 7.

- **GTK stage**: create windows, buttons, text entry; wire `sing` logs to status bar.
- **Raylib mini-game**: animate sprites, capture keyboard input, and update state each frame.

Pattern: keep the heavy UI loop in C, expose slim Era callbacks/config for clarity.

---

## 9.4 Data Pipelines

Example – CSV summarizer:

```era
use Backstage.

era CsvStats {
    track void(main) -> int {
        if [Backstage argc] < 2 {
            [Backstage sing: "Usage: csvstats <file>"].
            return 1.
        }
        string path = [Backstage argv: 1].
        string data = [Backstage readFile: path].
        // parse lines and compute metrics...
        return 0.
    }
}
```

Extensions:
- Call into C’s `strtok` or `fast_double_parser` for speed.
- Emit JSON via a helper era.

---

## 9.5 Patterns Cheat Sheet

| Pattern                | When to use                                       |
|------------------------|---------------------------------------------------|
| Era-as-namespace       | Group related tracks (Math, Log, Net)             |
| Record + helper tracks | Encapsulate data and operations (Entry)   |
| C wrapper era          | Expose native libraries cleanly                   |
| Config + CLI           | Combine `Backstage.argv` with record-based config |
| Multi-file layering    | Keep shared code under `shared/` or `lib/` dirs   |

---

## 9.6 Capstone Exercises

1. **Self-Hosted Lexer** – Implement the Era lexer in Era, using C only for file I/O.
2. **Task Tracker** – Multi-era project with storage, CLI, and optional GTK front end.
3. **Era Playground** – Build a REPL-like environment that transpiles/transpiler-only executes snippets (`--transpile-only` + piping to `gcc`).

These projects double as contributions to the ecosystem. Open-source them, share with friends, and iterate!
