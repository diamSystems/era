"""
Era Language Parser
Builds an Abstract Syntax Tree (AST) from tokens
"""

from dataclasses import dataclass
from typing import List, Optional, Union
from erac.lexer import Token, TokenType, Lexer


# AST Node Classes
@dataclass
class ASTNode:
    pass


@dataclass
class Program(ASTNode):
    imports: List['ImportStatement']
    eras: List['EraDeclaration']
    forward_declarations: List['ForwardDeclaration'] = None


@dataclass
class ForwardDeclaration(ASTNode):
    name: str
    parameters: List['Parameter']
    return_type: str


@dataclass
class ImportStatement(ASTNode):
    module: str


@dataclass
class EraDeclaration(ASTNode):
    name: str
    body: List[Union['TrackDeclaration', 'VarDeclaration', 'StructDeclaration', 'ExternDeclaration', 'CBlock']]


@dataclass
class ExternDeclaration(ASTNode):
    name: str
    parameters: List['Parameter']
    return_type: str


@dataclass
class StructDeclaration(ASTNode):
    name: str
    fields: List['FieldDeclaration']
    methods: List['TrackDeclaration'] = None


@dataclass
class FieldDeclaration(ASTNode):
    type: str
    name: str


@dataclass
class TrackDeclaration(ASTNode):
    name: str
    parameters: List['Parameter']
    return_type: str
    body: List['Statement']


@dataclass
class Parameter(ASTNode):
    type: str
    name: str


@dataclass
class Statement(ASTNode):
    pass


@dataclass
class VarDeclaration(Statement):
    type: str
    name: str
    value: Optional['Expression']


@dataclass
class Assignment(Statement):
    name: str
    value: 'Expression'


@dataclass
class ArrayElementAssignment(Statement):
    array_access: 'ArrayAccess'
    value: 'Expression'


@dataclass
class ReturnStatement(Statement):
    value: Optional['Expression']


@dataclass
class IfStatement(Statement):
    condition: 'Expression'
    then_body: List[Statement]
    else_body: Optional[List[Statement]]


@dataclass
class WhileStatement(Statement):
    condition: 'Expression'
    body: List[Statement]


@dataclass
class ForStatement(Statement):
    variable: str
    start: 'Expression'
    end: 'Expression'
    body: List[Statement]


@dataclass
class ForInStatement(Statement):
    variable: str
    iterable: 'Expression'
    body: List[Statement]


@dataclass
class BreakStatement(Statement):
    pass


@dataclass
class ContinueStatement(Statement):
    pass


@dataclass
class TryStatement(Statement):
    try_body: List[Statement]
    catch_var: Optional[str]
    catch_body: Optional[List[Statement]]
    finally_body: Optional[List[Statement]]


@dataclass
class ExpressionStatement(Statement):
    expression: 'Expression'


@dataclass
class Expression(ASTNode):
    pass


@dataclass
class BinaryOp(Expression):
    left: Expression
    operator: str
    right: Expression


@dataclass
class UnaryOp(Expression):
    operator: str
    operand: Expression


@dataclass
class FunctionCall(Expression):
    name: str
    arguments: List[Expression]
    is_method: bool = False
    object: Optional[str] = None


@dataclass
class Literal(Expression):
    type: str
    value: any


@dataclass
class Identifier(Expression):
    name: str


@dataclass
class ArrayLiteral(Expression):
    elements: List[Expression]
    element_type: Optional[str] = None  # Inferred from elements


@dataclass
class ArrayAccess(Expression):
    array: Expression
    index: Expression


@dataclass
class MemberAccess(Expression):
    object: str
    member: str


@dataclass
class StructFieldAccess(Expression):
    struct_expr: Expression  # The struct instance
    field: str              # Field name


@dataclass
class StructFieldAssignment(Statement):
    struct_expr: Expression
    field: str
    value: Expression


@dataclass
class ConstructorCall(Expression):
    struct_name: str
    arguments: List[Expression]


@dataclass
class CBlock(Statement):
    code: str


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.struct_names = set()  # Track defined struct names for constructor calls
    
    def current_token(self) -> Token:
        if self.pos >= len(self.tokens):
            return self.tokens[-1]  # Return EOF
        return self.tokens[self.pos]
    
    def peek_token(self, offset: int = 1) -> Token:
        pos = self.pos + offset
        if pos >= len(self.tokens):
            return self.tokens[-1]  # Return EOF
        return self.tokens[pos]
    
    def advance(self) -> Token:
        token = self.current_token()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return token
    
    def expect(self, token_type: TokenType) -> Token:
        token = self.current_token()
        if token.type != token_type:
            raise SyntaxError(f"Expected {token_type.name}, got {token.type.name} at line {token.line}:{token.column}")
        return self.advance()
    
    def parse(self) -> Program:
        imports = []
        eras = []
        forward_declarations = []
        
        while self.current_token().type != TokenType.EOF:
            if self.current_token().type == TokenType.USE:
                imports.append(self.parse_import())
            elif self.current_token().type == TokenType.ERA:
                eras.append(self.parse_era())
            elif self.current_token().type == TokenType.DECLARATIONS:
                forward_declarations.extend(self.parse_declarations_block())
            else:
                raise SyntaxError(f"Unexpected token {self.current_token().type.name} at top level")
        
        return Program(imports, eras, forward_declarations)
    
    def parse_declarations_block(self) -> List['ForwardDeclaration']:
        """Parse @declarations { ... } block containing forward declarations."""
        self.expect(TokenType.DECLARATIONS)
        self.expect(TokenType.LBRACE)
        
        declarations = []
        while self.current_token().type != TokenType.RBRACE:
            declarations.append(self.parse_forward_declaration())
        
        self.expect(TokenType.RBRACE)
        return declarations
    
    def parse_forward_declaration(self) -> 'ForwardDeclaration':
        """Parse forward declaration inside @declarations block: - track params(name) -> type."""
        self.expect(TokenType.MINUS)
        self.expect(TokenType.TRACK)
        
        parameters = []
        if self.current_token().type == TokenType.TYPE_VOID and self.peek_token().type == TokenType.LPAREN:
            self.advance()  # consume void
        elif self.current_token().type != TokenType.LPAREN:
            parameters = self.parse_track_params()
        
        self.expect(TokenType.LPAREN)
        name = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.RPAREN)
        
        return_type = "void"
        if self.current_token().type == TokenType.ARROW:
            self.advance()
            return_type = self.parse_type()
        
        self.expect(TokenType.PERIOD)
        
        return ForwardDeclaration(name, parameters, return_type)
    
    def parse_import(self) -> ImportStatement:
        self.expect(TokenType.USE)
        parts = []
        while self.current_token().type == TokenType.RANGE:
            parts.append('..')
            self.advance()
        parts.append(self.expect(TokenType.IDENTIFIER).value)
        # Support dotted modules (e.g., utils.Math)
        while (self.current_token().type == TokenType.PERIOD and
               self.peek_token().type == TokenType.IDENTIFIER):
            self.advance()
            parts.append(self.expect(TokenType.IDENTIFIER).value)
        self.expect(TokenType.PERIOD)
        module = ""
        for part in parts:
            if not module:
                module = part
            elif module.endswith(".."):
                module += part
            else:
                module += "." + part
        return ImportStatement(module)
    
    def parse_era(self) -> EraDeclaration:
        self.expect(TokenType.ERA)
        name = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.LBRACE)
        
        body = []
        while self.current_token().type != TokenType.RBRACE:
            if self.current_token().type == TokenType.TRACK or (self.current_token().type == TokenType.PLUS and self.peek_token().type == TokenType.TRACK):
                body.append(self.parse_track())
            elif self.current_token().type == TokenType.RECORD:
                body.append(self.parse_record())
            elif self.current_token().type == TokenType.STRUCT:
                body.append(self.parse_struct())
            elif self.current_token().type == TokenType.EXTERN:
                body.append(self.parse_extern())
            elif self.current_token().type in [TokenType.TYPE_INT, TokenType.TYPE_DOUBLE, 
                                                TokenType.TYPE_STRING, TokenType.TYPE_BOOL,
                                                TokenType.LIST]:
                body.append(self.parse_var_declaration())
                self.expect(TokenType.PERIOD)
            elif self.current_token().type == TokenType.C_BLOCK:
                body.append(self.parse_c_block())
            else:
                raise SyntaxError(f"Unexpected token in era body: {self.current_token().type.name}")
        
        self.expect(TokenType.RBRACE)
        return EraDeclaration(name, body)
    
    def parse_track(self) -> TrackDeclaration:
        if self.current_token().type == TokenType.PLUS:
            self.advance()
        self.expect(TokenType.TRACK)
        
        # New syntax: track params(name) -> return_type
        # Parse parameters first (before the function name)
        parameters = []
        if self.current_token().type == TokenType.TYPE_VOID and self.peek_token().type == TokenType.LPAREN:
            # track void(name) -> void parameter
            self.advance()  # consume void
        elif self.current_token().type != TokenType.LPAREN:
            # Parse parameter types and names until we hit '('
            parameters = self.parse_track_params()
        
        # Now parse (name)
        self.expect(TokenType.LPAREN)
        name = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.RPAREN)
        
        # Return type
        return_type = "void"
        if self.current_token().type == TokenType.ARROW:
            self.advance()
            return_type = self.parse_type()
        
        # Body
        self.expect(TokenType.LBRACE)
        body = []
        while self.current_token().type != TokenType.RBRACE:
            body.append(self.parse_statement())
        self.expect(TokenType.RBRACE)
        
        return TrackDeclaration(name, parameters, return_type, body)
    
    def parse_track_params(self) -> List[Parameter]:
        """Parse parameters in new syntax: type name, type name, ... before (funcName)"""
        parameters = []
        while True:
            param_type = self.parse_type()
            param_name = self.expect(TokenType.IDENTIFIER).value
            parameters.append(Parameter(param_type, param_name))
            
            if self.current_token().type != TokenType.COMMA:
                break
            self.advance()  # Skip comma
        
        return parameters
    
    def parse_struct(self) -> 'StructDeclaration':
        """Parse struct definition with fields and methods"""
        self.expect(TokenType.STRUCT)
        name = self.expect(TokenType.IDENTIFIER).value
        self.struct_names.add(name)  # Register struct name for constructor calls
        self.expect(TokenType.LBRACE)
        
        fields = []
        methods = []
        
        while self.current_token().type != TokenType.RBRACE:
            # Check if it's a method (track keyword or + track)
            if self.current_token().type == TokenType.TRACK or (self.current_token().type == TokenType.PLUS and self.peek_token().type == TokenType.TRACK):
                methods.append(self.parse_track())
            # Otherwise it's a field
            else:
                field_type = self.parse_type()
                field_name = self.expect(TokenType.IDENTIFIER).value
                self.expect(TokenType.PERIOD)
                fields.append(FieldDeclaration(field_type, field_name))
        
        self.expect(TokenType.RBRACE)
        return StructDeclaration(name, fields, methods if methods else None)

    def parse_record(self) -> 'StructDeclaration':
        """Parse record definition (data-only struct)"""
        self.expect(TokenType.RECORD)
        name = self.expect(TokenType.IDENTIFIER).value
        self.struct_names.add(name)
        self.expect(TokenType.LBRACE)

        fields = []
        while self.current_token().type != TokenType.RBRACE:
            field_type = self.parse_type()
            field_name = self.expect(TokenType.IDENTIFIER).value
            self.expect(TokenType.PERIOD)
            fields.append(FieldDeclaration(field_type, field_name))

        self.expect(TokenType.RBRACE)
        return StructDeclaration(name, fields, None)

    def parse_c_block(self) -> CBlock:
        token = self.expect(TokenType.C_BLOCK)
        return CBlock(token.value)
    
    def parse_extern(self) -> 'ExternDeclaration':
        """Parse extern function declaration"""
        self.expect(TokenType.EXTERN)
        self.expect(TokenType.TRACK)
        
        # New syntax: extern track params(name) -> type.
        parameters = []
        if self.current_token().type == TokenType.TYPE_VOID and self.peek_token().type == TokenType.LPAREN:
            self.advance()  # consume void
        elif self.current_token().type != TokenType.LPAREN:
            parameters = self.parse_track_params()
        
        self.expect(TokenType.LPAREN)
        name = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.RPAREN)
        
        # Return type
        self.expect(TokenType.ARROW)
        return_type = self.parse_type()
        
        self.expect(TokenType.PERIOD)
        
        return ExternDeclaration(name, parameters, return_type)
    
    def parse_parameters(self) -> List[Parameter]:
        parameters = []
        
        # Check for void parameter
        if self.current_token().type == TokenType.TYPE_VOID:
            self.advance()
            return parameters
        
        while True:
            param_type = self.parse_type()
            param_name = self.expect(TokenType.IDENTIFIER).value
            parameters.append(Parameter(param_type, param_name))
            
            if self.current_token().type != TokenType.COMMA:
                break
            self.advance()  # Skip comma
        
        return parameters
    
    def parse_type(self) -> str:
        token = self.current_token()
        base_type = None
        
        if token.type == TokenType.TYPE_INT:
            self.advance()
            base_type = "int"
        elif token.type == TokenType.TYPE_DOUBLE:
            self.advance()
            base_type = "double"
        elif token.type == TokenType.TYPE_STRING:
            self.advance()
            base_type = "string"
        elif token.type == TokenType.TYPE_BOOL:
            self.advance()
            base_type = "bool"
        elif token.type == TokenType.TYPE_VOID:
            self.advance()
            # Check if followed by * for void*
            if self.current_token().type == TokenType.MULTIPLY:
                self.advance()
                return "void*"
            return "void"
        elif token.type == TokenType.LIST:
            self.advance()
            # Parse list[T] syntax
            self.expect(TokenType.LBRACKET)
            element_type = self.parse_type()
            self.expect(TokenType.RBRACKET)
            return f"list[{element_type}]"
        elif token.type == TokenType.IDENTIFIER:
            # Struct type (e.g., Window, Point, Person)
            base_type = token.value
            self.advance()
        else:
            raise SyntaxError(f"Expected type, got {token.type.name} at line {token.line}")
        
        # Check for array type: int[5]
        if self.current_token().type == TokenType.LBRACKET:
            self.advance()
            # Array size (for now, just skip it - size is in the syntax)
            size_token = self.current_token()
            if size_token.type == TokenType.INTEGER:
                size = size_token.value
                self.advance()
            else:
                raise SyntaxError(f"Expected array size at line {size_token.line}")
            
            self.expect(TokenType.RBRACKET)
            return f"{base_type}[{size}]"
        
        return base_type
    
    def parse_statement(self) -> Statement:
        token = self.current_token()
        
        # Type inference with let keyword
        if token.type == TokenType.LET:
            return self.parse_let_declaration()
        
        # Variable declaration (built-in types or struct types)
        if token.type in [TokenType.TYPE_INT, TokenType.TYPE_DOUBLE,
                         TokenType.TYPE_STRING, TokenType.TYPE_BOOL,
                         TokenType.LIST]:
            stmt = self.parse_var_declaration()
            self.expect(TokenType.PERIOD)
            return stmt
        
        # Struct type variable declaration (e.g., Point p.)
        elif token.type == TokenType.IDENTIFIER and self.peek_token().type == TokenType.IDENTIFIER:
            stmt = self.parse_var_declaration()
            self.expect(TokenType.PERIOD)
            return stmt
        
        # Return statement
        elif token.type == TokenType.RETURN:
            self.advance()
            value = None
            if self.current_token().type != TokenType.PERIOD:
                value = self.parse_expression()
            self.expect(TokenType.PERIOD)
            return ReturnStatement(value)
        
        # If statement
        elif token.type == TokenType.IF:
            return self.parse_if_statement()
        
        # While statement
        elif token.type == TokenType.WHILE:
            return self.parse_while_statement()
        
        # For statement
        elif token.type == TokenType.FOR:
            return self.parse_for_statement()
        
        # Break statement
        elif token.type == TokenType.BREAK:
            self.advance()
            self.expect(TokenType.PERIOD)
            return BreakStatement()
        
        # Continue statement
        elif token.type == TokenType.CONTINUE:
            self.advance()
            self.expect(TokenType.PERIOD)
            return ContinueStatement()
        
        # Try statement
        elif token.type == TokenType.TRY:
            return self.parse_try_statement()
        
        # Raw C block
        elif token.type == TokenType.C_BLOCK:
            return self.parse_c_block()
        
        # Bracket expression statement: [Backstage sing: "Hello"].
        elif token.type == TokenType.LBRACKET:
            expr = self.parse_expression()
            self.expect(TokenType.PERIOD)
            return ExpressionStatement(expr)
        
        # Assignment or expression statement
        elif token.type == TokenType.IDENTIFIER or token.type == TokenType.THIS:
            # Parse the left-hand side (could be identifier, array access, or struct field access)
            lhs = self.parse_primary()
            
            # Check if it's an assignment
            if self.current_token().type == TokenType.ASSIGN:
                self.expect(TokenType.ASSIGN)
                value = self.parse_expression()
                self.expect(TokenType.PERIOD)
                
                # Handle different assignment types
                if isinstance(lhs, ArrayAccess):
                    return ArrayElementAssignment(lhs, value)
                elif isinstance(lhs, StructFieldAccess):
                    return StructFieldAssignment(lhs.struct_expr, lhs.field, value)
                elif isinstance(lhs, Identifier):
                    return Assignment(lhs.name, value)
                else:
                    raise SyntaxError(f"Invalid assignment target at line {token.line}")
            else:
                # Expression statement (e.g., function call)
                self.expect(TokenType.PERIOD)
                return ExpressionStatement(lhs)
        

        
        else:
            raise SyntaxError(f"Unexpected token in statement: {token.type.name} at line {token.line}")
    
    def parse_let_declaration(self) -> VarDeclaration:
        """Parse let declaration with type inference: let x = 5."""
        self.expect(TokenType.LET)
        name = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.ASSIGN)
        value = self.parse_expression()
        self.expect(TokenType.PERIOD)
        
        # Type will be inferred during type checking
        return VarDeclaration(type=None, name=name, value=value)
    
    def parse_var_declaration(self) -> VarDeclaration:
        base_type = self.parse_type()
        name = self.expect(TokenType.IDENTIFIER).value
        
        # Check for C-style array declaration: int name[5]
        var_type = base_type
        if self.current_token().type == TokenType.LBRACKET:
            self.advance()
            size_token = self.current_token()
            if size_token.type == TokenType.INTEGER:
                size = size_token.value
                self.advance()
            else:
                raise SyntaxError(f"Expected array size at line {size_token.line}")
            self.expect(TokenType.RBRACKET)
            var_type = f"{base_type}[{size}]"
        
        value = None
        if self.current_token().type == TokenType.ASSIGN:
            self.advance()
            value = self.parse_expression()
        
        return VarDeclaration(var_type, name, value)
    
    def parse_if_statement(self) -> IfStatement:
        self.expect(TokenType.IF)
        condition = self.parse_expression()
        self.expect(TokenType.LBRACE)
        
        then_body = []
        while self.current_token().type != TokenType.RBRACE:
            then_body.append(self.parse_statement())
        self.expect(TokenType.RBRACE)
        
        else_body = None
        if self.current_token().type == TokenType.ELSE:
            self.advance()
            self.expect(TokenType.LBRACE)
            else_body = []
            while self.current_token().type != TokenType.RBRACE:
                else_body.append(self.parse_statement())
            self.expect(TokenType.RBRACE)
        
        # Compound statements may be terminated with a period: }.
        if self.current_token().type == TokenType.PERIOD:
            self.advance()
        return IfStatement(condition, then_body, else_body)
    
    def parse_while_statement(self) -> WhileStatement:
        self.expect(TokenType.WHILE)
        condition = self.parse_expression()
        self.expect(TokenType.LBRACE)
        
        body = []
        while self.current_token().type != TokenType.RBRACE:
            body.append(self.parse_statement())
        self.expect(TokenType.RBRACE)
        
        if self.current_token().type == TokenType.PERIOD:
            self.advance()
        return WhileStatement(condition, body)
    
    def parse_for_statement(self):
        self.expect(TokenType.FOR)
        variable = self.expect(TokenType.IDENTIFIER).value
        self.expect(TokenType.IN)
        
        first = self.parse_expression()
        
        # Range loop: for i in start..end  vs iterable loop: for x in xs
        if self.current_token().type == TokenType.RANGE:
            self.advance()
            end = self.parse_expression()
            iterable = None
        else:
            end = None
            iterable = first
        
        self.expect(TokenType.LBRACE)
        body = []
        while self.current_token().type != TokenType.RBRACE:
            body.append(self.parse_statement())
        self.expect(TokenType.RBRACE)
        
        if self.current_token().type == TokenType.PERIOD:
            self.advance()
        if iterable is not None:
            return ForInStatement(variable, iterable, body)
        return ForStatement(variable, first, end, body)
    
    def parse_try_statement(self) -> TryStatement:
        self.expect(TokenType.TRY)
        self.expect(TokenType.LBRACE)
        
        try_body = []
        while self.current_token().type != TokenType.RBRACE:
            try_body.append(self.parse_statement())
        self.expect(TokenType.RBRACE)
        
        catch_var = None
        catch_body = None
        if self.current_token().type == TokenType.CATCH:
            self.advance()
            catch_var = self.expect(TokenType.IDENTIFIER).value
            self.expect(TokenType.LBRACE)
            catch_body = []
            while self.current_token().type != TokenType.RBRACE:
                catch_body.append(self.parse_statement())
            self.expect(TokenType.RBRACE)
        
        finally_body = None
        if self.current_token().type == TokenType.FINALLY:
            self.advance()
            self.expect(TokenType.LBRACE)
            finally_body = []
            while self.current_token().type != TokenType.RBRACE:
                finally_body.append(self.parse_statement())
            self.expect(TokenType.RBRACE)
        
        if self.current_token().type == TokenType.PERIOD:
            self.advance()
        return TryStatement(try_body, catch_var, catch_body, finally_body)
    
    def parse_expression(self) -> Expression:
        return self.parse_logical_or()
    
    def parse_logical_or(self) -> Expression:
        left = self.parse_logical_and()
        
        while self.current_token().type == TokenType.OR:
            op = self.advance().value
            right = self.parse_logical_and()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_logical_and(self) -> Expression:
        left = self.parse_equality()
        
        while self.current_token().type == TokenType.AND:
            op = self.advance().value
            right = self.parse_equality()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_equality(self) -> Expression:
        left = self.parse_comparison()
        
        while self.current_token().type in [TokenType.EQUAL, TokenType.NOT_EQUAL]:
            op = self.advance().value
            right = self.parse_comparison()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_comparison(self) -> Expression:
        left = self.parse_addition()
        
        while self.current_token().type in [TokenType.LESS_THAN, TokenType.LESS_EQUAL,
                                            TokenType.GREATER_THAN, TokenType.GREATER_EQUAL]:
            op = self.advance().value
            right = self.parse_addition()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_addition(self) -> Expression:
        left = self.parse_multiplication()
        
        while self.current_token().type in [TokenType.PLUS, TokenType.MINUS]:
            op = self.advance().value
            right = self.parse_multiplication()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_multiplication(self) -> Expression:
        left = self.parse_unary()
        
        while self.current_token().type in [TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO]:
            op = self.advance().value
            right = self.parse_unary()
            left = BinaryOp(left, op, right)
        
        return left
    
    def parse_unary(self) -> Expression:
        if self.current_token().type == TokenType.NOT:
            op = self.advance().value
            operand = self.parse_unary()
            return UnaryOp(op, operand)
        elif self.current_token().type == TokenType.MINUS:
            op = self.advance().value
            operand = self.parse_unary()
            return UnaryOp(op, operand)
        
        return self.parse_primary()
    
    def parse_primary(self) -> Expression:
        token = self.current_token()
        
        # Bracket expressions: [Object method: args] or [1, 2, 3]
        if token.type == TokenType.LBRACKET:
            return self.parse_bracket_expr()
        
        # Literals
        if token.type == TokenType.INTEGER:
            self.advance()
            return Literal("int", token.value)
        
        elif token.type == TokenType.DOUBLE:
            self.advance()
            return Literal("double", token.value)
        
        elif token.type == TokenType.STRING:
            self.advance()
            return Literal("string", token.value)

        elif token.type == TokenType.CHAR:
            self.advance()
            return Literal("char", token.value)
        
        elif token.type in [TokenType.TRUE, TokenType.FALSE]:
            self.advance()
            return Literal("bool", token.value)
        
        # this keyword (in methods)
        elif token.type == TokenType.THIS:
            self.advance()
            
            # Check for field access: this.field
            if (self.current_token().type == TokenType.PERIOD and 
                self.peek_token().type == TokenType.IDENTIFIER and
                self.current_token().line == self.peek_token().line):
                self.advance()  # Skip period
                field = self.expect(TokenType.IDENTIFIER).value
                return self.parse_postfix(
                    StructFieldAccess(Identifier("this"), field), f"this.{field}")
            
            return self.parse_postfix(Identifier("this"), "this")
        
        # Identifier (variable, function call, or start of postfix chain)
        elif token.type == TokenType.IDENTIFIER:
            name = self.advance().value
            return self.parse_postfix(Identifier(name), name)
        
        # Parenthesized expression
        elif token.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return expr
        
        else:
            raise SyntaxError(f"Unexpected token in expression: {token.type.name} at line {token.line}")
    
    def parse_arguments(self) -> List[Expression]:
        args = []
        args.append(self.parse_expression())
        
        while self.current_token().type == TokenType.COMMA:
            self.advance()
            args.append(self.parse_expression())
        
        return args
    
    def parse_bracket_expr(self) -> Expression:
        """Parse bracket expression: [Object method: args], [functionName args], or [1, 2, 3]"""
        self.expect(TokenType.LBRACKET)
        
        # Check if this is a method call: [Identifier Identifier : ...]
        if (self.current_token().type == TokenType.IDENTIFIER and
            self.peek_token().type == TokenType.IDENTIFIER):
            # This is a bracket method call
            obj_name = self.advance().value
            method_name = self.advance().value
            
            args = []
            if self.current_token().type == TokenType.COLON:
                self.advance()  # consume ':'
                if self.current_token().type != TokenType.RBRACKET:
                    args = self.parse_arguments()
            
            self.expect(TokenType.RBRACKET)
            return FunctionCall(method_name, args, is_method=True, object=obj_name)
        
        # Check if this is a function call: [functionName args...]
        # (`[name, ...]` is an array literal that starts with a variable, not a call.)
        if (self.current_token().type == TokenType.IDENTIFIER and
                self.peek_token().type != TokenType.COMMA):
            func_name = self.advance().value
            
            # Parse arguments if present
            args = []
            if self.current_token().type != TokenType.RBRACKET:
                args.append(self.parse_expression())
                while self.current_token().type == TokenType.COMMA:
                    self.advance()
                    if self.current_token().type != TokenType.RBRACKET:
                        args.append(self.parse_expression())
            
            self.expect(TokenType.RBRACKET)
            return FunctionCall(func_name, args)
        
        # Otherwise it's an array literal
        elements = []
        if self.current_token().type != TokenType.RBRACKET:
            elements.append(self.parse_expression())
            
            while self.current_token().type == TokenType.COMMA:
                self.advance()
                if self.current_token().type == TokenType.RBRACKET:
                    break  # Trailing comma
                elements.append(self.parse_expression())
        
        self.expect(TokenType.RBRACKET)
        return ArrayLiteral(elements)
    
    def parse_postfix(self, expr: Expression, src_name: Optional[str]) -> Expression:
        """Parse postfix operators: indexing, member access, calls.
        src_name is the dotted source path (e.g. 'p.tags') used as the
        object name for method calls, or None when not representable."""
        while True:
            tok = self.current_token()

            # Function/constructor call: name(args) — only on bare identifiers
            if tok.type == TokenType.LPAREN and isinstance(expr, Identifier):
                self.advance()
                args = []
                if self.current_token().type != TokenType.RPAREN:
                    args = self.parse_arguments()
                self.expect(TokenType.RPAREN)
                if expr.name in self.struct_names:
                    return ConstructorCall(expr.name, args)
                return FunctionCall(expr.name, args)

            # Indexing: expr[i] (also handles chained arr[0][1])
            if tok.type == TokenType.LBRACKET:
                expr = self.parse_array_indexing(expr)
                src_name = None
                continue

            # Member access / method call: expr.member or expr.method(args)
            if (tok.type == TokenType.PERIOD and
                self.peek_token().type == TokenType.IDENTIFIER and
                tok.line == self.peek_token().line):
                self.advance()
                member = self.expect(TokenType.IDENTIFIER).value
                if self.current_token().type == TokenType.LPAREN:
                    self.advance()
                    args = []
                    if self.current_token().type != TokenType.RPAREN:
                        args = self.parse_arguments()
                    self.expect(TokenType.RPAREN)
                    obj = self._postfix_source_name(expr, src_name)
                    if obj is None:
                        raise SyntaxError(
                            f"Cannot call method on complex expression at line {tok.line}")
                    return FunctionCall(member, args, is_method=True, object=obj)
                expr = StructFieldAccess(expr, member)
                if src_name is not None:
                    src_name = f"{src_name}.{member}"
                continue

            return expr

    def _postfix_source_name(self, expr: Expression, src_name) -> Optional[str]:
        """Recover a dotted source name for a postfix expression."""
        if src_name is not None:
            return src_name
        if isinstance(expr, Identifier):
            return expr.name
        if isinstance(expr, StructFieldAccess):
            base = self._postfix_source_name(expr.struct_expr, None)
            if base is not None:
                return f"{base}.{expr.field}"
        return None

    def parse_array_indexing(self, array_expr: Expression) -> ArrayAccess:
        """Parse array indexing: arr[index]"""
        self.expect(TokenType.LBRACKET)
        index = self.parse_expression()
        self.expect(TokenType.RBRACKET)
        
        # Handle chained indexing: arr[0][1]
        if self.current_token().type == TokenType.LBRACKET:
            return self.parse_array_indexing(ArrayAccess(array_expr, index))
        
        return ArrayAccess(array_expr, index)


def parse_era_source(source: str) -> Program:
    """Convenience function to lex and parse Era source code"""
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()
