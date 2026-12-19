"""
Unit tests for Era lexer
"""

import pytest
from erac.lexer import Lexer, TokenType, Token


def test_basic_tokens():
    """Test basic tokenization"""
    source = """
    use Backstage.
    era MyApp {
        track main(void) -> int {
            return 0.
        }
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    # Check for expected tokens
    token_types = [t.type for t in tokens]
    assert TokenType.USE in token_types
    assert TokenType.ERA in token_types
    assert TokenType.TRACK in token_types
    assert TokenType.RETURN in token_types


def test_keywords():
    """Test keyword recognition"""
    source = "era track use return if else while for break continue try catch finally"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    keywords = [t.type for t in tokens if t.type != TokenType.EOF]
    assert TokenType.ERA in keywords
    assert TokenType.TRACK in keywords
    assert TokenType.USE in keywords
    assert TokenType.RETURN in keywords
    assert TokenType.IF in keywords
    assert TokenType.ELSE in keywords
    assert TokenType.WHILE in keywords
    assert TokenType.FOR in keywords
    assert TokenType.BREAK in keywords
    assert TokenType.CONTINUE in keywords
    assert TokenType.TRY in keywords
    assert TokenType.CATCH in keywords
    assert TokenType.FINALLY in keywords


def test_declarations_keyword():
    """Test @declarations keyword recognition"""
    source = "@declarations { - track void(main) -> int. }"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    token_types = [t.type for t in tokens]
    assert TokenType.DECLARATIONS in token_types
    assert TokenType.LBRACE in token_types
    assert TokenType.RBRACE in token_types
    assert TokenType.MINUS in token_types
    assert TokenType.TRACK in token_types


def test_numbers():
    """Test number tokenization"""
    source = "42 3.14"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    numbers = [t for t in tokens if t.type in [TokenType.INTEGER, TokenType.DOUBLE]]
    assert len(numbers) == 2
    assert numbers[0].value == 42
    assert numbers[1].value == 3.14


def test_strings():
    """Test string tokenization"""
    source = '"Hello, World!"'
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    strings = [t for t in tokens if t.type == TokenType.STRING]
    assert len(strings) == 1
    assert strings[0].value == "Hello, World!"


def test_booleans():
    """Test boolean tokenization"""
    source = "true false"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    booleans = [t for t in tokens if t.type in [TokenType.TRUE, TokenType.FALSE]]
    assert len(booleans) == 2
    assert booleans[0].value == True
    assert booleans[1].value == False


def test_operators():
    """Test operator tokenization"""
    source = "+ - * / % = == != < <= > >= and or not"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    operators = [t.type for t in tokens if t.type in [
        TokenType.PLUS, TokenType.MINUS, TokenType.MULTIPLY, TokenType.DIVIDE,
        TokenType.MODULO, TokenType.ASSIGN, TokenType.EQUAL, TokenType.NOT_EQUAL,
        TokenType.LESS_THAN, TokenType.LESS_EQUAL, TokenType.GREATER_THAN,
        TokenType.GREATER_EQUAL, TokenType.AND, TokenType.OR, TokenType.NOT
    ]]
    assert len(operators) == 15


def test_comments():
    """Test comment handling"""
    source = """
    // This is a comment
    track main(void) -> int {
        /* Multi-line
           comment */
        return 0.
    }
    """
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    # Comments should be skipped
    comment_tokens = [t for t in tokens if t.type == TokenType.NEWLINE]
    # Should still have other tokens
    assert TokenType.TRACK in [t.type for t in tokens]


def test_bracket_function_calls():
    """Test bracket syntax for function calls"""
    source = "[main] [helper arg1, arg2]"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    token_types = [t.type for t in tokens]
    assert TokenType.LBRACKET in token_types
    assert TokenType.RBRACKET in token_types
    assert TokenType.IDENTIFIER in token_types
    assert TokenType.COMMA in token_types


def test_period_statement_terminator():
    """Test period as statement terminator"""
    source = "int x = 5. string name = \"Alice\"."
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    periods = [t for t in tokens if t.type == TokenType.PERIOD]
    assert len(periods) == 2


def test_identifiers():
    """Test identifier tokenization"""
    source = "myVar _private CamelCase"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    identifiers = [t for t in tokens if t.type == TokenType.IDENTIFIER]
    assert len(identifiers) == 3
    assert identifiers[0].value == "myVar"
    assert identifiers[1].value == "_private"
    assert identifiers[2].value == "CamelCase"


def test_types():
    """Test type keywords"""
    source = "int double string bool void"
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    
    types = [t.type for t in tokens if t.type in [
        TokenType.TYPE_INT, TokenType.TYPE_DOUBLE, TokenType.TYPE_STRING,
        TokenType.TYPE_BOOL, TokenType.TYPE_VOID
    ]]
    assert len(types) == 5
