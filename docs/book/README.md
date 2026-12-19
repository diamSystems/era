# The Era Programming Language Book

This directory contains an in-progress, example-driven guide for new Era programmers. The book is structured as modular chapters, each with:

- **Concept explanations** accompanied by diagrams or code snippets
- **Runnable code samples**, checked against the compiler by `make docs-check`
- **Exercises** with hints and (eventual) reference solutions

## Chapters

| Chapter | Title | Status |
|---------|-------|--------|
| ch01 | Getting Started with Era | ✅ drafted |
| ch02 | Types, Variables, and Expressions | ✅ drafted |
| ch03 | Control Flow & Tracks | ✅ drafted |
| ch04 | Records & Modules | ✅ drafted |
| ch05 | Arrays & Algorithms | ✅ drafted |
| ch06 | Backstage Runtime | ✅ drafted |
| ch07 | C Interop & Native Helpers | ✅ drafted |
| ch08 | Error Handling & Tooling | ✅ drafted |
| ch09 | Projects & Patterns | ✅ drafted |
| ch10 | Collections, Strings & the Daemon Runtime | ✅ drafted |

Additional appendices (spec excerpts, FAQs, glossary) will be added later.

## Building / Validating Examples

Every complete program in the book (a block containing `era Name {`) is compiled by:

```bash
make docs-check
```

Snippets that cannot stand alone are fenced as `era-fragment` and are skipped. Runnable, complete programs live in the repository's [`examples/`](../../examples/README.md) folder.

## Contribution Guidelines

1. Keep markdown prose wrapped at ~100 characters where possible.
2. Place long code examples in fenced blocks annotated with language (`era`, `bash`).
3. Exercises should include difficulty labels and expected outputs.
4. Update this README’s chapter table whenever a section lands.

## Generating the PDF Edition

Requirements:

- [`pandoc`](https://pandoc.org/) with a LaTeX engine that supports XeLaTeX
- The **Liberty Serif** font installed (system name: `Liberty Serif`)

Run:

```bash
./scripts/build_book_pdf.sh
```

The script concatenates all chapters and outputs `build/era_book.pdf`, formatted for A5 paper with Liberty Serif as the body font.
