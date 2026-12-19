"""
Unit tests for Era parser
"""

import pytest
from erac.lexer import Lexer
from erac.parser import Parser, Program, EraDeclaration, TrackDeclaration, ForwardDeclaration


def test_simple_program():
    """Test parsing a simple program"""
    source = """
    use Backstage.

    @declarations {
        - track void(main) -> int.
    }

    era MyApp {
        track void(main) -> int {
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert isinstance(program, Program)
    assert len(program.eras) == 1
    assert program.eras[0].name == "MyApp"


def test_declarations_block():
    """Test parsing @declarations block"""
    source = """
    @declarations {
        - track void(main) -> int.
        - track string name(greet) -> void.
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert len(program.forward_declarations) == 2
    assert program.forward_declarations[0].name == "main"
    assert program.forward_declarations[1].name == "greet"


def test_function_with_parameters():
    """Test parsing function with parameters"""
    source = """
    @declarations {
        - track int a, int b(add) -> int.
    }
    
    era Math {
        track int a, int b(add) -> int {
            return a + b.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert len(program.forward_declarations) == 1
    decl = program.forward_declarations[0]
    assert decl.name == "add"
    assert len(decl.parameters) == 2
    assert decl.parameters[0].type == "int"
    assert decl.parameters[1].type == "int"


def test_import_statement():
    """Test parsing import statement"""
    source = """
    use Backstage.
    use ..Utils.Math.
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert len(program.imports) == 2
    assert program.imports[0].module == "Backstage"
    assert program.imports[1].module == "..Utils.Math"


def test_variable_declaration():
    """Test parsing variable declarations"""
    source = """
    era Test {
        track void(main) -> int {
            int x = 42.
            double pi = 3.14.
            string name = "Alice".
            bool flag = true.
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    assert len(track.body) == 5


def test_if_statement():
    """Test parsing if/else statements"""
    source = """
    era Test {
        track void(main) -> int {
            int x = 5.
            if x > 10 {
                [Backstage sing: "Large"].
            } else {
                [Backstage sing: "Small"].
            }
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    # Should have variable declaration, if statement, and return
    assert len(track.body) == 3


def test_while_loop():
    """Test parsing while loops"""
    source = """
    era Test {
        track void(main) -> int {
            int count = 0.
            while count < 10 {
                count = count + 1.
            }
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    assert len(track.body) == 3


def test_for_loop():
    """Test parsing for loops"""
    source = """
    era Test {
        track void(main) -> int {
            for i in 0..10 {
                [Backstage sing: "%d", i].
            }
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    assert len(track.body) == 2


def test_struct_declaration():
    """Test parsing struct declarations"""
    source = """
    era Test {
        struct Person {
            string name.
            int age.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    struct = era.body[0]
    assert struct.name == "Person"
    assert len(struct.fields) == 2


def test_bracket_function_call():
    """Test parsing bracket function call syntax"""
    source = """
    era Test {
        track void(main) -> int {
            [helper].
            [greet "Alice"].
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    # Should parse successfully with bracket calls
    assert len(track.body) == 3


def test_array_literal():
    """Test parsing array literals"""
    source = """
    era Test {
        track void(main) -> int {
            int numbers[3] = [1, 2, 3].
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    assert len(track.body) == 2


def test_try_catch_finally():
    """Test parsing try/catch/finally"""
    source = """
    era Test {
        track void(main) -> int {
            try {
                int x = 5 / 0.
            } catch err {
                [Backstage sing: "Error"].
            } finally {
                [Backstage sing: "Done"].
            }
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    era = program.eras[0]
    track = era.body[0]
    assert len(track.body) == 2


def test_void_parameter():
    """Test parsing void parameter"""
    source = """
    @declarations {
        - track void(main) -> int.
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    
    assert len(program.forward_declarations) == 1
    decl = program.forward_declarations[0]
    assert decl.name == "main"
    assert len(decl.parameters) == 0


def test_array_literal_starting_with_identifier():
    """[a, b] is an array literal, not a call to a function named `a`."""
    source = """
    use Backstage.
    era T {
        track void(main) -> int {
            int a = 1.
            int b = 2.
            int xs[2] = [a, b].
            return 0.
        }
    }
    """
    program = Parser(Lexer(source).tokenize()).parse()
    assert len(program.eras) == 1
