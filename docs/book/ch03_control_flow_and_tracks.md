# Chapter 3 – Control Flow & Tracks

Era favors readable, indentation-driven blocks with explicit periods. This chapter covers conditionals, loops, and composing your own tracks (functions).

---

## 3.1 `if` Statements

Syntax:

```era
if condition {
    // true branch
} else {
    // false branch
}
```

- Parentheses are optional; conditions use standard comparison/logical operators.
- Nested `if` blocks are indented for readability.

Example – grading rubric:

```era
use Backstage.

era Grades {
    track double score(letter) -> string {
        if score >= 90 {
            return "A".
        } else {
            if score >= 80 {
                return "B".
            } else {
                if score >= 70 {
                    return "C".
                } else {
                    return "F".
                }
            }
        }
    }
}
```

> **Tip**: Era currently requires explicit `else` nesting; ternary expressions are a future enhancement.

---

## 3.2 Loops

### `while`

```era
int i = 0.
while i < 5 {
    [Backstage sing: "%d", i].
    i = i + 1.
}
```

### Range-based `for`

```era
for j in 0..5 {
    [Backstage sing: "j=%d", j].
}
```

- Ranges are inclusive-exclusive (`0..5` yields 0–4).
- Loop variables are scoped within the loop.

### `break` / `continue`

```era
for n in 1..10 {
    if n % 2 == 0 {
        continue.
    }
    if n > 7 {
        break.
    }
    [Backstage sing: "odd=%d", n].
}
```

---

## 3.3 Tracks (Functions)

Tracks encapsulate reusable logic and map directly to C functions.

```era
use Backstage.

era MathOps {
    track int a, int b(add) -> int {
        return a + b.
    }

    track void(main) -> int {
        int result = add(40, 2).
        [Backstage sing: "Result = %d", result].
        return 0.
    }
}
```

Guidelines:
- Parameter lists require explicit types.
- Return type appears after `->`; use `void` for side-effect-only tracks.
- Call other eras with `EraName.trackName()`.

---

## 3.4 Mini Project – Guessing Game

```era
use Backstage.

era Guess {
    extern track int max(rand_int) -> int.

    c {
        #include <stdlib.h>
        int rand_int(int max) {
            return rand() % max;
        }
    }

    track void(main) -> int {
        [Backstage sing: "Guess a number between 0 and 9"].
        int secret = rand_int(10).
        int attempts = 0.
        while true {
            string line = [Backstage input: ""].
            int guess = [Backstage parseInt: line].
            attempts = attempts + 1.
            if guess == secret {
                [Backstage sing: "Correct in %d tries!", attempts].
                break.
            } else {
                [Backstage sing: "Nope, try again."].
            }
        }
        return 0.
    }
}
```

Highlights:
- Combines loops, conditionals, and external helpers.
- Demonstrates infinite `while true` with explicit `break`.

---

## 3.5 Exercises

1. **Multiplication Table** – Print a 10×10 grid using nested loops.
2. **Password Prompt** – Keep asking until the user types a secret phrase; allow three attempts, then exit with error.
3. **Menu Router** – Display options (1–3) and use `if/else` to invoke helper tracks (e.g., `showHelp`, `showAbout`).

Related programs are in `examples/basics/`.
