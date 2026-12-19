> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Changelog

All notable changes to Era will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Function declarations now require `@declarations {}` wrapper
- New bracket function call syntax: `[functionName]` and `[functionName args]`
- Forward declarations use `-` prefix inside declarations block

### Changed
- Updated parser to handle `@declarations {}` blocks
- Modified lexer to recognize `@declarations` keyword
- Function calls can now use bracket syntax alongside traditional syntax

### Deprecated
- Old `-` prefix for top-level forward declarations (use `@declarations {}` instead)

## [1.0.0] - 2026-01-XX

### Added
- Initial release of Era programming language
- Lexer and parser with full syntax support
- Transpiler to C code
- Type checking system
- Garbage collector (mark-and-sweep)
- Multi-file module system
- Structs with fields and methods
- Fixed-size arrays
- Control flow (if/else, while, for)
- Error handling (try/catch/finally)
- Backstage standard library
- Format strings
- String concatenation
- File I/O operations
- User input
- Type conversion functions

### Language Features
- Basic types: int, double, string, bool
- Functions (tracks) with parameters
- Era modules for namespacing
- Period (`.`) as statement terminator
- Swift-inspired syntax and keywords
- Static type checking
- Automatic memory management

[Unreleased]: https://github.com/your-username/erac/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/your-username/erac/releases/tag/v1.0.0
