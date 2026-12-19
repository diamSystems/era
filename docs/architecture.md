# Architecture

`erac` is a small source-to-source compiler: Era in, C out, then your system C compiler does the rest.

```
source.era
   │  lexer.py          characters  → tokens
   │  parser.py         tokens      → AST
   │  module_system.py  `use X.` files are loaded and merged into one AST
   │  type_checker.py   semantic checks (types, undefined names, arity)
   │  transpiler.py     AST         → C source
   ▼
source.c  ── gcc/clang + runtime/backstage.c + runtime/gc.c ──►  executable
```

| Path | Role |
|------|------|
| `erac/cli.py` | command line driver; runs the stages and invokes the C compiler |
| `erac/lexer.py` | tokenizer, including every keyword |
| `erac/parser.py` | recursive-descent parser producing the AST dataclasses |
| `erac/module_system.py` | multi-file resolution (see the language guide, "Modules") |
| `erac/type_checker.py` | type checking, including the Backstage signature table |
| `erac/transpiler.py` | C code generation |
| `erac/runtime/` | C runtime linked into every program: Backstage (`backstage.c/h`) and the garbage collector (`gc.c/h`) |
| `tests/` | unit tests per stage, plus end-to-end tests that build and run every example |
| `scripts/` | `migrate_syntax.py`, `check_doc_samples.py`, `build_examples.py`, installers |

## Common changes

**New keyword or statement:** add the token in `lexer.py`, an AST node and parse method in `parser.py`, a check in `type_checker.py`, and code generation in `transpiler.py`.

**New Backstage function:** see [backstage-api.md](backstage-api.md#adding-a-function).

**New example:** put it under `examples/`. `tests/test_examples.py` builds every `.era` file there automatically; add an entry to `RUN_CHECKS` to also assert on its output, or to `MODULE_ONLY` if it has no `main`.

## Running the checks

```bash
make test          # unit tests + every example built and run
make docs-check    # every complete program in docs/ must compile
```
