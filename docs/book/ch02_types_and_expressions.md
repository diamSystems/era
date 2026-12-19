# Chapter 2 – Types, Variables, and Expressions

This chapter dives deeper into Era’s data model. By the end you can declare variables, evaluate expressions, and reason about type checking errors.

---

## 2.1 Primitive Types

| Type    | Description                        | Example literal |
|---------|------------------------------------|-----------------|
| `int`   | 64-bit signed integer               | `42`            |
| `double`| 64-bit IEEE floating point          | `3.14159`       |
| `bool`  | Boolean (`true` / `false`)          | `true`          |
| `string`| UTF-8 heap-managed text             | `"Era"`        |

All literals are compiled directly into C equivalents, with strings managed through Backstage’s allocator.

---

## 2.2 Declaring Variables

Every declaration must specify a type and end with a period.

```era
use Backstage.

era Vars {
    track void(main) -> int {
        int year = 2026.
        double pi = 3.14159.
        bool ready = true.
        string motto = "Ship it.".
        [Backstage sing: "%d %f %b %s", year, pi, ready, motto].
        return 0.
    }
}
```

> **Note**: Era currently uses eager evaluation. Variables must be initialized when declared.

---

## 2.3 Expressions & Operators

| Category        | Operators/Notes                                 |
|-----------------|--------------------------------------------------|
| Arithmetic      | `+ - * / %` (works on `int`/`double`)           |
| Comparisons     | `== != < <= > >=` (strings use safe helpers)    |
| Logical         | `and`, `or`, `not` (short-circuit)              |
| String concat   | `+` automatically widens ints/bools to strings  |

Example:

```era
int a = 10.
int b = 3.
double avg = (a + b) / 2.0.
bool isEqual = (a == b) or (a == 10).
string summary = "Average: " + avg.
```

---

## 2.4 Type Checking Gotchas

- Mixed numeric ops follow C promotion rules (`int` to `double`).
- String comparison uses generated helper `era_string_equals`.
- Assignments must match declared type exactly; the checker will display messages like `Type mismatch: expected 'int', got 'string'`.
- Undefined identifiers are reported with line/column info.

---

## 2.5 Mini Project – Temperature Converter

```era
use Backstage.

era Converter {
    track void(main) -> int {
        [Backstage sing: "Celsius to Fahrenheit"].
        string input = [Backstage input: ""].
        double celsius = [Backstage parseDouble: input].
        double fahrenheit = (celsius * 9.0 / 5.0) + 32.0.
        [Backstage sing: "%f C = %f F", celsius, fahrenheit].
        return 0.
    }
}
```

Exercise ideas:
1. Extend to also compute Kelvin.
2. Reverse the formula (input Fahrenheit, output Celsius).
3. Validate input; if parsing fails, `[Backstage sing: "Invalid number"]`.

---

## 2.6 Practice Exercises

1. **BMI Calculator** – Prompt for mass (kg) and height (m), compute BMI `mass / (height * height)`. Output classification ranges.
2. **Bill Splitter** – Read total and party count; print per-person cost with 2 decimal places.
3. **Boolean Lab** – Ask three yes/no questions, convert to booleans, then evaluate a complex logical expression to decide “Access granted” or “Denied.”

As before, write your own solutions; `examples/basics/` has related programs.
