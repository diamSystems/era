"""
Integration tests for Era compiler pipeline
"""

import pytest
import os
import tempfile
import subprocess
from pathlib import Path
from erac.lexer import Lexer
from erac.parser import Parser
from erac.transpiler import CTranspiler
from erac.type_checker import TypeChecker
from erac.cli import compile_era


def test_full_compilation_pipeline():
    """Test the full compilation pipeline from Era source to executable"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era Hello {
        track void(main) -> int {
            [Backstage sing: "Hello, World!"].
            return 0.
        }
    }
    """
    
    # Tokenize
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    assert len(tokens) > 0
    
    # Parse
    parser = Parser(tokens)
    program = parser.parse()
    assert program is not None
    assert len(program.eras) == 1
    
    # Type check
    type_checker = TypeChecker()
    errors = type_checker.check_program(program)
    assert len(errors) == 0
    
    # Transpile
    transpiler = CTranspiler(program)
    c_code = transpiler.transpile()
    assert c_code is not None
    assert "int main" in c_code


def test_hello_world_compilation():
    """Compile a Hello World program with the real C runtime and run it"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era Hello {
        track void(main) -> int {
            [Backstage sing: "Hello, World!"].
            return 0.
        }
    }
    """

    with tempfile.TemporaryDirectory() as tmpdir:
        era_file = Path(tmpdir) / "hello.era"
        era_file.write_text(source)
        output_file = Path(tmpdir) / "hello"

        assert compile_era(str(era_file), str(output_file)) == 0
        result = subprocess.run([str(output_file)], capture_output=True, text=True)

    assert result.returncode == 0
    assert "Hello, World!" in result.stdout


def test_type_checking_catches_errors():
    """Test that type checking catches type errors"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era Test {
        track void(main) -> int {
            int x = "string".  // Type error
            return 0.
        }
    }
    """
    
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    type_checker = TypeChecker()
    errors = type_checker.check_program(program)
    
    # Should have at least one type error
    assert len(errors) > 0


def test_multi_file_compilation():
    """Test multi-file module system"""
    main_source = """
    use Math.

    @declarations {
        - track void(main) -> int.
    }

    era Main {
        track void(main) -> int {
            int result = 42.
            [Backstage sing: "%d", result].
            return 0.
        }
    }
    """
    
    # For now, just test that it parses correctly
    lexer = Lexer(main_source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert len(program.imports) == 1
    assert program.imports[0].module == "Math"


def test_struct_compilation():
    """Test struct compilation"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era Test {
        struct Person {
            string name.
            int age.
        }

        track void(main) -> int {
            Person p.
            p.name = "Alice".
            p.age = 25.
            [Backstage sing: "%s is %d", p.name, p.age].
            return 0.
        }
    }
    """
    
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    type_checker = TypeChecker()
    errors = type_checker.check_program(program)
    
    transpiler = CTranspiler(program)
    c_code = transpiler.transpile()
    
    assert c_code is not None
    assert "struct Person" in c_code


def test_array_compilation():
    """Test array compilation"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era Test {
        track void(main) -> int {
            int numbers[3] = [1, 2, 3].
            [Backstage sing: "%d", numbers[0]].
            return 0.
        }
    }
    """
    
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    type_checker = TypeChecker()
    errors = type_checker.check_program(program)
    
    transpiler = CTranspiler(program)
    c_code = transpiler.transpile()
    
    assert c_code is not None


def test_bracket_function_call_compilation():
    """Test bracket function call syntax compilation"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
        - track void(helper) -> void.
    }

    era Test {
        track void(helper) -> void {
            [Backstage sing: "Helper called"].
        }

        track void(main) -> int {
            [helper].
            return 0.
        }
    }
    """
    
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    type_checker = TypeChecker()
    errors = type_checker.check_program(program)
    
    transpiler = CTranspiler(program)
    c_code = transpiler.transpile()
    
    assert c_code is not None
    assert "helper" in c_code


def test_example_files_parse():
    """Every standalone example file should lex and parse"""
    examples_dir = Path(__file__).parent.parent / "examples"
    era_files = sorted(examples_dir.rglob("*.era"))
    assert era_files, "no examples found"

    for era_file in era_files:
        source = era_file.read_text(encoding="utf-8")
        program = Parser(Lexer(source).tokenize()).parse()
        assert program is not None, era_file
