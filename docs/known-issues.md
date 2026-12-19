# Known issues and limitations

Verified against the current compiler. Each item says what happens and the workaround, if any.

## Language

| Limitation | What happens | Workaround |
|------------|--------------|------------|
| `let x = 5.` | the compiler crashes (type inference is not implemented) | declare the type: `int x = 5.` |
| `list[T]` | parses as a type but cannot be used in statements | use fixed-size arrays |
| `else if` | syntax error | nest an `if` inside `else { }` |
| Casts such as `(double) x` | syntax error | assign to a `double` variable first |
| Comparing `int` with `double` (`n > x * 1.5`) | type error | copy the int into a `double` variable first |
| Width/precision and `%c` / `%x` in format strings | printed literally | use `%d` / `%s` |
| Array parameters (`track int[3] xs(f)`) | generates C that does not compile | use a global array, or a `c { }` block |
| Chained access `a.b.c`, `a.b.method()` | not supported by the parser/transpiler | copy the inner value into a local variable first |
| Arrays of structs (`ps[0].x`) | not supported | use separate variables, or arrays of primitives |
| Static call to a constructor across modules (`App.new(...)`) | fails type checking | use the constructor form `App(...)`, or a `createApp`-style track as `Stage.era` does |
| `try` / `catch` | `try` and `finally` blocks run, but nothing can raise an error | none needed yet |
| Function pointers / callbacks | no such type | write callbacks in a `c { }` block (matters for GTK, see [gtk.md](gtk.md)) |

## Runtime

`[Backstage random: min, max]` is never seeded, so each run produces the same numbers. Seed it yourself with `srand(time(NULL));` inside a `c { }` block (see book chapter 6).

## C interop

Declaring a libc function that takes `const char*` (`puts`, `strlen`, `printf`, ...) with `extern track` fails to compile, because Era's `string` is `char*` and clashes with the system header. Use `c { }` blocks for those, or `extern track` for functions whose signatures match exactly (`abs`, `sqrt`, `pow`; see `examples/interop/`).

## Tooling

- `scripts/install-freebsd.sh` was ported to the new layout but has **not** been run on FreeBSD since the restructure.
- `docs/history/` contains old planning notes that were written before the syntax change. Their code samples are not checked and may not compile.
