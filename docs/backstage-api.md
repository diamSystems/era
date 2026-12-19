# Backstage: the standard library

Backstage is Era's built-in runtime library. You use it with `use Backstage.` and call it with message-send syntax:

```era-fragment
[Backstage name]                 // no arguments
[Backstage name: arg]            // one argument
[Backstage name: arg1, arg2]     // several arguments
```

A call is an expression, so it can be nested: `[Backstage sing: "%d", [Backstage length: s]]`. The compiler type-checks every call against the table below.

## Output

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage sing: format, args...]` | void | printf-style output followed by a newline |
| `[Backstage log: format, args...]` | void | like `sing`, prefixed with a timestamp |

Format specifiers: `%d` int, `%s` string, `%f` double, `%b` bool (prints `true`/`false`), `%%`. Escapes `\n \t \" \\` work in string literals.

## Input and conversion

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage input: prompt]` | string | print the prompt, read a line (use `""` for no prompt) |
| `[Backstage parseInt: s]` | int | string to int |
| `[Backstage parseDouble: s]` | double | string to double |

## Strings

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage length: s]` | int | number of characters |
| `[Backstage substring: s, start, end]` | string | characters from `start` up to (not including) `end` |
| `[Backstage toUpper: s]` / `[Backstage toLower: s]` | string | change case |
| `[Backstage contains: s, needle]` | bool | substring test |
| `[Backstage split: s, delimiter, index]` | string | the `index`-th piece (from 0) of `s` split on `delimiter` |

## Math

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage sqrt: x]` | double | square root |
| `[Backstage pow: base, exponent]` | double | power |
| `[Backstage abs: n]` | int | absolute value |
| `[Backstage random: min, max]` | int | random integer between `min` and `max` |

## Files, time and the system

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage readFile: path]` | string | whole file as a string |
| `[Backstage writeFile: path, text]` | void | write (overwrite) a file |
| `[Backstage now]` | string | current date and time |
| `[Backstage argc]` | int | number of command-line arguments |
| `[Backstage argv: i]` | string | the `i`-th command-line argument |
| `[Backstage system: command]` | int | run a shell command, returns its exit status |

## Memory

Strings are managed by a built-in garbage collector, so you never free anything.

| Call | Returns | Description |
|------|---------|-------------|
| `[Backstage gc_collect]` | void | run a collection now |
| `[Backstage gc_stats]` | void | print allocation statistics |

## Example

```era
use Backstage.

era Demo {
    track void(main) -> int {
        string s = "Hello Era".
        [Backstage sing: "%s has %d characters", s, [Backstage length: s]].
        [Backstage sing: "%s / %s", [Backstage toUpper: s], [Backstage toLower: s]].
        [Backstage sing: "sqrt(16) = %f", [Backstage sqrt: 16.0]].
        return 0.
    }
}
```

## Adding a function

A Backstage function lives in three places; add it to all of them:

1. `erac/runtime/backstage.c` and `backstage.h`: the C implementation (`era_<name>`).
2. `erac/transpiler.py`: map the Era name to the C function.
3. `erac/type_checker.py`: add its signature to the `backstage_funcs` table in `check_backstage_call`.

Then add a case to `tests/test_backstage.py`.
