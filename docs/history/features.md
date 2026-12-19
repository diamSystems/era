> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era Compiler Feature Overview

This document summarizes the major capabilities currently implemented in the Era compiler (`erac`) and its accompanying runtime.

## Language Support

### Core Syntax
- Period (`.`) required at the end of every statement
- Single-line (`//`) and multi-line (`/* ... */`) comments
- Case-sensitive, Swift-inspired keywords (`era`, `track`, `sing`, etc.)
- Module declarations via `era ModuleName { ... }`
- `use Backstage.` import for the standard library

### Types & Literals
- Primitive types: `int`, `double`, `string`, `bool`
- Literal forms for all primitives (e.g., `42`, `3.14`, `"hi"`, `true`)
- Array literals and indexing
- Struct declarations with fields, constructors, and methods

### Variables & Expressions
- Explicitly typed declarations (`int count = 0.`)
- Assignment and mutation
- Arithmetic operators `+ - * / %`
- Comparison operators `== != < <= > >=` (string-safe equality via `era_string_equals`)
- Logical operators `and`, `or`, `not`
- String concatenation with automatic conversion on mixed `+`

### Control Flow
- `if` / nested `if` blocks without parentheses
- `while` and range-based `for`
- `break` / `continue`
- Exception scaffolding (`try` / `catch` / `finally`)

### Functions (Tracks) & Modules
- `track params(name) -> returnType { ... }`
- `void` parameter lists and return types
- Namespacing by era (module) name during C generation
- Extern declarations to call into native libraries

## Compiler Pipeline

1. **Lexer** – converts source to tokens, tracks line/column info
2. **Parser** – produces an AST covering eras, tracks, statements, expressions
3. **Type Checker** – enforces static typing, struct methods, Backstage signatures
4. **Transpiler** – emits clean, namespaced C99 code
5. **Driver (`erac_cli`)** – orchestrates the pipeline, handles CLI flags, invokes the C compiler

### CLI Flags
- `-o/--output` – choose executable name
- `-t/--transpile-only` – stop after generating `.c`
- `--cc` – pick an alternate C compiler (default `gcc`)
- `-v/--verbose` – print each stage
- `--keep-c` – preserve intermediate C file
- `--version` – display compiler version

## Runtime: Backstage Library

- **String management** – GC-backed allocation helpers, concatenation, boolean formatting
- **I/O** – `[Backstage sing]` printf-style output, `[Backstage input]` interactive input
- **File System** – `readFile`, `writeFile`
- **System Info** – `now`, `system`, `argc`, `argv`
- **GC hooks** – optional stats / collect
- **Interop helpers** – conversions (`parseInt`, `parseDouble`, `era_to_string`)

## Multi-File & Modules
- Analyzer detects non-Backstage imports and resolves them via `MultiFileCompiler`
- Namespaces prevent symbol collisions between eras

## Packaging & Distribution
- `pyproject.toml` + `MANIFEST.in` enable installation through `pip install erac`
- `erac` CLI becomes globally available via console-script entry point
- Examples and docs ship inside the wheel for reference

## Testing Resources
- `examples/` directory contains end-to-end demos (hello world, loops, GTK stage demos, etc.)
- Builds native executables by linking generated C with `compiler/backstage.c` and `compiler/gc.c`
- Multi-file projects can import modules with relative paths (`use ..shared.Logger.`)

## Known Limitations / Future Work
- No self-hosting yet (compiler implemented in Python)
- Collections beyond basic arrays are limited
- No package manager or standard library beyond Backstage
- Debugger/REPL not yet implemented

This feature snapshot reflects the repository as of December 2025. For roadmap details see `docs/ROADMAP.md` and `docs/TODO.md`.
