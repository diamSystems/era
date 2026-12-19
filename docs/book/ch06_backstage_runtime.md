# Chapter 6 – Backstage Runtime

Backstage is Era’s standard library. It wraps essential C helpers (I/O, strings, system access) so typical applications stay concise. This chapter catalogs the most-used APIs with runnable examples.

---

## 6.1 Overview

Import Backstage at the top of almost every file:

```era
use Backstage.
```

Key categories:
- **Console I/O**: `sing`, `input`
- **Strings & numbers**: `parseInt`, `parseDouble`, `toString`
- **Files**: `readFile`, `writeFile`
- **System info**: `argc`, `argv`, `system`, `now`

---

## 6.2 Console I/O

### Printing

```era
[Backstage sing: "Hello %s #%d", name, counter].
```

- `%s`, `%d`, `%f`, `%b` map to string/int/double/bool.
- Backstage ensures strings are GC-managed.

### Reading

```era
[Backstage sing: "Enter value:"].
string line = [Backstage input: ""].
```

`input` blocks until newline and strips it.

---

## 6.3 Files

```era
string contents = [Backstage readFile: "notes.txt"].
[Backstage writeFile: "out.txt", "Era forever!\n"].
```

Errors currently surface as process exits with messages; wrapping them in `try/catch` is future work.

Mini example – copy file:

```era
use Backstage.

era Copier {
    track void(main) -> int {
        if [Backstage argc] < 3 {
            [Backstage sing: "Usage: copier <src> <dst>"].
            return 1.
        }
        string src = [Backstage argv: 1].
        string dst = [Backstage argv: 2].
        string data = [Backstage readFile: src].
        [Backstage writeFile: dst, data].
        [Backstage sing: "Copied %s -> %s", src, dst].
        return 0.
    }
}
```

---

## 6.4 System & Environment

| Function               | Purpose                                   |
|------------------------|-------------------------------------------|
| `[Backstage argc]`     | Number of CLI arguments                   |
| `[Backstage argv: i]`    | Returns `i`th argument                    |
| `[Backstage system: cmd]`| Executes shell command                    |
| `[Backstage now]`      | Current date and time as a string         |

Example – argument probe:

```era
use Backstage.

era Args {
    track void(main) -> int {
        int n = [Backstage argc].
        [Backstage sing: "%d argument(s)", n].
        [Backstage sing: "program: %s", [Backstage argv: 0]].
        return 0.
    }
}
```

---

## 6.5 Utility Helpers

- `[Backstage parseInt: string]`
- `[Backstage parseDouble: string]`
- `[Backstage sqrt: x]`, `[Backstage pow: base, exp]`, `[Backstage abs: n]`
- `[Backstage random: min, max]` returns an integer from `min` to `max` inclusive. The generator is **not seeded**, so every run gives the same sequence; seed it with `srand(...)` in a `c { }` block, as below.

```era
use Backstage.

era Randomizer {
    track void(main) -> int {
        c {
            srand(time(NULL));
        }
        int value = [Backstage random: 0, 99].
        [Backstage sing: "Random: %d", value].
        return 0.
    }
}
```

---

## 6.6 Exercises

1. **Cat Clone** – Recreate `cat` with `Backstage.readFile` + `sing`, handling multiple input files.
2. **Log Filter** – Use `Backstage.argv` to accept a substring, then print only lines containing it from stdin (hint: read via C block using `fgets`).
3. **Reminder CLI** – Accept a task description and seconds delay; call `[Backstage system: "sleep ..."]` then print the reminder.

Related programs are in `examples/backstage/`.
