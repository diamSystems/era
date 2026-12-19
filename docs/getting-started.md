# Getting started

## Requirements

- Python 3.9 or newer
- A C compiler (`gcc` or `clang`; on macOS run `xcode-select --install`)
- For GTK apps only: GTK 3 and `pkg-config` (`brew install gtk+3 pkg-config` on macOS, `apt install libgtk-3-dev` on Debian/Ubuntu)

## Run from a checkout

No installation is needed:

```bash
bin/erac examples/basics/hello.era
./examples/basics/hello
```

## Install

```bash
python3 -m pip install -e ".[dev]"   # editable install, adds the `erac` command
erac --version
```

FreeBSD users can use `scripts/install-freebsd.sh` (see [install-freebsd.md](install-freebsd.md)).

## Your first program

Save as `hello.era`:

```era
use Backstage.

era Hello {
    track void(main) -> int {
        [Backstage sing: "Hello, World!"].
        return 0.
    }
}
```

Build and run it:

```bash
erac hello.era        # writes the executable ./hello
./hello
```

Three things to notice straight away:

- Statements end with a full stop (`.`), not a semicolon.
- `track void(main) -> int` declares a function called `main` that takes no arguments and returns `int`.
- `[Backstage sing: "..."]` is a message send to the Backstage standard library. `sing` prints a line.

## The `erac` command

```
erac FILE.era [options]

  -o, --output NAME        name of the executable (default: the file name without .era)
  -t, --transpile-only     only write FILE.c, do not run the C compiler
      --keep-c             keep the generated FILE.c after a successful build
      --cc COMPILER        C compiler to use (default: gcc)
  -l LIB                   link an extra library, repeatable (-l sqlite3)
      --pkg-config PKG     add the pkg-config flags for PKG, repeatable
  -v, --verbose            show every stage of the pipeline
      --version
```

Typical uses:

```bash
erac app.era -o app                          # choose the output name
erac app.era --cc clang                      # use clang
erac app.era --transpile-only                # inspect the generated C
erac window.era --pkg-config gtk+-3.0        # GTK 3 app (see gtk.md)
```

The compiler writes `FILE.c` next to your source while building and removes it afterwards unless you pass `--keep-c` or `--transpile-only`.

## A multi-file project

If your entry file contains `use Something.` for anything other than `Backstage`, `erac` looks for `Something.era` next to the entry file and compiles it in. See [language-guide.md](language-guide.md#modules) and `examples/multifile/` and `examples/apps/grade_tracker/`.

## Where next

- [language-guide.md](language-guide.md): the whole language on one page
- [backstage-api.md](backstage-api.md): the standard library
- `examples/`: runnable programs, ordered from simple to advanced
- [book/](book/README.md): a longer, chapter-by-chapter tutorial
- [gtk.md](gtk.md): building GTK apps
