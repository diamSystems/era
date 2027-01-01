# Era

Era is a small programming language that compiles to C. Its syntax is built around message sends and full-stop-terminated statements, and the long-term goal is writing GTK desktop applications in it.

```era
use Backstage.

era Hello {
    track string name(greet) -> void {
        [Backstage sing: "Hello, %s!", name].
    }

    track void(main) -> int {
        [greet "World"].
        return 0.
    }
}
```

```bash
bin/erac hello.era && ./hello
```

## Quick start

You need Python 3.9+ and a C compiler (`gcc` or `clang`).

```bash
git clone https://github.com/diamSystems/era.git && cd era
bin/erac examples/basics/hello.era       # build without installing
python3 -m pip install -e ".[dev]"       # or install the `erac` command
make test                                # run the test suite
```

## What's in here

| Path | Contents |
|------|----------|
| `erac/` | the compiler (lexer, parser, type checker, C transpiler) and the C runtime |
| `examples/` | runnable programs, from `basics/` to a multi-file app and GTK demos |
| `docs/` | getting started, language guide, Backstage API, GTK, architecture, book |
| `tests/` | unit tests plus end-to-end builds of every example |
| `scripts/` | syntax migration tool, doc checker, installers |

## Documentation

Start with [docs/getting-started.md](docs/getting-started.md), then [docs/language-guide.md](docs/language-guide.md). Everything is indexed in [docs/README.md](docs/README.md). Limitations are listed honestly in [docs/known-issues.md](docs/known-issues.md).

## Status

The compiler is a working prototype: the language is complete enough for small programs, multi-file projects and C interop, and GTK 3 windows can be created through `extern` declarations. Interactive GTK apps need function pointers first; see [docs/roadmap.md](docs/roadmap.md).

## License

MIT, see [LICENSE](LICENSE).
