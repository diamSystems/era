# Chapter 1 – Getting Started with Era

> “Every journey in Era ends with a period.”

This chapter walks you from zero to your first working program. By the end you will:

1. Install the toolchain and run the `erac` CLI.
2. Understand the structure of an Era source file (eras, tracks, statements).
3. Write, build, and execute a multi-line program with user input.
4. Practice through short exercises with expected outputs.

---

## 1.1 Installing the Compiler

Era ships as a Python package that bundles the compiler, runtime (`Backstage`), and examples.

```bash
python3 -m pip install --upgrade erac
# For local development inside this repo:
pip install -e .
```

The installer adds the `erac` entry point to your PATH. Verify with:

```bash
$ erac --version
Era Compiler 1.0.0 (Dec 2025)
```

> **Tip**: When editing the compiler locally, re-run `pip install -e .` so the CLI picks up your changes.

---

## 1.2 Hello Era

Create `hello.era`:

```era
use Backstage.

era Hello {
    track void(main) -> int {
        [Backstage sing: "Hello, Era!"].
        return 0.
    }
}
```

Compile and run:

```bash
$ erac hello.era -o hello
$ ./hello
Hello, Era!
```

### Anatomy
- `use Backstage.` – imports the standard library.
- `era Hello { ... }` – declares a module/namespace.
- `track void(main) -> int` – entry point returning `int` (process status).
- Every statement ends with a period `.`

---

## 1.3 A Slightly Bigger Program

Read user input and echo it back:

```era
use Backstage.

era Echo {
    track void(main) -> int {
        [Backstage sing: "What is your name?"].
        string name = [Backstage input: ""].
        [Backstage sing: "Nice to meet you, %s!", name].
        return 0.
    }
}
```

Output:

```
What is your name?
Zohaib
Nice to meet you, Zohaib!
```

Key takeaways:
- Strings use double quotes.
- `[Backstage input: ""]` reads a full line.
- `sing` accepts C-style format placeholders (`%s`, `%d`, `%b`).

---

## 1.4 Exercises

1. **Warm-Up** – Print today’s date on one line and a motivational quote on the next.
2. **Greeter** – Ask for first and last name separately, then `[Backstage sing: "Hello, <first> <last>!"]`.
3. **Echo+** – Prompt for a favorite number, convert to `int`, and double it before printing.

> _Compare your solutions with the programs in `examples/basics/`._

---

## 1.5 Next Steps

Continue to Chapter 2 to explore types, expressions, and variables in depth. Every complete program in the book is compiled by `make docs-check`, so the samples stay in step with the compiler.
