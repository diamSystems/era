"""
Era Language Lexer/Tokenizer
Converts Era source code into tokens for parsing
"""

import re
from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Optional


class TokenType(Enum):
    # Literals
    INTEGER = auto()
    DOUBLE = auto()
    STRING = auto()
    CHAR = auto()
    BOOLEAN = auto()
    
    # Identifiers and Keywords
    IDENTIFIER = auto()
    ERA = auto()
    TRACK = auto()
    RECORD = auto()
    STRUCT = auto()
    C_BLOCK = auto()
    EXTERN = auto()
    USE = auto()
    SING = auto()
    RETURN = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    BREAK = auto()
    CONTINUE = auto()
    TRY = auto()
    CATCH = auto()
    FINALLY = auto()
    THIS = auto()
    TRUE = auto()
    FALSE = auto()
    DECLARATIONS = auto()
    LET = auto()
    LIST = auto()
    
    # Types
    TYPE_INT = auto()
    TYPE_DOUBLE = auto()
    TYPE_STRING = auto()
    TYPE_BOOL = auto()
    TYPE_VOID = auto()
    TYPE_VOID_PTR = auto()
    
    # Operators
    PLUS = auto()
    MINUS = auto()
    MULTIPLY = auto()
    DIVIDE = auto()
    MODULO = auto()
    ASSIGN = auto()
    
    # Comparison
    EQUAL = auto()
    NOT_EQUAL = auto()
    LESS_THAN = auto()
    LESS_EQUAL = auto()
    GREATER_THAN = auto()
    GREATER_EQUAL = auto()
    
    # Logical
    AND = auto()
    OR = auto()
    NOT = auto()
    
    # Delimiters
    PERIOD = auto()  # Statement terminator
    COMMA = auto()
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    ARROW = auto()  # ->
    DOT = auto()  # For member access (e.g., Backstage.input)
    RANGE = auto()  # .. for ranges
    COLON = auto()
    
    # Special
    NEWLINE = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: any
    line: int
    column: int
    
    def __repr__(self):
        return f"Token({self.type.name}, {repr(self.value)}, {self.line}:{self.column})"


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        
        # Keywords mapping
        self.keywords = {
            'era': TokenType.ERA,
            'track': TokenType.TRACK,
            'record': TokenType.RECORD,
            'struct': TokenType.STRUCT,
            'extern': TokenType.EXTERN,
            'use': TokenType.USE,
            '@declarations': TokenType.DECLARATIONS,
            'let': TokenType.LET,
            'list': TokenType.LIST,

            'return': TokenType.RETURN,
            'if': TokenType.IF,
            'else': TokenType.ELSE,
            'while': TokenType.WHILE,
            'for': TokenType.FOR,
            'in': TokenType.IN,
            'break': TokenType.BREAK,
            'continue': TokenType.CONTINUE,
            'try': TokenType.TRY,
            'catch': TokenType.CATCH,
            'finally': TokenType.FINALLY,
            'this': TokenType.THIS,
            'true': TokenType.TRUE,
            'false': TokenType.FALSE,
            'and': TokenType.AND,
            'or': TokenType.OR,
            'not': TokenType.NOT,
            # Types
            'int': TokenType.TYPE_INT,
            'double': TokenType.TYPE_DOUBLE,
            'string': TokenType.TYPE_STRING,
            'bool': TokenType.TYPE_BOOL,
            'void': TokenType.TYPE_VOID,
        }
    
    def current_char(self) -> Optional[str]:
        if self.pos >= len(self.source):
            return None
        return self.source[self.pos]
    
    def peek_char(self, offset: int = 1) -> Optional[str]:
        pos = self.pos + offset
        if pos >= len(self.source):
            return None
        return self.source[pos]
    
    def advance(self) -> Optional[str]:
        if self.pos >= len(self.source):
            return None
        char = self.source[self.pos]
        self.pos += 1
        if char == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char
    
    def skip_whitespace(self):
        while self.current_char() and self.current_char() in ' \t\r\n':
            self.advance()
    
    def skip_comment(self):
        # Single-line comment
        if self.current_char() == '/' and self.peek_char() == '/':
            while self.current_char() and self.current_char() != '\n':
                self.advance()
            return True
        
        # Multi-line comment
        if self.current_char() == '/' and self.peek_char() == '*':
            self.advance()  # /
            self.advance()  # *
            while self.current_char():
                if self.current_char() == '*' and self.peek_char() == '/':
                    self.advance()  # *
                    self.advance()  # /
                    return True
                self.advance()
            raise SyntaxError(f"Unclosed comment at line {self.line}")
        
        return False
    
    def read_string(self) -> str:
        result = ""
        self.advance()  # Skip opening quote
        
        while self.current_char() and self.current_char() != '"':
            if self.current_char() == '\\':
                self.advance()
                next_char = self.current_char()
                if next_char == 'n':
                    result += '\n'
                elif next_char == 't':
                    result += '\t'
                elif next_char == 'r':
                    result += '\r'
                elif next_char == '\\':
                    result += '\\'
                elif next_char == '"':
                    result += '"'
                elif next_char == 'x':
                    # \xNN hex escape (e.g. "\x01")
                    h1 = self.peek_char(1)
                    h2 = self.peek_char(2)
                    if h1 and h2 and h1 in '0123456789abcdefABCDEF' and h2 in '0123456789abcdefABCDEF':
                        result += chr(int(h1 + h2, 16))
                        self.advance()
                        self.advance()
                    else:
                        result += 'x'
                else:
                    result += next_char
                self.advance()
            else:
                result += self.current_char()
                self.advance()
        
        if not self.current_char():
            raise SyntaxError(f"Unterminated string at line {self.line}")
        
        self.advance()  # Skip closing quote
        return result

    def _read_escape(self) -> str:
        """Read one escape sequence after a backslash. Returns the decoded char."""
        next_char = self.current_char()
        if next_char == 'n':
            self.advance()
            return '\n'
        elif next_char == 't':
            self.advance()
            return '\t'
        elif next_char == 'r':
            self.advance()
            return '\r'
        elif next_char == '\\':
            self.advance()
            return '\\'
        elif next_char == '"':
            self.advance()
            return '"'
        elif next_char == "'":
            self.advance()
            return "'"
        elif next_char == 'x':
            # \xNN hex escape
            h1 = self.peek_char(1)
            h2 = self.peek_char(2)
            if h1 and h2 and h1 in '0123456789abcdefABCDEF' and h2 in '0123456789abcdefABCDEF':
                self.advance()
                self.advance()
                self.advance()  # consume 'x' -> now past h2? careful
                return chr(int(h1 + h2, 16))
            self.advance()
            return 'x'
        else:
            self.advance()
            return next_char if next_char else ''

    def read_char_literal(self) -> str:
        """Read a 'x' character literal. Returns the single decoded character."""
        self.advance()  # Skip opening quote
        result = ""
        while self.current_char() and self.current_char() != "'":
            if self.current_char() == '\\':
                self.advance()
                result += self._read_escape()
            else:
                result += self.current_char()
                self.advance()
        if not self.current_char():
            raise SyntaxError(f"Unterminated character literal at line {self.line}")
        self.advance()  # Skip closing quote
        if len(result) != 1:
            raise SyntaxError(
                f"Character literal must contain exactly one character at line {self.line}"
            )
        return result
    
    def _starts_c_block(self) -> bool:
        """Check if current position starts with 'c' followed by optional whitespace and '{'."""
        if self.current_char() != 'c':
            return False
        idx = 1
        while True:
            ch = self.peek_char(idx)
            if ch is None:
                return False
            if ch in ' \t\r\n':
                idx += 1
                continue
            return ch == '{'
    
    def read_c_block(self) -> str:
        """Read raw C code block including nested braces.

        Braces inside string literals, char literals and comments do not
        count toward the nesting depth.
        """
        content = []
        self.advance()  # consume '{'
        depth = 1
        while self.current_char() and depth > 0:
            ch = self.current_char()
            # line comment: skip to newline
            if ch == '/' and self.peek_char() == '/':
                while self.current_char() and self.current_char() != '\n':
                    content.append(self.current_char())
                    self.advance()
                continue
            # block comment: skip to */
            if ch == '/' and self.peek_char() == '*':
                content.append(ch)
                content.append(self.peek_char())
                self.advance()
                self.advance()
                while self.current_char():
                    if (self.current_char() == '*' and
                            self.peek_char() == '/'):
                        content.append('*')
                        content.append('/')
                        self.advance()
                        self.advance()
                        break
                    content.append(self.current_char())
                    self.advance()
                continue
            # string or char literal: copy verbatim, honoring escapes
            if ch == '"' or ch == "'":
                quote = ch
                content.append(ch)
                self.advance()
                while self.current_char():
                    c2 = self.current_char()
                    content.append(c2)
                    self.advance()
                    if c2 == '\\' and self.current_char():
                        content.append(self.current_char())
                        self.advance()
                        continue
                    if c2 == quote:
                        break
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    self.advance()
                    break
            content.append(ch)
            self.advance()
        if depth != 0:
            raise SyntaxError(f"Unterminated C block at line {self.line}")
        return ''.join(content)
    
    def read_number(self) -> Token:
        start_line = self.line
        start_column = self.column
        num_str = ""
        is_double = False
        
        while self.current_char() and (self.current_char().isdigit() or self.current_char() == '.'):
            if self.current_char() == '.':
                # Check if it's a range operator (..)
                if self.peek_char() == '.':
                    break
                # Check if it's a statement terminator (period followed by whitespace/newline)
                if self.peek_char() and self.peek_char() in ' \t\r\n':
                    break
                is_double = True
            num_str += self.current_char()
            self.advance()
        
        if is_double:
            return Token(TokenType.DOUBLE, float(num_str), start_line, start_column)
        else:
            return Token(TokenType.INTEGER, int(num_str), start_line, start_column)
    
    def read_identifier(self) -> Token:
        start_line = self.line
        start_column = self.column
        identifier = ""
        
        while self.current_char() and (self.current_char().isalnum() or self.current_char() in '_@'):
            identifier += self.current_char()
            self.advance()
        
        # Check if it's a keyword
        token_type = self.keywords.get(identifier, TokenType.IDENTIFIER)
        
        # For boolean keywords, return the actual boolean value
        if token_type == TokenType.TRUE:
            return Token(token_type, True, start_line, start_column)
        elif token_type == TokenType.FALSE:
            return Token(token_type, False, start_line, start_column)
        else:
            return Token(token_type, identifier, start_line, start_column)
    
    def tokenize(self) -> List[Token]:
        while self.current_char():
            # Skip whitespace and comments
            self.skip_whitespace()
            if self.skip_comment():
                continue
            
            if not self.current_char():
                break
            
            start_line = self.line
            start_column = self.column
            char = self.current_char()
            
            # C passthrough block (c { ... })
            if char == 'c' and self._starts_c_block():
                start_line = self.line
                start_column = self.column
                self.advance()  # consume 'c'
                self.skip_whitespace()
                if self.current_char() != '{':
                    raise SyntaxError(f"Expected '{{' after c block at line {self.line}")
                c_code = self.read_c_block()
                self.tokens.append(Token(TokenType.C_BLOCK, c_code, start_line, start_column))
                continue

            # String literals
            if char == '"':
                string_value = self.read_string()
                self.tokens.append(Token(TokenType.STRING, string_value, start_line, start_column))

            # Character literals: 'x', '\n', '\x41', '\''
            elif char == "'":
                char_value = self.read_char_literal()
                self.tokens.append(Token(TokenType.CHAR, char_value, start_line, start_column))
            
            # Numbers
            elif char.isdigit():
                self.tokens.append(self.read_number())
            
            # Identifiers and keywords (including @ for @declarations)
            elif char.isalpha() or char == '_' or char == '@':
                self.tokens.append(self.read_identifier())
            
            # Two-character operators
            elif char == '-' and self.peek_char() == '>':
                self.tokens.append(Token(TokenType.ARROW, '->', start_line, start_column))
                self.advance()
                self.advance()
            
            elif char == '=' and self.peek_char() == '=':
                self.tokens.append(Token(TokenType.EQUAL, '==', start_line, start_column))
                self.advance()
                self.advance()
            
            elif char == '!' and self.peek_char() == '=':
                self.tokens.append(Token(TokenType.NOT_EQUAL, '!=', start_line, start_column))
                self.advance()
                self.advance()
            
            elif char == '<' and self.peek_char() == '=':
                self.tokens.append(Token(TokenType.LESS_EQUAL, '<=', start_line, start_column))
                self.advance()
                self.advance()
            
            elif char == '>' and self.peek_char() == '=':
                self.tokens.append(Token(TokenType.GREATER_EQUAL, '>=', start_line, start_column))
                self.advance()
                self.advance()
            
            elif char == '.' and self.peek_char() == '.':
                self.tokens.append(Token(TokenType.RANGE, '..', start_line, start_column))
                self.advance()
                self.advance()
            
            # Single-character operators
            elif char == '+':
                self.tokens.append(Token(TokenType.PLUS, '+', start_line, start_column))
                self.advance()
            
            elif char == '-':
                self.tokens.append(Token(TokenType.MINUS, '-', start_line, start_column))
                self.advance()
            
            elif char == '*':
                self.tokens.append(Token(TokenType.MULTIPLY, '*', start_line, start_column))
                self.advance()
            
            elif char == '/':
                self.tokens.append(Token(TokenType.DIVIDE, '/', start_line, start_column))
                self.advance()
            
            elif char == '%':
                self.tokens.append(Token(TokenType.MODULO, '%', start_line, start_column))
                self.advance()
            
            elif char == '=':
                self.tokens.append(Token(TokenType.ASSIGN, '=', start_line, start_column))
                self.advance()
            
            elif char == '<':
                self.tokens.append(Token(TokenType.LESS_THAN, '<', start_line, start_column))
                self.advance()
            
            elif char == '>':
                self.tokens.append(Token(TokenType.GREATER_THAN, '>', start_line, start_column))
                self.advance()
            
            # Delimiters
            elif char == '.':
                self.tokens.append(Token(TokenType.PERIOD, '.', start_line, start_column))
                self.advance()
            
            elif char == ',':
                self.tokens.append(Token(TokenType.COMMA, ',', start_line, start_column))
                self.advance()
            
            elif char == '(':
                self.tokens.append(Token(TokenType.LPAREN, '(', start_line, start_column))
                self.advance()
            
            elif char == ')':
                self.tokens.append(Token(TokenType.RPAREN, ')', start_line, start_column))
                self.advance()
            
            elif char == '{':
                self.tokens.append(Token(TokenType.LBRACE, '{', start_line, start_column))
                self.advance()
            
            elif char == '}':
                self.tokens.append(Token(TokenType.RBRACE, '}', start_line, start_column))
                self.advance()
            
            elif char == '[':
                self.tokens.append(Token(TokenType.LBRACKET, '[', start_line, start_column))
                self.advance()
            
            elif char == ']':
                self.tokens.append(Token(TokenType.RBRACKET, ']', start_line, start_column))
                self.advance()
            
            elif char == ':':
                self.tokens.append(Token(TokenType.COLON, ':', start_line, start_column))
                self.advance()
            
            else:
                raise SyntaxError(f"Unexpected character '{char}' at line {self.line}, column {self.column}")
        
        # Add EOF token
        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens
