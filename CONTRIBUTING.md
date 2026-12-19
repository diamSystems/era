# Contributing to Era

Thank you for your interest in contributing to Era! This document provides guidelines for contributing to the Era programming language.

## Getting Started

### Prerequisites

- Python 3.9 or higher
- GCC or Clang (for compiling generated C code)
- Git

### Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/your-username/erac.git
   cd erac
   ```

3. Install the compiler (optional, for development):
   ```bash
   pip install -e .
   ```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_lexer.py

# Run with coverage
pytest --cov=erac
```

## Development Workflow

1. Create a new branch for your feature:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes and add tests
3. Run tests to ensure everything passes
4. Commit your changes with a clear message
5. Push to your fork and submit a pull request

## Code Style

- Follow PEP 8 for Python code
- Use descriptive variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small

## Project Structure

```
erac/
├── erac/              # Compiler package (+ erac/runtime for the C runtime)
│   ├── lexer.py      # Tokenizer
│   ├── parser.py     # Parser and AST
│   ├── transpiler.py # C code generator
│   └── type_checker.py # Type checking
├── examples/         # Example Era programs (built by the tests)
├── docs/            # Documentation
├── scripts/         # migrate_syntax.py, check_doc_samples.py, installers
└── tests/           # Test suite
```

## Testing

All contributions must include tests:

- **Unit tests**: Test individual functions/classes
- **Integration tests**: Test the full compiler pipeline
- **Regression tests**: Ensure language features work correctly

Run everything with `make test`; check the documentation samples with `make docs-check`.

## Documentation

Update documentation for any changes:
- Update docs/language-guide.md for language syntax changes (its code samples are compiled by `make docs-check`)
- Add examples to examples/ for new features
- Update relevant docs in docs/

## Pull Request Guidelines

- Describe what your PR does
- Link to related issues
- Add tests for new functionality
- Update documentation
- Ensure all tests pass

## Reporting Issues

When reporting bugs:
- Use the issue template
- Provide minimal reproduction code
- Include error messages
- Specify your environment (OS, Python version)

## Feature Requests

For new features:
- Explain the use case
- Provide examples of how it would work
- Consider if it fits the language philosophy

## Getting Help

- Open an issue for bugs or questions
- Join discussions in existing issues
- Read the documentation in docs/

Thank you for contributing to Era! 🎵
