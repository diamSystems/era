# Language guide

Every complete program in this guide is compiled by `scripts/check_doc_samples.py`, so what you read here matches what the compiler accepts. Things that are *not* supported yet are listed in [known-issues.md](known-issues.md).

## Program structure

A program is a set of `era` blocks. An `era` groups tracks (functions) and structs. Execution starts at the `main` track.

```era
use Backstage.

era Hello {
    track void(main) -> int {
        [Backstage sing: "Hello"].
        return 0.
    }
}
```

`use Backstage.` brings in the standard library. Comments are `// to end of line` or `/* block */`.

## Statements end with `.`

```era
use Backstage.

era Statements {
    track void(main) -> int {
        int x = 5.
        x = x + 1.
        [Backstage sing: "x is %d", x].
        return 0.
    }
}
```

Blocks use braces and need no trailing full stop. Conditions need no parentheses.

## Types

| Type | Notes |
|------|-------|
| `int` | integer |
| `double` | floating point |
| `string` | text; `+` concatenates, `==` and `!=` compare |
| `bool` | `true` / `false` |
| `void` | no value (return types and parameter lists only) |
| `int a[3]` | fixed-size array (any element type) |
| `struct` / `record` | user-defined, see [Structs](#structs-records-and-methods) |

There is no implicit cast syntax. Arithmetic mixes `int` and `double` as in C.

```era
use Backstage.

era Types {
    track void(main) -> int {
        int age = 30.
        double pi = 3.14159.
        string name = "Era".
        bool tall = true.
        string greeting = "Hello, " + name.
        [Backstage sing: "%s, age %d, pi %f, tall %b", greeting, age, pi, tall].
        return 0.
    }
}
```

Format specifiers in `sing` / `log`: `%d` int, `%s` string, `%f` double, `%b` bool, `%%` a percent sign. (`%c` and `%x` are not supported.) String escapes: `\n`, `\t`, `\"`, `\\`. `sing` always ends the line for you.

## Operators

`+ - * / %`, comparisons `== != < <= > >=`, logic `and`, `or`, `not`, unary minus.

```era
use Backstage.

era Operators {
    track void(main) -> int {
        int a = 7.
        [Backstage sing: "%d %d %d %d %d", a + 2, a - 2, a * 2, a / 2, a % 4].
        if a > 3 and not (a == 9) or false {
            [Backstage sing: "logic works"].
        }
        return 0.
    }
}
```

## Control flow

```era
use Backstage.

era Flow {
    track void(main) -> int {
        int n = 5.

        if n > 3 {
            [Backstage sing: "big"].
        } else {
            [Backstage sing: "small"].
        }

        for i in 0..4 {
            if i == 1 { continue. }
            [Backstage sing: "for %d", i].
        }

        int k = 0.
        while true {
            k = k + 1.
            if k > 2 { break. }
        }
        [Backstage sing: "k = %d", k].
        return 0.
    }
}
```

- `for i in a..b` runs for `i = a … b-1` (the end is exclusive). The loop variable is declared for you.
- `else if` is not supported yet; nest an `if` inside `else { }`.
- `try { } catch e { } finally { }` parses and runs the `try` and `finally` blocks, but the language has no way to raise an error yet.

## Arrays

```era
use Backstage.

era Arrays {
    track void(main) -> int {
        int scores[3] = [90, 80, 70].
        scores[1] = 85.

        int i = 0.
        int total = 0.
        while i < 3 {
            total = total + scores[i].
            i = i + 1.
        }
        [Backstage sing: "total = %d", total].
        return 0.
    }
}
```

## Tracks (functions)

A track header lists the **parameters first, then the name in parentheses**:

```era-fragment
track int a, int b(add) -> int { ... }     // add(a, b) -> int
track void(main) -> int { ... }            // main() -> int
track string name(greet) -> void { ... }   // greet(name)
```

Call a track by any of these spellings; they are equivalent:

```era
use Backstage.

era Tracks {
    track int a, int b(add) -> int {
        return a + b.
    }

    track string name(greet) -> void {
        [Backstage sing: "Hello, %s", name].
    }

    track void(hello) -> void {
        [Backstage sing: "hi"].
    }

    track void(main) -> int {
        int x = add(2, 3).
        int y = [add 4, 5].
        [greet "Alice"].
        hello().
        [hello].
        [Backstage sing: "%d %d", x, y].
        return 0.
    }
}
```

Tracks can be recursive and can see each other regardless of order. Global variables declared directly inside an `era` are shared by its tracks.

### Forward declarations

`@declarations` lists signatures up front (`-`), and `+ track` marks the matching implementation:

```era
use Backstage.

@declarations {
    - track void(main) -> int.
}

era Forward {
    + track void(main) -> int {
        [Backstage sing: "implemented"].
        return 0.
    }
}
```

## Structs, records and methods

```era
use Backstage.

era Shapes {
    struct Point {
        int x.
        int y.

        track int nx, int ny(new) -> Point {
            Point p.
            p.x = nx.
            p.y = ny.
            return p.
        }

        track int dx, int dy(move) -> void {
            this.x = this.x + dx.
            this.y = this.y + dy.
        }

        track void(show) -> void {
            [Backstage sing: "(%d, %d)", this.x, this.y].
        }
    }

    record Version {
        string name.
        int major.
    }

    track void(main) -> int {
        Point p = Point(10, 20).
        p.move(5, 5).
        p.show().
        [p show].

        Version v.
        v.name = "Era".
        v.major = 1.
        [Backstage sing: "%s %d", v.name, v.major].
        return 0.
    }
}
```

- A track named `new` inside a struct is its constructor: `Point(10, 20)`.
- Inside methods, `this` is the instance. Call methods with `p.show()` or `[p show]`; with arguments `p.move(1, 2)` or `[p move: 1, 2]`.
- Only one level of member access works: `p.x` and `this.x` are fine; `a.b.c` and `ps[0].x` are not (see known issues).

## Modules

Split a program over several files. Each file contains one or more `era` blocks; call into another era as `EraName.track(...)`.

```era-fragment
// main.era
use Backstage.
use Math.          // finds Math.era next to this file
use ..utils.       // finds ../utils.era relative to this file

era App {
    track void(main) -> int {
        int sum = Math.add(10, 20).
        [Backstage sing: "%d", sum].
        return 0.
    }
}
```

Compile the entry file only: `erac main.era`. Resolution rules:

- `use Name.` searches the entry file's directory for `Name.era` (also trying lower-case, Capitalized and UPPER-case file names).
- `use ..name.` is relative to the importing file: each leading `..` goes up one directory. Further dots descend, so `use ..lib.text.` means `../lib/text.era`.
- Struct types from a module are used by their plain name (`Song s = Library.create(...)`).

## Talking to C

Era compiles to C, and you can drop down to C in two ways.

**Raw C blocks** (best for anything involving C strings or headers). A `c { }` block can sit inside an `era` (top-level C code) or inside a track (a C statement):

```era
use Backstage.

era Native {
    extern track int n(double_it) -> int.

    c {
        int double_it(int n) { return n * 2; }
    }

    track void(main) -> int {
        c {
            printf("calling C\n");
        }
        [Backstage sing: "%d", double_it(21)].
        return 0.
    }
}
```

**`extern track`** declares a C function that exists at link time. Use the exact C signature and avoid redeclaring standard library functions that take `const char*` (they clash with the system headers):

```era
use Backstage.

era Libc {
    extern track double x(sqrt) -> double.

    track void(main) -> int {
        [Backstage sing: "%f", sqrt(144.0)].
        return 0.
    }
}
```

Link additional libraries with `-l` or `--pkg-config` (see [gtk.md](gtk.md)). Complete examples are in `examples/interop/`.

## The standard library

Everything under `[Backstage ...]` is documented in [backstage-api.md](backstage-api.md).
