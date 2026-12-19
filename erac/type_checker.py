"""
Era Language Type Checker
Performs semantic analysis and type checking on the AST
"""

from dataclasses import dataclass
from typing import Dict, Optional, List
from erac.parser import *


class TypeError(Exception):
    """Type checking error"""
    pass


@dataclass
class Symbol:
    """Symbol table entry"""
    name: str
    type: str
    line: int
    is_function: bool = False
    param_types: Optional[List[str]] = None
    return_type: Optional[str] = None


class SymbolTable:
    """Symbol table for tracking variables and functions"""
    
    def __init__(self):
        self.scopes: List[Dict[str, Symbol]] = [{}]  # Stack of scopes
        self.current_era: Optional[str] = None
    
    def enter_scope(self):
        """Enter a new scope (function, block, etc.)"""
        self.scopes.append({})
    
    def exit_scope(self):
        """Exit current scope"""
        if len(self.scopes) > 1:
            self.scopes.pop()
    
    def declare(self, symbol: Symbol):
        """Declare a symbol in the current scope"""
        current_scope = self.scopes[-1]
        if symbol.name in current_scope:
            raise TypeError(
                f"Variable '{symbol.name}' already declared in this scope at line {symbol.line}"
            )
        current_scope[symbol.name] = symbol
    
    def lookup(self, name: str) -> Optional[Symbol]:
        """Look up a symbol in all scopes (from innermost to outermost)"""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None
    
    def lookup_function(self, era_name: str, func_name: str) -> Optional[Symbol]:
        """Look up a function in a specific era"""
        full_name = f"{era_name}.{func_name}"
        return self.lookup(full_name)


class TypeChecker:
    """Type checker for Era programs"""
    
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_function_return_type: Optional[str] = None
        self.errors: List[str] = []
        self.structs: Dict[str, Dict[str, str]] = {}  # struct_name -> {field_name: field_type}
        self.struct_methods: Dict[str, Dict[str, tuple]] = {}  # struct_name -> {method_name: (param_types, return_type)}
    
    def check_program(self, program: Program) -> List[str]:
        """Type check entire program and return list of errors"""
        self.errors = []
        
        try:
            # First pass: collect all function signatures
            for era in program.eras:
                self.collect_era_functions(era)
            
            # Second pass: type check function bodies
            for era in program.eras:
                self.check_era(era)
        
        except TypeError as e:
            self.errors.append(str(e))
        
        return self.errors
    
    def collect_era_functions(self, era: EraDeclaration):
        """Collect all function signatures in an era"""
        self.symbol_table.current_era = era.name
        
        for item in era.body:
            if isinstance(item, TrackDeclaration):
                # Register function
                param_types = [p.type for p in item.parameters]
                symbol = Symbol(
                    name=f"{era.name}.{item.name}",
                    type="function",
                    line=0,  # We don't track line numbers in AST yet
                    is_function=True,
                    param_types=param_types,
                    return_type=item.return_type
                )
                self.symbol_table.declare(symbol)
            elif isinstance(item, ExternDeclaration):
                # Register extern function
                param_types = [p.type for p in item.parameters]
                symbol = Symbol(
                    name=f"{era.name}.{item.name}",
                    type="function",
                    line=0,
                    is_function=True,
                    param_types=param_types,
                    return_type=item.return_type
                )
                self.symbol_table.declare(symbol)
    
    def check_era(self, era: EraDeclaration):
        """Type check an era"""
        self.symbol_table.current_era = era.name
        
        # First collect struct definitions
        for item in era.body:
            if isinstance(item, StructDeclaration):
                self.register_struct(item)
        
        # Check global variables
        for item in era.body:
            if isinstance(item, VarDeclaration):
                self.check_var_declaration(item)
        
        # Check functions
        for item in era.body:
            if isinstance(item, TrackDeclaration):
                self.check_track(item, era.name)
    
    def check_track(self, track: TrackDeclaration, era_name: str):
        """Type check a function"""
        self.symbol_table.enter_scope()
        self.current_function_return_type = track.return_type
        
        # Add parameters to scope
        for param in track.parameters:
            symbol = Symbol(
                name=param.name,
                type=param.type,
                line=0
            )
            try:
                self.symbol_table.declare(symbol)
            except TypeError as e:
                self.errors.append(str(e))
        
        # Check function body
        for stmt in track.body:
            self.check_statement(stmt)
        
        self.symbol_table.exit_scope()
        self.current_function_return_type = None
    
    def check_statement(self, stmt: Statement):
        """Type check a statement"""
        if isinstance(stmt, VarDeclaration):
            self.check_var_declaration(stmt)
        
        elif isinstance(stmt, Assignment):
            self.check_assignment(stmt)
        
        elif isinstance(stmt, StructFieldAssignment):
            self.check_struct_field_assignment(stmt)
        
        elif isinstance(stmt, ReturnStatement):
            self.check_return(stmt)
        
        elif isinstance(stmt, CBlock):
            # Raw C code is emitted verbatim; no Era-level checks
            return
        
        elif isinstance(stmt, IfStatement):
            self.check_if(stmt)
        
        elif isinstance(stmt, WhileStatement):
            self.check_while(stmt)
        
        elif isinstance(stmt, ForStatement):
            self.check_for(stmt)
        
        elif isinstance(stmt, ForInStatement):
            self.check_for_in(stmt)
        
        elif isinstance(stmt, ExpressionStatement):
            self.check_expression(stmt.expression)
    
    def infer_decl_type(self, expr) -> Optional[str]:
        """Best-effort type inference for `let` declarations."""
        if expr is None:
            return None
        if isinstance(expr, Literal):
            if expr.type == "char":
                return "string"
            return expr.type
        if isinstance(expr, ArrayLiteral):
            if not expr.elements:
                return "list[int]"
            elem = self.infer_decl_type(expr.elements[0])
            return f"list[{elem or 'int'}]"
        if isinstance(expr, Identifier):
            symbol = self.symbol_table.lookup(expr.name)
            return symbol.type if symbol else None
        if isinstance(expr, FunctionCall):
            t = self.check_function_call(expr)
            return t
        if isinstance(expr, ArrayAccess):
            return self.check_array_access(expr)
        if isinstance(expr, BinaryOp):
            # string concatenation produces string; numeric ops stay numeric
            lt = self.check_expression(expr.left)
            rt = self.check_expression(expr.right)
            if expr.operator == '+' and (lt == 'string' or rt == 'string'):
                return 'string'
            if lt == 'double' or rt == 'double':
                return 'double'
            return 'int'
        return self.check_expression(expr)

    def check_var_declaration(self, var_decl: VarDeclaration):
        """Type check variable declaration"""
        # `let` declarations carry type=None — infer from the initializer
        declared_type = var_decl.type
        if declared_type is None and var_decl.value is not None:
            declared_type = self.infer_decl_type(var_decl.value) or "int"
            var_decl.type = declared_type

        # Declare the variable
        symbol = Symbol(
            name=var_decl.name,
            type=declared_type,
            line=0
        )
        try:
            self.symbol_table.declare(symbol)
        except TypeError as e:
            self.errors.append(str(e))
        
        # Check initializer type matches declaration
        if var_decl.value:
            value_type = self.check_expression(var_decl.value)
            if value_type and not self.types_compatible(var_decl.type, value_type):
                self.errors.append(
                    f"Type mismatch: cannot assign '{value_type}' to variable "
                    f"'{var_decl.name}' of type '{var_decl.type}'"
                )
    
    def check_assignment(self, assign: Assignment):
        """Type check assignment"""
        # Look up variable
        symbol = self.symbol_table.lookup(assign.name)
        if not symbol:
            self.errors.append(f"Undefined variable: '{assign.name}'")
            return
        
        # Check value type
        value_type = self.check_expression(assign.value)
        if value_type and not self.types_compatible(symbol.type, value_type):
            self.errors.append(
                f"Type mismatch: cannot assign '{value_type}' to variable "
                f"'{assign.name}' of type '{symbol.type}'"
            )
    
    def check_return(self, ret: ReturnStatement):
        """Type check return statement"""
        if ret.value:
            return_type = self.check_expression(ret.value)
            if return_type and self.current_function_return_type:
                if not self.types_compatible(self.current_function_return_type, return_type):
                    self.errors.append(
                        f"Type mismatch: returning '{return_type}' from function "
                        f"with return type '{self.current_function_return_type}'"
                    )
    
    def check_if(self, if_stmt: IfStatement):
        """Type check if statement"""
        cond_type = self.check_expression(if_stmt.condition)
        if cond_type and cond_type != "bool":
            self.errors.append(
                f"Type mismatch: if condition must be 'bool', got '{cond_type}'"
            )
        
        for stmt in if_stmt.then_body:
            self.check_statement(stmt)
        
        if if_stmt.else_body:
            for stmt in if_stmt.else_body:
                self.check_statement(stmt)
    
    def check_while(self, while_stmt: WhileStatement):
        """Type check while statement"""
        cond_type = self.check_expression(while_stmt.condition)
        if cond_type and cond_type != "bool":
            self.errors.append(
                f"Type mismatch: while condition must be 'bool', got '{cond_type}'"
            )
        
        for stmt in while_stmt.body:
            self.check_statement(stmt)
    
    def check_for(self, for_stmt: ForStatement):
        """Type check for statement"""
        self.symbol_table.enter_scope()
        
        # Declare loop variable as int (for range-based loops)
        symbol = Symbol(name=for_stmt.variable, type="int", line=0)
        try:
            self.symbol_table.declare(symbol)
        except TypeError as e:
            self.errors.append(str(e))
        
        # Check range expressions
        start_type = self.check_expression(for_stmt.start)
        end_type = self.check_expression(for_stmt.end)
        
        if start_type and start_type != "int":
            self.errors.append(f"Range start must be 'int', got '{start_type}'")
        if end_type and end_type != "int":
            self.errors.append(f"Range end must be 'int', got '{end_type}'")
        
        for stmt in for_stmt.body:
            self.check_statement(stmt)
        
        self.symbol_table.exit_scope()
    
    def check_for_in(self, for_stmt: ForInStatement):
        """Type check iterable for-in loop"""
        self.symbol_table.enter_scope()
        
        iter_type = self.check_expression(for_stmt.iterable)
        elem_type = None
        if isinstance(iter_type, str) and iter_type.startswith("list["):
            elem_type = iter_type[5:-1]
        elif isinstance(iter_type, str) and '[' in iter_type:
            elem_type = iter_type.split('[')[0]
        else:
            self.errors.append(
                f"Cannot iterate over type '{iter_type}' (expected list[T] or array)"
            )
        
        symbol = Symbol(name=for_stmt.variable, type=elem_type or "int", line=0)
        try:
            self.symbol_table.declare(symbol)
        except TypeError as e:
            self.errors.append(str(e))
        
        for stmt in for_stmt.body:
            self.check_statement(stmt)
        
        self.symbol_table.exit_scope()
    
    def check_expression(self, expr: Expression) -> Optional[str]:
        """Type check expression and return its type"""
        if isinstance(expr, Literal):
            # Char literals are single-character strings in Era
            if expr.type == "char":
                return "string"
            return expr.type
        
        elif isinstance(expr, Identifier):
            symbol = self.symbol_table.lookup(expr.name)
            if not symbol:
                self.errors.append(f"Undefined variable: '{expr.name}'")
                return None
            return symbol.type
        
        elif isinstance(expr, ArrayLiteral):
            return self.check_array_literal(expr)
        
        elif isinstance(expr, ArrayAccess):
            return self.check_array_access(expr)
        
        elif isinstance(expr, StructFieldAccess):
            return self.check_struct_field_access(expr)
        
        elif isinstance(expr, BinaryOp):
            return self.check_binary_op(expr)
        
        elif isinstance(expr, UnaryOp):
            return self.check_unary_op(expr)
        
        elif isinstance(expr, FunctionCall):
            return self.check_function_call(expr)
        elif isinstance(expr, ConstructorCall):
            return self.check_constructor_call(expr)
        
        return None
    
    def check_binary_op(self, binop: BinaryOp) -> Optional[str]:
        """Type check binary operation"""
        left_type = self.check_expression(binop.left)
        right_type = self.check_expression(binop.right)
        
        if not left_type or not right_type:
            return None
        
        op = binop.operator
        
        # Arithmetic operators
        if op in ['+', '-', '*', '/', '%']:
            # String concatenation
            if op == '+' and (left_type == "string" or right_type == "string"):
                return "string"
            
            # Numeric operations
            if left_type in ['int', 'double'] and right_type in ['int', 'double']:
                # Result is double if either operand is double
                return "double" if (left_type == "double" or right_type == "double") else "int"
            
            self.errors.append(
                f"Type mismatch: operator '{op}' cannot be applied to "
                f"'{left_type}' and '{right_type}'"
            )
            return None
        
        # Comparison operators
        elif op in ['==', '!=', '<', '<=', '>', '>=']:
            if self.types_compatible(left_type, right_type):
                return "bool"
            self.errors.append(
                f"Type mismatch: cannot compare '{left_type}' with '{right_type}'"
            )
            return "bool"
        
        # Logical operators
        elif op in ['and', 'or']:
            if left_type != "bool" or right_type != "bool":
                self.errors.append(
                    f"Type mismatch: logical operator '{op}' requires bool operands, "
                    f"got '{left_type}' and '{right_type}'"
                )
            return "bool"
        
        return None
    
    def check_unary_op(self, unop: UnaryOp) -> Optional[str]:
        """Type check unary operation"""
        operand_type = self.check_expression(unop.operand)
        
        if unop.operator == 'not':
            if operand_type != "bool":
                self.errors.append(
                    f"Type mismatch: 'not' operator requires bool, got '{operand_type}'"
                )
            return "bool"
        
        elif unop.operator == '-':
            if operand_type not in ['int', 'double']:
                self.errors.append(
                    f"Type mismatch: unary '-' requires numeric type, got '{operand_type}'"
                )
            return operand_type
        
        return None
    
    def check_function_call(self, call: FunctionCall) -> Optional[str]:
        """Type check function call"""

        
        # Backstage functions
        if call.is_method and call.object == "Backstage":
            return self.check_backstage_call(call)
        
        # list[T] variables (and struct fields) support .push/.set/.len/etc.
        if call.is_method:
            obj_type = self._resolve_object_type(call.object)
            if isinstance(obj_type, str) and obj_type.startswith("list["):
                elem_type = obj_type[5:-1]
                if call.name == "push":
                    if len(call.arguments) != 1:
                        self.errors.append(
                            f"List method 'push' expects 1 argument, got {len(call.arguments)}"
                        )
                    else:
                        arg_type = self.check_expression(call.arguments[0])
                        if arg_type and not self.types_compatible(elem_type, arg_type):
                            self.errors.append(
                                f"Type mismatch in list.push argument: "
                                f"expected '{elem_type}', got '{arg_type}'"
                            )
                    return "void"
                elif call.name == "set":
                    if len(call.arguments) != 2:
                        self.errors.append(
                            f"List method 'set' expects 2 arguments, got {len(call.arguments)}"
                        )
                    else:
                        idx_t = self.check_expression(call.arguments[0])
                        val_t = self.check_expression(call.arguments[1])
                        if idx_t and idx_t != "int":
                            self.errors.append(f"List index must be 'int', got '{idx_t}'")
                        if val_t and not self.types_compatible(elem_type, val_t):
                            self.errors.append(
                                f"Type mismatch in list.set value: "
                                f"expected '{elem_type}', got '{val_t}'"
                            )
                    return "void"
                elif call.name == "remove":
                    if len(call.arguments) != 1:
                        self.errors.append(
                            f"List method 'remove' expects 1 argument, got {len(call.arguments)}"
                        )
                    else:
                        idx_t = self.check_expression(call.arguments[0])
                        if idx_t and idx_t != "int":
                            self.errors.append(f"List index must be 'int', got '{idx_t}'")
                    return elem_type
                elif call.name == "pop":
                    if call.arguments:
                        self.errors.append("List method 'pop' expects 0 arguments")
                    return elem_type
                elif call.name == "len":
                    if call.arguments:
                        self.errors.append("List method 'len' expects 0 arguments")
                    return "int"
                elif call.name == "clear":
                    if call.arguments:
                        self.errors.append("List method 'clear' expects 0 arguments")
                    return "void"
                else:
                    self.errors.append(
                        f"List '{obj_type}' has no method '{call.name}' "
                        f"(available: push, pop, set, remove, len, clear)"
                    )
                    return None

        # Method call on struct instance (e.g., p.setX(10))
        if call.is_method:
            # Check if object is a variable/field with struct type
            obj_type = self._resolve_object_type(call.object)
            if obj_type and obj_type in self.struct_methods:
                # It's a method call on a struct
                struct_type = obj_type
                if struct_type in self.struct_methods and call.name in self.struct_methods[struct_type]:
                    param_types, return_type = self.struct_methods[struct_type][call.name]
                    
                    # Check argument count
                    if len(call.arguments) != len(param_types):
                        self.errors.append(
                            f"Method '{struct_type}.{call.name}' expects {len(param_types)} arguments, "
                            f"got {len(call.arguments)}"
                        )
                        return return_type
                    
                    # Check argument types
                    for i, (arg, expected_type) in enumerate(zip(call.arguments, param_types)):
                        arg_type = self.check_expression(arg)
                        if arg_type and not self.types_compatible(expected_type, arg_type):
                            self.errors.append(
                                f"Type mismatch in argument {i+1} of method '{call.name}': "
                                f"expected '{expected_type}', got '{arg_type}'"
                            )
                    
                    return return_type
                else:
                    self.errors.append(f"Struct '{struct_type}' has no method '{call.name}'")
                    return None
            
            # Otherwise it's a module function call
            func_name = f"{call.object}.{call.name}"
        else:
            func_name = f"{self.symbol_table.current_era}.{call.name}"
        
        symbol = self.symbol_table.lookup(func_name)
        if not symbol:
            # Treat as external (e.g., provided via C block) returning int
            return "int"
        
        # Check argument count
        if len(call.arguments) != len(symbol.param_types):
            self.errors.append(
                f"Function '{call.name}' expects {len(symbol.param_types)} arguments, "
                f"got {len(call.arguments)}"
            )
            return symbol.return_type
        
        # Check argument types
        for i, (arg, expected_type) in enumerate(zip(call.arguments, symbol.param_types)):
            arg_type = self.check_expression(arg)
            if arg_type and not self.types_compatible(expected_type, arg_type):
                self.errors.append(
                    f"Type mismatch in argument {i+1} of function '{call.name}': "
                    f"expected '{expected_type}', got '{arg_type}'"
                )
        
        return symbol.return_type
    
    def _resolve_object_type(self, name) -> Optional[str]:
        """Resolve the type of a method-call object, including dotted
        paths like 'p.tags' (struct fields) and 'this.field'."""
        if not isinstance(name, str):
            return None
        if name == "this":
            sym = self.symbol_table.lookup("this")
            return sym.type if sym else None
        parts = name.split(".")
        if parts[0] == "this":
            # Inside methods 'this' is the struct pointer; field type lookup
            # needs the enclosing struct — not tracked, so best-effort None.
            return None
        sym = self.symbol_table.lookup(parts[0])
        t = sym.type if sym else None
        for part in parts[1:]:
            if t in self.structs and part in self.structs[t]:
                t = self.structs[t][part]
            else:
                return None
        return t

    def check_backstage_call(self, call: FunctionCall) -> Optional[str]:
        """Type check Backstage library call"""
        # Variadic functions (can take any number of arguments)
        if call.name in ["sing", "log"]:
            for arg in call.arguments:
                self.check_expression(arg)
            return "void"
            
        backstage_funcs = {
            "input": (["string"], "string"),
            "parseInt": (["string"], "int"),
            "parseDouble": (["string"], "double"),
            "readFile": (["string"], "string"),
            "writeFile": (["string", "string"], "void"),
            "now": ([], "string"),
            "argv": (["int"], "string"),
            "argc": ([], "int"),
            "system": (["string"], "int"),
            "gc_stats": ([], "void"),
            "gc_collect": ([], "void"),
            # Strings
            "length": (["string"], "int"),
            "substring": (["string", "int", "int"], "string"),
            "toUpper": (["string"], "string"),
            "toLower": (["string"], "string"),
            "split": (["string", "string", "int"], "string"),
            "splitAll": (["string", "string"], "list[string]"),
            "contains": (["string", "string"], "bool"),
            # String helpers
            "trim": (["string"], "string"),
            "startsWith": (["string", "string"], "bool"),
            "endsWith": (["string", "string"], "bool"),
            "replace": (["string", "string", "string"], "string"),
            # Daemon / system support
            "env": (["string"], "string"),
            "sleep": (["int"], "void"),
            "sleepMs": (["int"], "void"),
            "monoNow": ([], "double"),
            "fileExists": (["string"], "bool"),
            "makeDir": (["string"], "bool"),
            "removeFile": (["string"], "bool"),
            "renameFile": (["string", "string"], "bool"),
            "listDir": (["string"], "string"),
            "getpid": ([], "int"),
            "kill": (["int", "int"], "int"),
            "geteuid": ([], "int"),
            "execCapture": (["string"], "string"),
            "jsonGet": (["string", "string"], "string"),
            "jsonKeys": (["string", "string"], "list[string]"),
            "jsonEscape": (["string"], "string"),
            "regexMatch": (["string", "string"], "bool"),
            "epochNow": ([], "double"),
            "epochSec": ([], "int"),
            "localHour": ([], "int"),
            "fileSize": (["string"], "int"),
            "isDir": (["string"], "bool"),
            "readLink": (["string"], "string"),
            "environGet": (["int", "string"], "string"),
            "warmFile": (["string", "int"], "int"),
            "glob": (["string"], "list[string]"),
            "words": (["string"], "list[string]"),
            "installTermHandler": ([], "void"),
            "termRequested": ([], "int"),
            "getPriority": (["int"], "int"),
            "setPriority": (["int", "int"], "int"),
            "toInt": (["double"], "int"),
            "toDouble": (["int"], "double"),
            "toString": (["int"], "string"),
            "toStringD": (["double"], "string"),
            "fileAtime": (["string"], "double"),
            "fileMtime": (["string"], "double"),
            "isLink": (["string"], "bool"),
            "makeSymlink": (["string", "string"], "int"),
            "loadAvg": ([], "double"),
            "fileUid": (["string"], "int"),
            "toLower": (["string"], "string"),
            "procCmdline": (["int"], "string"),
            # Math
            "sqrt": (["double"], "double"),
            "pow": (["double", "double"], "double"),
            "abs": (["int"], "int"),
            "random": (["int", "int"], "int"),
        }
        
        if call.name not in backstage_funcs:
            self.errors.append(f"Unknown Backstage function: '{call.name}'")
            return None
        
        param_types, return_type = backstage_funcs[call.name]
        
        # Check arguments
        if len(call.arguments) != len(param_types):
            self.errors.append(
                f"Backstage.{call.name} expects {len(param_types)} arguments, "
                f"got {len(call.arguments)}"
            )
        else:
            for i, (arg, expected_type) in enumerate(zip(call.arguments, param_types)):
                arg_type = self.check_expression(arg)
                if arg_type and not self.types_compatible(expected_type, arg_type):
                    self.errors.append(
                        f"Type mismatch in Backstage.{call.name} argument {i+1}: "
                        f"expected '{expected_type}', got '{arg_type}'"
                    )
        
        return return_type
    
    def check_array_literal(self, arr_lit: ArrayLiteral) -> Optional[str]:
        """Type check array literal"""
        if not arr_lit.elements:
            # Empty array - type can't be inferred
            return "array[unknown]"
        
        # Check all elements and ensure they have the same type
        first_type = self.check_expression(arr_lit.elements[0])
        if not first_type:
            return None
        
        for i, elem in enumerate(arr_lit.elements[1:], 1):
            elem_type = self.check_expression(elem)
            if elem_type and not self.types_compatible(first_type, elem_type):
                self.errors.append(
                    f"Array literal has mixed types: element 0 is '{first_type}', "
                    f"but element {i} is '{elem_type}'"
                )
        
        # Return array type with size
        return f"{first_type}[{len(arr_lit.elements)}]"
    
    def check_array_access(self, arr_access: ArrayAccess) -> Optional[str]:
        """Type check array access"""
        # Check array type
        array_type = self.check_expression(arr_access.array)
        if not array_type:
            return None
        
        # list[T] element access returns T
        if isinstance(array_type, str) and array_type.startswith("list["):
            return array_type[5:-1]

        # Ensure it's actually an array
        if '[' not in array_type:
            self.errors.append(
                f"Cannot index non-array type '{array_type}'"
            )
            return None
        
        # Check index type
        index_type = self.check_expression(arr_access.index)
        if index_type and index_type != "int":
            self.errors.append(
                f"Array index must be 'int', got '{index_type}'"
            )
        
        # Extract element type from array type: int[5] -> int
        base_type = array_type.split('[')[0]
        return base_type
    
    def types_compatible(self, expected: str, actual: str) -> bool:
        """Check if two types are compatible"""
        if expected == actual:
            return True
        
        # Allow int -> double promotion
        if expected == "double" and actual == "int":
            return True
        
        # list[T] is compatible with an array literal of T (e.g. list[int] = [1,2,3])
        if (isinstance(expected, str) and expected.startswith("list[")
                and isinstance(actual, str) and not actual.startswith("list[")
                and '[' in actual):
            elem = expected[5:-1]
            act_base = actual.split('[')[0]
            return self.types_compatible(elem, act_base)

        # Array type compatibility
        if isinstance(expected, str) and isinstance(actual, str) \
                and '[' in expected and '[' in actual:
            # For now, just check base types match
            exp_base = expected.split('[')[0]
            act_base = actual.split('[')[0]
            return self.types_compatible(exp_base, act_base)
        
        return False
    
    def register_struct(self, struct: StructDeclaration):
        """Register a struct definition with fields and methods"""
        if struct.name in self.structs:
            self.errors.append(f"Struct '{struct.name}' already defined")
            return
        
        # Register fields
        fields = {}
        for field in struct.fields:
            if field.name in fields:
                self.errors.append(f"Duplicate field '{field.name}' in struct '{struct.name}'")
            fields[field.name] = field.type
        
        self.structs[struct.name] = fields
        
        # Register methods
        if struct.methods:
            methods = {}
            for method in struct.methods:
                param_types = [param.type for param in method.parameters]
                methods[method.name] = (param_types, method.return_type)
            self.struct_methods[struct.name] = methods
    
    def register_extern(self, extern: ExternDeclaration):
        """Register an extern function"""
        # Add to symbol table as a regular function
        param_types = [param.type for param in extern.parameters]
        symbol = Symbol(
            name=f"{self.symbol_table.current_era}.{extern.name}",
            type=extern.return_type,
            line=0,
            is_function=True,
            param_types=param_types,
            return_type=extern.return_type
        )
        self.symbol_table.declare(symbol)
    
    def check_constructor_call(self, call: ConstructorCall) -> Optional[str]:
        """Type check constructor call"""
        # Check if struct exists
        if call.struct_name not in self.structs:
            self.errors.append(f"Struct '{call.struct_name}' not defined")
            return None
        
        # Look for a 'new' method in the struct
        if call.struct_name in self.struct_methods and 'new' in self.struct_methods[call.struct_name]:
            param_types, return_type = self.struct_methods[call.struct_name]['new']
            
            # Check argument count
            if len(call.arguments) != len(param_types):
                self.errors.append(
                    f"Constructor for '{call.struct_name}' expects {len(param_types)} arguments, "
                    f"got {len(call.arguments)}"
                )
                return call.struct_name
            
            # Check argument types
            for i, (arg, expected_type) in enumerate(zip(call.arguments, param_types)):
                arg_type = self.check_expression(arg)
                if arg_type and not self.types_compatible(expected_type, arg_type):
                    self.errors.append(
                        f"Type mismatch in constructor argument {i+1}: "
                        f"expected '{expected_type}', got '{arg_type}'"
                    )
            
            return call.struct_name
        else:
            self.errors.append(f"Struct '{call.struct_name}' has no constructor (no 'new' method)")
            return None
    
    def check_struct_field_access(self, access: StructFieldAccess) -> Optional[str]:
        """Type check struct field access (struct.field)"""
        # Get the type of the struct expression
        struct_type = self.check_expression(access.struct_expr)
        if not struct_type:
            return None
        
        # Check if it's a struct type
        if struct_type not in self.structs:
            self.errors.append(f"'{struct_type}' is not a struct type")
            return None
        
        # Check if the field exists
        fields = self.structs[struct_type]
        if access.field not in fields:
            self.errors.append(f"Struct '{struct_type}' has no field '{access.field}'")
            return None
        
        return fields[access.field]
    
    def check_struct_field_assignment(self, stmt: StructFieldAssignment):
        """Type check struct field assignment"""
        # Get struct type
        struct_type = self.check_expression(stmt.struct_expr)
        if not struct_type:
            return
        
        # Check if it's a struct
        if struct_type not in self.structs:
            self.errors.append(f"'{struct_type}' is not a struct type")
            return
        
        # Check if field exists
        fields = self.structs[struct_type]
        if stmt.field not in fields:
            self.errors.append(f"Struct '{struct_type}' has no field '{stmt.field}'")
            return
        
        # Check value type matches field type
        field_type = fields[stmt.field]
        value_type = self.check_expression(stmt.value)
        if value_type and not self.types_compatible(field_type, value_type):
            self.errors.append(
                f"Type mismatch in struct field assignment: "
                f"expected '{field_type}', got '{value_type}'"
            )


def type_check(program: Program) -> List[str]:
    """Convenience function to type check a program"""
    checker = TypeChecker()
    return checker.check_program(program)
