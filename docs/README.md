# Documentation

## Start here

| Doc | What it covers |
|-----|----------------|
| [getting-started.md](getting-started.md) | install, first program, the `erac` command |
| [language-guide.md](language-guide.md) | the whole language on one page |
| [backstage-api.md](backstage-api.md) | the standard library |
| [book/](book/README.md) | a longer chapter-by-chapter tutorial |

## Reference

| Doc | What it covers |
|-----|----------------|
| [structs.md](structs.md) | structs, records, methods, constructors |
| [format-strings.md](format-strings.md) | `%d %s %f %b` and friends |
| [type-checking.md](type-checking.md) | what the type checker verifies |
| [memory-management.md](memory-management.md), [gc-implementation.md](gc-implementation.md) | the garbage collector |
| [gtk.md](gtk.md) | building GTK 3 apps, Stage, what is still missing |
| [known-issues.md](known-issues.md) | limitations, with workarounds |

## Working on the compiler

| Doc | What it covers |
|-----|----------------|
| [architecture.md](architecture.md) | pipeline, file map, how to add a feature |
| [roadmap.md](roadmap.md) | what to build next, in order |
| [migrating-old-syntax.md](migrating-old-syntax.md) | converting pre-1.0 code |
| [install-freebsd.md](install-freebsd.md) | FreeBSD installation |
| [history/](history/) | archived planning notes (not kept up to date) |

## Are the code samples real?

Yes: `make docs-check` compiles every complete program in these docs (everything except `history/`). Fragments that cannot stand alone are fenced as `era-fragment` and are not checked.
