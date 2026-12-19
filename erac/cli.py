#!/usr/bin/env python3
"""
Era compiler driver (``erac``).

    erac hello.era                      # -> ./hello
    erac hello.era -o out               # choose output name
    erac hello.era --transpile-only     # just write hello.c
    erac app.era --pkg-config gtk+-3.0  # link against GTK 3
"""

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

from erac import __version__
from erac.lexer import Lexer
from erac.module_system import MultiFileCompiler
from erac.parser import Parser
from erac.transpiler import transpile_to_c
from erac.type_checker import type_check

# C runtime (Backstage standard library + garbage collector) ships inside the package.
RUNTIME_DIR = Path(__file__).resolve().parent / "runtime"


def _pkg_config_flags(packages, verbose=False):
    """Return the `pkg-config --cflags --libs` flags for the given packages."""
    cmd = ["pkg-config", "--cflags", "--libs", *packages]
    if verbose:
        print("Running:", " ".join(cmd))
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        raise RuntimeError("pkg-config not found (needed for --pkg-config). "
                           "On macOS: brew install pkg-config")
    if result.returncode != 0:
        raise RuntimeError(
            f"pkg-config could not find: {' '.join(packages)}\n{result.stderr.strip()}")
    return shlex.split(result.stdout)


def compile_era(input_file, output_file=None, transpile_only=False, cc="gcc",
                verbose=False, keep_c=False, libs=(), pkg_configs=()):
    """
    Compile an Era source file to an executable.

    Args:
        input_file: path to the .era entry file
        output_file: output executable path (default: input name without extension)
        transpile_only: only write the C file, do not invoke the C compiler
        cc: C compiler command
        verbose: print each pipeline stage
        keep_c: keep the generated .c file after a successful build
        libs: extra libraries to link (``-l<name>``)
        pkg_configs: pkg-config packages whose flags are added to the build
    """
    input_path = Path(input_file)

    if not input_path.exists():
        print(f"Error: File '{input_file}' not found", file=sys.stderr)
        return 1

    if input_path.suffix != ".era":
        print("Error: File must have .era extension", file=sys.stderr)
        return 1

    if verbose:
        print(f"Reading {input_file}...")

    source_code = input_path.read_text(encoding="utf-8")

    try:
        if verbose:
            print("Lexical analysis...")
        tokens = Lexer(source_code).tokenize()
        if verbose:
            print(f"Generated {len(tokens)} tokens")

        if verbose:
            print("Parsing...")
        ast = Parser(tokens).parse()

        # `use Something.` (anything other than Backstage) means a multi-file project.
        if any(imp.module != "Backstage" for imp in ast.imports):
            if verbose:
                print("Multi-file project detected, resolving modules...")
            modules, ast = MultiFileCompiler(input_path).compile()
            if verbose:
                print(f"Loaded {len(modules)} module(s):")
                for module in modules:
                    print(f"  - {module.name} ({len(module.ast.eras)} era(s))")
        elif verbose:
            print(f"Single-file project: {len(ast.eras)} era(s)")

        if verbose:
            print("Type checking...")
        type_errors = type_check(ast)
        if type_errors:
            print(f"Type checking failed with {len(type_errors)} error(s):", file=sys.stderr)
            for error in type_errors:
                print(f"  • {error}", file=sys.stderr)
            return 1
        if verbose:
            print("✓ Type checking passed")

        if verbose:
            print("Transpiling to C...")
        c_code = transpile_to_c(ast)

        c_file = input_path.with_suffix(".c")
        c_file.write_text(c_code, encoding="utf-8")
        print(f"Generated C code: {c_file}")

        if transpile_only:
            return 0

        if output_file is None:
            output_file = input_path.stem

        extra_flags = []
        if pkg_configs:
            extra_flags += _pkg_config_flags(pkg_configs, verbose)
        extra_flags += [f"-l{lib}" for lib in libs]

        compile_cmd = [
            cc,
            str(c_file),
            str(RUNTIME_DIR / "backstage.c"),
            str(RUNTIME_DIR / "gc.c"),
            "-I", str(RUNTIME_DIR),
            "-o", output_file,
            "-lm",
            *extra_flags,
        ]
        if verbose:
            print(f"Compiling with {cc}...")
            print("Running:", " ".join(compile_cmd))

        result = subprocess.run(compile_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print("Compilation failed:", file=sys.stderr)
            print(result.stderr, file=sys.stderr)
            return 1
        if result.stderr and verbose:
            print("Compiler warnings:", file=sys.stderr)
            print(result.stderr, file=sys.stderr)

        print(f"Successfully compiled to: {output_file}")

        if not keep_c:
            c_file.unlink()
            if verbose:
                print(f"Removed intermediate file: {c_file}")
        return 0

    except SyntaxError as e:
        print(f"Syntax Error: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001 - last-resort reporting for the CLI
        print(f"Error: {e}", file=sys.stderr)
        if verbose:
            import traceback
            traceback.print_exc()
        return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="erac",
        description="Era Programming Language Compiler",
        epilog="Example: erac myprogram.era",
    )
    parser.add_argument("input", help="Era source file (.era)")
    parser.add_argument("-o", "--output", help="Output executable name")
    parser.add_argument("-t", "--transpile-only", action="store_true",
                        help="Only transpile to C, do not compile")
    parser.add_argument("--cc", default="gcc", help="C compiler to use (default: gcc)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--keep-c", action="store_true", help="Keep intermediate C file")
    parser.add_argument("-l", dest="libs", action="append", default=[], metavar="LIB",
                        help="Link an extra library (repeatable), e.g. -l m")
    parser.add_argument("--pkg-config", dest="pkg_configs", action="append", default=[],
                        metavar="PKG",
                        help="Add pkg-config flags for PKG (repeatable), e.g. --pkg-config gtk+-3.0")
    parser.add_argument("--version", action="version", version=f"erac {__version__}")

    args = parser.parse_args(argv)
    return compile_era(
        args.input,
        args.output,
        args.transpile_only,
        args.cc,
        args.verbose,
        args.keep_c,
        args.libs,
        args.pkg_configs,
    )


if __name__ == "__main__":
    sys.exit(main())
