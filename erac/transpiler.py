"""
Era to C Transpiler
Converts Era AST to C source code
"""

from typing import List
from erac.parser import *


class CTranspiler:
    def __init__(self, ast: Program):
        self.ast = ast
        self.indent_level = 0
        self.current_era = None
        self.temp_var_counter = 0
        self.variable_types = {}  # Track variable types for method calls
        self.extern_functions = set()  # Track extern function names
        # GC root tracking: stack of scopes; each scope holds names of
        # string/list variables declared inside it. Roots are removed
        # when the scope closes (or at return for the whole function).
        self._root_scopes = []
        self._in_function = False
        self._global_roots = []   # era-level vars rooted for program lifetime
    
    def indent(self) -> str:
        return "    " * self.indent_level
    
    def get_temp_var(self) -> str:
        """Generate a unique temporary variable name"""
        self.temp_var_counter += 1
        return f"_era_temp_{self.temp_var_counter}"

    # ── GC root tracking ──────────────────────────────────────

    @staticmethod
    def _is_gc_type(era_type) -> bool:
        """Types whose C representation is a GC-managed pointer."""
        return era_type == "string" or (
            isinstance(era_type, str) and era_type.startswith("list["))

    def _push_root_scope(self):
        self._root_scopes.append([])

    def _register_root(self, name: str):
        if self._root_scopes:
            self._root_scopes[-1].append(name)

    def _open_root_names(self):
        """All root names in currently-open scopes (innermost last)."""
        return [n for scope in self._root_scopes for n in scope]

    def _pop_root_scope(self):
        return self._root_scopes.pop() if self._root_scopes else []

    def _root_removal_lines(self, names) -> List[str]:
        return [f"{self.indent()}era_gc_remove_root(&{n});" for n in names]

    def _close_root_scope(self, code: list):
        """Emit remove_root lines for the innermost scope (still indented)."""
        for name in self._pop_root_scope():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
    
    def transpile(self) -> str:
        """Main transpilation function"""
        code = []
        
        # Include headers
        code.append("#include <stdio.h>")
        code.append("#include <stdlib.h>")
        code.append("#include <string.h>")
        code.append("#include <stdbool.h>")
        code.append("#include \"backstage.h\"")
        code.append("")

        # Forward declare structs used across eras so function prototypes can reference them
        struct_names = set()
        for era in self.ast.eras:
            for item in era.body:
                if isinstance(item, StructDeclaration):
                    if item.name not in struct_names:
                        struct_names.add(item.name)
                        code.append(f"typedef struct {item.name} {item.name};")
        if struct_names:
            code.append("")
        
        # Forward declarations for tracks
        main_era = None
        main_returns_void = False
        for era in self.ast.eras:
            for item in era.body:
                if isinstance(item, TrackDeclaration):
                    code.append(self.generate_function_signature(item, era.name) + ";")
                    # Find the main function
                    if item.name == "main":
                        main_era = era.name
                        main_returns_void = (item.return_type == "void")
        code.append("")
        
        # Generate code for each era
        for era in self.ast.eras:
            self.current_era = era.name
            code.append(f"// Era: {era.name}")
            code.append(self.transpile_era(era))
            code.append("")
        
        # Generate C main function that calls Era main
        if main_era:
            code.append("// C entry point")
            code.append("int main(int argc, char* argv[]) {")
            code.append("    backstage_init(argc, argv);")
            for gname in self._global_roots:
                code.append(f"    era_gc_add_root(&{gname});")
            if main_returns_void:
                code.append(f"    {main_era}_main();")
                code.append("    backstage_cleanup();")
                code.append("    return 0;")
            else:
                code.append(f"    int result = {main_era}_main();")
                code.append("    backstage_cleanup();")
                code.append("    return result;")
            code.append("}")
        else:
            # No main function found, generate a dummy one
            code.append("// No main track found in Era code")
            code.append("int main(void) {")
            code.append("    fprintf(stderr, \"Error: No main track found\\n\");")
            code.append("    return 1;")
            code.append("}")
        
        return "\n".join(code)
    
    def transpile_era(self, era: EraDeclaration) -> str:
        """Transpile an era (module)"""
        self.current_era = era.name
        code = []
        
        # Generate extern declarations first
        for item in era.body:
            if isinstance(item, ExternDeclaration):
                code.append(self.transpile_extern(item))
        
        # Generate struct definitions
        for item in era.body:
            if isinstance(item, StructDeclaration):
                code.append(self.transpile_struct(item))
                code.append("")
        
        # Generate methods for structs
        for item in era.body:
            if isinstance(item, StructDeclaration) and item.methods:
                for method in item.methods:
                    code.append(self.transpile_method(method, item.name))
                    code.append("")
        
        # Generate global variables
        for item in era.body:
            if isinstance(item, VarDeclaration):
                code.append(self.transpile_var_declaration(item))
        
        # Generate functions
        for item in era.body:
            if isinstance(item, TrackDeclaration):
                code.append(self.transpile_track(item, era.name))
                code.append("")
            elif isinstance(item, CBlock):
                code.append(item.code)
                code.append("")
        
        return "\n".join(code)
    
    def generate_function_signature(self, track: TrackDeclaration, era_name: str) -> str:
        """Generate C function signature"""
        # Convert Era type to C type
        c_return_type = self.era_type_to_c(track.return_type)
        
        # Function name with era prefix
        func_name = f"{era_name}_{track.name}"
        
        # Parameters
        if not track.parameters:
            params = "void"
        else:
            param_list = []
            for param in track.parameters:
                c_type = self.era_type_to_c(param.type)
                param_list.append(f"{c_type} {param.name}")
            params = ", ".join(param_list)
        
        return f"{c_return_type} {func_name}({params})"
    
    def transpile_track(self, track: TrackDeclaration, era_name: str) -> str:
        """Transpile a track (function)"""
        code = []
        
        # Function signature
        code.append(self.generate_function_signature(track, era_name) + " {")
        
        # Function body
        self.indent_level += 1
        self._in_function = True
        self._push_root_scope()
        for param in track.parameters:
            self.variable_types[param.name] = param.type
            if self._is_gc_type(param.type):
                code.append(f"{self.indent()}era_gc_add_root(&{param.name});")
                self._register_root(param.name)
        for stmt in track.body:
            stmt_code = self.transpile_statement(stmt)
            if stmt_code:
                code.append(stmt_code)
        # Function exit: drop all remaining roots (covers fallthrough)
        for name in self._open_root_names():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
        self._root_scopes = []
        self._in_function = False
        self.indent_level -= 1
        
        code.append("}")
        
        return "\n".join(code)
    
    def era_type_to_c(self, era_type: str) -> str:
        """Convert Era type to C type"""
        # list[T] maps to the runtime EraList pointer type
        if isinstance(era_type, str) and era_type.startswith("list["):
            return "EraList*"
        # Handle array types: int[5] -> int (map base through type_map too)
        if '[' in era_type:
            return self.era_type_to_c(era_type.split('[')[0])
        
        type_map = {
            "int": "int",
            "double": "double",
            "string": "char*",
            "bool": "_Bool",
            "void": "void"
        }
        return type_map.get(era_type, era_type)
    
    def infer_expression_type(self, expr: Expression) -> str:
        """Infer the type of an expression for let declarations"""
        if isinstance(expr, Literal):
            if expr.type == "int":
                return "int"
            elif expr.type == "double":
                return "double"
            elif expr.type in ("string", "char"):
                return "string"
            elif expr.type == "bool":
                return "bool"
        elif isinstance(expr, ArrayLiteral):
            # [1, 2, 3] infers as list[element-type]
            if not expr.elements:
                return "list[int]"
            elem_type = self.infer_expression_type(expr.elements[0])
            return f"list[{elem_type}]"
        elif isinstance(expr, FunctionCall):
            # For now, return int as default (could be improved by looking up function signature)
            return "int"
        elif isinstance(expr, Identifier):
            # Look up variable type
            return self.variable_types.get(expr.name, "int")
        return "int"  # Default fallback
    
    def transpile_statement(self, stmt: Statement) -> str:
        """Transpile a statement"""
        if isinstance(stmt, VarDeclaration):
            return self.transpile_var_declaration(stmt)
        elif isinstance(stmt, Assignment):
            return self.transpile_assignment(stmt)
        elif isinstance(stmt, ArrayElementAssignment):
            return self.transpile_array_element_assignment(stmt)
        elif isinstance(stmt, StructFieldAssignment):
            return self.transpile_struct_field_assignment(stmt)
        elif isinstance(stmt, ReturnStatement):
            return self.transpile_return(stmt)
        elif isinstance(stmt, IfStatement):
            return self.transpile_if(stmt)
        elif isinstance(stmt, WhileStatement):
            return self.transpile_while(stmt)
        elif isinstance(stmt, ForStatement):
            return self.transpile_for(stmt)
        elif isinstance(stmt, BreakStatement):
            return self.indent() + "break;"
        elif isinstance(stmt, ContinueStatement):
            return self.indent() + "continue;"
        elif isinstance(stmt, TryStatement):
            return self.transpile_try(stmt)
        elif isinstance(stmt, ExpressionStatement):
            return self.indent() + self.transpile_expression(stmt.expression) + ";"
        elif isinstance(stmt, CBlock):
            return stmt.code
        else:
            return f"{self.indent()}// Unknown statement type"
    
    def transpile_var_declaration(self, var_decl: VarDeclaration) -> str:
        """Transpile variable declaration"""
        # Handle let declarations (type inference)
        if var_decl.type is None:
            # Infer type from expression
            expr_type = self.infer_expression_type(var_decl.value)
            var_decl.type = expr_type
        
        # Track variable type for method calls
        self.variable_types[var_decl.name] = var_decl.type

        # GC types (string, list[...]) need a root so the collector
        # keeps them alive. Globals are rooted for the program lifetime;
        # locals are rooted until their scope closes.
        def _root_suffix():
            if self._is_gc_type(var_decl.type):
                if self._in_function:
                    self._register_root(var_decl.name)
                    return f"\n{self.indent()}era_gc_add_root(&{var_decl.name});"
                else:
                    self._global_roots.append(var_decl.name)
                    return ""
            return ""

        # list[T] variables are heap-allocated EraList pointers
        if isinstance(var_decl.type, str) and var_decl.type.startswith("list["):
            elem_type = var_decl.type[5:-1]
            lines = [f"{self.indent()}EraList* {var_decl.name} = era_list_new();"]
            if var_decl.value:
                if isinstance(var_decl.value, ArrayLiteral):
                    for elem in var_decl.value.elements:
                        push_fn = self.list_push_fn(elem_type)
                        elem_code = self.transpile_expression(elem)
                        lines.append(
                            f"{self.indent()}era_list_{push_fn}({var_decl.name}, {elem_code});"
                        )
                else:
                    # Non-literal initializer: emit as expression statement? fall back
                    lines[0] = (f"{self.indent()}EraList* {var_decl.name} = "
                                f"({self.transpile_expression(var_decl.value)});")
            if self._in_function:
                lines.append(f"{self.indent()}era_gc_add_root(&{var_decl.name});")
                self._register_root(var_decl.name)
            else:
                self._global_roots.append(var_decl.name)
            return "\n".join(lines)

        # Check if it's an array type
        if '[' in var_decl.type:
            base_type = self.era_type_to_c(var_decl.type)
            # Extract size from type: int[5] -> 5
            size = var_decl.type.split('[')[1].split(']')[0]
            
            if var_decl.value:
                value_code = self.transpile_expression(var_decl.value)
                return f"{self.indent()}{base_type} {var_decl.name}[{size}] = {value_code};"
            else:
                return f"{self.indent()}{base_type} {var_decl.name}[{size}];"
        else:
            c_type = self.era_type_to_c(var_decl.type)
            
            if var_decl.value:
                value_code = self.transpile_expression(var_decl.value)
                return (f"{self.indent()}{c_type} {var_decl.name} = {value_code};"
                        + _root_suffix())
            else:
                return (f"{self.indent()}{c_type} {var_decl.name};"
                        + _root_suffix())
    
    def transpile_assignment(self, assign: Assignment) -> str:
        """Transpile assignment statement"""
        value_code = self.transpile_expression(assign.value)
        return f"{self.indent()}{assign.name} = {value_code};"
    
    def transpile_array_element_assignment(self, assign: ArrayElementAssignment) -> str:
        """Transpile array element assignment"""
        array_access_code = self.transpile_expression(assign.array_access)
        value_code = self.transpile_expression(assign.value)
        return f"{self.indent()}{array_access_code} = {value_code};"
    
    def transpile_return(self, ret: ReturnStatement) -> str:
        """Transpile return statement"""
        # Drop every GC root in this function before returning — the
        # stack slots are about to die, and stale roots would make the
        # collector chase garbage pointers.
        lines = [f"{self.indent()}era_gc_remove_root(&{n});"
                 for n in self._open_root_names()]
        if ret.value:
            value_code = self.transpile_expression(ret.value)
            lines.append(f"{self.indent()}return {value_code};")
        else:
            lines.append(f"{self.indent()}return;")
        return "\n".join(lines)
    
    def transpile_if(self, if_stmt: IfStatement) -> str:
        """Transpile if statement"""
        code = []
        
        condition_code = self.transpile_expression(if_stmt.condition)
        code.append(f"{self.indent()}if ({condition_code}) {{")
        
        self.indent_level += 1
        self._push_root_scope()
        for stmt in if_stmt.then_body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self.indent_level -= 1
        
        code.append(f"{self.indent()}}}")
        
        if if_stmt.else_body:
            code.append(f"{self.indent()}else {{")
            self.indent_level += 1
            self._push_root_scope()
            for stmt in if_stmt.else_body:
                code.append(self.transpile_statement(stmt))
            self._close_root_scope(code)
            self.indent_level -= 1
            code.append(f"{self.indent()}}}")
        
        return "\n".join(code)
    
    def transpile_while(self, while_stmt: WhileStatement) -> str:
        """Transpile while statement"""
        code = []
        
        condition_code = self.transpile_expression(while_stmt.condition)
        code.append(f"{self.indent()}while ({condition_code}) {{")
        
        self.indent_level += 1
        self._push_root_scope()
        for stmt in while_stmt.body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self.indent_level -= 1
        
        code.append(f"{self.indent()}}}")
        
        return "\n".join(code)
    
    def transpile_for(self, for_stmt: ForStatement) -> str:
        """Transpile for statement (range-based loop)"""
        code = []
        
        start_code = self.transpile_expression(for_stmt.start)
        end_code = self.transpile_expression(for_stmt.end)
        
        code.append(f"{self.indent()}for (int {for_stmt.variable} = {start_code}; {for_stmt.variable} < {end_code}; {for_stmt.variable}++) {{")
        
        self.indent_level += 1
        self._push_root_scope()
        for stmt in for_stmt.body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self.indent_level -= 1
        
        code.append(f"{self.indent()}}}")
        
        return "\n".join(code)
    
    def transpile_try(self, try_stmt: TryStatement) -> str:
        """Transpile try-catch-finally (simplified - C doesn't have native try/catch)"""
        code = []
        
        # In C, we'll simulate this with error codes
        code.append(f"{self.indent()}// Try block")
        code.append(f"{self.indent()}{{")
        
        self.indent_level += 1
        self._push_root_scope()
        for stmt in try_stmt.try_body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self.indent_level -= 1
        
        code.append(f"{self.indent()}}}")
        
        if try_stmt.catch_body:
            code.append(f"{self.indent()}// Catch block (error handling)")
            # Note: This is a simplified version. Real exception handling would need setjmp/longjmp
        
        if try_stmt.finally_body:
            code.append(f"{self.indent()}// Finally block")
            code.append(f"{self.indent()}{{")
            self.indent_level += 1
            self._push_root_scope()
            for stmt in try_stmt.finally_body:
                code.append(self.transpile_statement(stmt))
            self._close_root_scope(code)
            self.indent_level -= 1
            code.append(f"{self.indent()}}}")
        
        return "\n".join(code)
    
    def transpile_expression(self, expr: Expression) -> str:
        """Transpile an expression"""
        if isinstance(expr, Literal):
            return self.transpile_literal(expr)
        elif isinstance(expr, Identifier):
            return expr.name
        elif isinstance(expr, ArrayLiteral):
            return self.transpile_array_literal(expr)
        elif isinstance(expr, ArrayAccess):
            return self.transpile_array_access(expr)
        elif isinstance(expr, StructFieldAccess):
            return self.transpile_struct_field_access(expr)
        elif isinstance(expr, BinaryOp):
            return self.transpile_binary_op(expr)
        elif isinstance(expr, UnaryOp):
            return self.transpile_unary_op(expr)
        elif isinstance(expr, FunctionCall):
            return self.transpile_function_call(expr)
        elif isinstance(expr, ConstructorCall):
            return self.transpile_constructor_call(expr)
        elif isinstance(expr, MemberAccess):
            return f"{expr.object}_{expr.member}"
        else:
            return "/* unknown expression */"
    
    def transpile_literal(self, lit: Literal) -> str:
        """Transpile a literal value"""
        if lit.type in ("string", "char"):
            # Escape string for C (char literals are 1-char strings).
            # Literals are GC-allocated so every char* in Era code is a
            # managed object — required for safe GC root marking.
            escaped = (lit.value.replace('\\', '\\\\').replace('"', '\\"')
                       .replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t'))
            return f'era_string_alloc("{escaped}")'
        elif lit.type == "bool":
            return "true" if lit.value else "false"
        elif lit.type == "int":
            return str(lit.value)
        elif lit.type == "double":
            return str(lit.value)
        else:
            return str(lit.value)
    
    def transpile_array_literal(self, arr_lit: ArrayLiteral) -> str:
        """Transpile array literal to C array initializer"""
        elements = [self.transpile_expression(elem) for elem in arr_lit.elements]
        return "{" + ", ".join(elements) + "}"
    
    def list_elem_c_type(self, elem_type: str) -> str:
        """C suffix for list element helpers: int/double/string/bool"""
        return {"int": "int", "double": "double", "string": "string",
                "bool": "bool"}.get(elem_type, "int")

    def list_push_fn(self, elem_type: str) -> str:
        return f"push_{self.list_elem_c_type(elem_type)}"

    def list_get_fn(self, elem_type: str) -> str:
        return f"get_{self.list_elem_c_type(elem_type)}"

    def transpile_array_access(self, arr_access: ArrayAccess) -> str:
        """Transpile array indexing to C array access"""
        array_code = self.transpile_expression(arr_access.array)
        index_code = self.transpile_expression(arr_access.index)
        # list[T] indexing goes through the runtime accessor
        if isinstance(arr_access.array, Identifier):
            var_type = self.variable_types.get(arr_access.array.name, "")
            if isinstance(var_type, str) and var_type.startswith("list["):
                elem = var_type[5:-1]
                return f"era_list_{self.list_get_fn(elem)}({array_code}, {index_code})"
        return f"{array_code}[{index_code}]"
    
    def transpile_binary_op(self, binop: BinaryOp) -> str:
        """Transpile binary operation"""
        left_expr = binop.left
        right_expr = binop.right
        op = binop.operator
        
        # Logical operators
        if op == 'and':
            op = '&&'
            left = self.transpile_expression(left_expr)
            right = self.transpile_expression(right_expr)
            return f"({left} {op} {right})"
        elif op == 'or':
            op = '||'
            left = self.transpile_expression(left_expr)
            right = self.transpile_expression(right_expr)
            return f"({left} {op} {right})"
        
        # Handle + operator - could be addition or string concatenation
        if op == '+':
            # Check if either operand involves strings
            left_is_string = self.is_string_expression(left_expr)
            right_is_string = self.is_string_expression(right_expr)
            
            # If either side is a string, use string concatenation
            if left_is_string or right_is_string:
                left = self.transpile_expression_with_str_convert(left_expr)
                right = self.transpile_expression_with_str_convert(right_expr)
                return f"era_string_concat({left}, {right})"
            else:
                # Regular numeric addition
                left = self.transpile_expression(left_expr)
                right = self.transpile_expression(right_expr)
                return f"({left} {op} {right})"
        
        # Comparison operators involving strings need special handling
        if op in ['==', '!='] and (
            self.is_string_expression(left_expr) or self.is_string_expression(right_expr)
        ):
            left = self.transpile_expression_with_str_convert(left_expr)
            right = self.transpile_expression_with_str_convert(right_expr)
            if op == '==':
                return f"(era_string_equals({left}, {right}))"
            else:
                return f"(!era_string_equals({left}, {right}))"
        
        # All other operators
        left = self.transpile_expression(left_expr)
        right = self.transpile_expression(right_expr)
        return f"({left} {op} {right})"
    
    def is_string_expression(self, expr: Expression) -> bool:
        """Check if an expression involves strings"""
        if isinstance(expr, Literal) and expr.type in ("string", "char"):
            return True
        if isinstance(expr, Identifier):
            var_type = self.variable_types.get(expr.name, "")
            return var_type == "string" or var_type.startswith("string[")
        if isinstance(expr, ArrayAccess):
            base = expr.array
            if isinstance(base, Identifier):
                var_type = self.variable_types.get(base.name, "")
                return var_type.startswith("string[") or var_type == "list[string]"
            return self.is_string_expression(base)
        if isinstance(expr, BinaryOp) and expr.operator == '+':
            # If it's a + operation, check if either side is a string
            return self.is_string_expression(expr.left) or self.is_string_expression(expr.right)
        return False
    
    def transpile_expression_with_str_convert(self, expr: Expression) -> str:
        """Transpile expression and convert to string if needed"""
        if isinstance(expr, Literal):
            if expr.type in ("string", "char"):
                return self.transpile_literal(expr)
            elif expr.type == "int":
                return f"era_int_to_string({expr.value})"
            elif expr.type == "double":
                return f"era_double_to_string({expr.value})"
            elif expr.type == "bool":
                return f"era_bool_to_string({self.transpile_literal(expr)})"
        elif isinstance(expr, Identifier):
            # For identifiers, we need a runtime conversion function that handles all types
            # For now, we'll wrap it in a generic converter
            return f"era_to_string({expr.name})"
        elif isinstance(expr, ArrayAccess):
            if self.is_string_expression(expr):
                return self.transpile_expression(expr)
            return f"era_to_string({self.transpile_expression(expr)})"
        elif isinstance(expr, BinaryOp):
            # Recursively handle nested operations
            return self.transpile_expression(expr)
        
        # Default: just transpile normally
        return self.transpile_expression(expr)
    
    def transpile_unary_op(self, unop: UnaryOp) -> str:
        """Transpile unary operation"""
        operand = self.transpile_expression(unop.operand)
        op = unop.operator
        
        if op == 'not':
            op = '!'
        
        return f"({op}{operand})"
    
    def transpile_function_call(self, call: FunctionCall) -> str:
        """Transpile function call"""

        # Handle Backstage library calls
        if call.is_method and call.object == "Backstage":
            return self.transpile_backstage_call(call)
        
        # Method call on a list variable: xs.push(v), xs.len()
        if call.is_method and call.object in self.variable_types:
            var_type = self.variable_types[call.object]
            if isinstance(var_type, str) and var_type.startswith("list["):
                elem = var_type[5:-1]
                if call.name == "push":
                    args = ", ".join([call.object] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_{self.list_push_fn(elem)}({args})"
                elif call.name == "set":
                    args = ", ".join([call.object] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_set_{self.list_elem_c_type(elem)}({args})"
                elif call.name == "len":
                    return f"era_list_len({call.object})"
                elif call.name == "pop":
                    return f"era_list_pop_{self.list_elem_c_type(elem)}({call.object})"
                elif call.name == "remove":
                    args = ", ".join([call.object] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_remove_at({args})"

        # Method call on struct instance
        if call.is_method and call.object in self.variable_types:
            var_type = self.variable_types[call.object]
            # Check if it's a struct type (not int, double, string, bool)
            if var_type not in ['int', 'double', 'string', 'bool'] and '[' not in var_type:
                # It's a struct method call
                func_name = f"{var_type}_{call.name}"
                # Pass address of object as first parameter
                args_list = [f"&{call.object}"] + [self.transpile_expression(arg) for arg in call.arguments]
                args = ", ".join(args_list)
                return f"{func_name}({args})"
        
        # Regular function call
        args = ", ".join([self.transpile_expression(arg) for arg in call.arguments])
        
        # Check if it's an extern function (don't add era prefix)
        if call.name in self.extern_functions:
            return f"{call.name}({args})"
        
        if call.is_method:
            func_name = f"{call.object}_{call.name}"
        else:
            # Add era prefix for regular functions
            func_name = f"{self.current_era}_{call.name}"
        
        return f"{func_name}({args})"
    
    def transpile_backstage_call(self, call: FunctionCall) -> str:
        """Transpile Backstage library function call"""
        func_map = {
            "input": "backstage_input",
            "readFile": "backstage_readFile",
            "writeFile": "backstage_writeFile",
            "now": "backstage_now",
            "argv": "backstage_argv_get",
            "argc": "backstage_argc_value",
            "system": "backstage_system",
            "log": "era_log",
            "sing": "era_sing",
            # String methods
            "length": "era_string_length",
            "substring": "era_string_substring",
            "toUpper": "era_string_toUpper",
            "toLower": "era_string_toLower",
            "split": "era_string_split",
            "splitAll": "era_list_split",
            "contains": "era_string_contains",
            "trim": "era_string_trim",
            "startsWith": "era_string_starts_with",
            "endsWith": "era_string_ends_with",
            "replace": "era_string_replace",
            # Math functions
            "sqrt": "backstage_sqrt",
            "pow": "backstage_pow",
            "abs": "backstage_abs",
            "random": "backstage_random"
        }
        
        c_func_name = func_map.get(call.name, f"backstage_{call.name}")
        args = ", ".join([self.transpile_expression(arg) for arg in call.arguments])
        
        return f"{c_func_name}({args})"
    
    def transpile_struct(self, struct: StructDeclaration) -> str:
        """Transpile struct definition to C"""
        code = []
        code.append(f"typedef struct {struct.name} {{")
        
        for field in struct.fields:
            c_type = self.era_type_to_c(field.type)
            code.append(f"    {c_type} {field.name};")
        
        code.append(f"}} {struct.name};")
        return "\n".join(code)
    
    def transpile_struct_field_access(self, access: StructFieldAccess) -> str:
        """Transpile struct field access (struct.field or this.field)"""
        struct_expr = self.transpile_expression(access.struct_expr)
        # If it's 'this', use pointer access
        if struct_expr == "this":
            return f"this->{access.field}"
        else:
            return f"{struct_expr}.{access.field}"
    
    def transpile_struct_field_assignment(self, stmt: StructFieldAssignment) -> str:
        """Transpile struct field assignment (struct.field = value or this.field = value)"""
        struct_expr = self.transpile_expression(stmt.struct_expr)
        value = self.transpile_expression(stmt.value)
        # If it's 'this', use pointer access
        if struct_expr == "this":
            return f"{self.indent()}this->{stmt.field} = {value};"
        else:
            return f"{self.indent()}{struct_expr}.{stmt.field} = {value};"
    
    def transpile_method(self, method: TrackDeclaration, struct_name: str) -> str:
        """Transpile a struct method to C function"""
        # Generate signature with implicit 'this' parameter
        c_return_type = self.era_type_to_c(method.return_type)
        func_name = f"{struct_name}_{method.name}"
        
        # Add 'this' as first parameter
        params = [f"{struct_name}* this"]
        for param in method.parameters:
            c_type = self.era_type_to_c(param.type)
            params.append(f"{c_type} {param.name}")
        
        params_str = ", ".join(params) if params else "void"
        
        # Generate function body
        code = []
        code.append(f"{c_return_type} {func_name}({params_str}) {{")
        
        self.indent_level += 1
        self._in_function = True
        self._push_root_scope()
        for param in method.parameters:
            self.variable_types[param.name] = param.type
            if self._is_gc_type(param.type):
                code.append(f"{self.indent()}era_gc_add_root(&{param.name});")
                self._register_root(param.name)
        for stmt in method.body:
            code.append(self.transpile_statement(stmt))
        for name in self._open_root_names():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
        self._root_scopes = []
        self._in_function = False
        self.indent_level -= 1
        
        code.append("}")
        return "\n".join(code)
    
    def transpile_extern(self, extern: ExternDeclaration) -> str:
        """Transpile extern function declaration to C"""
        # Track extern function name
        self.extern_functions.add(extern.name)
        
        # Generate C function declaration
        c_return_type = self.era_type_to_c(extern.return_type)
        
        # Convert parameters
        params = []
        for param in extern.parameters:
            c_type = self.era_type_to_c(param.type)
            params.append(f"{c_type} {param.name}")
        
        params_str = ", ".join(params) if params else "void"
        
        return f"{c_return_type} {extern.name}({params_str});"
    
    def transpile_constructor_call(self, call: ConstructorCall) -> str:
        """Transpile constructor call to method call"""
        # For constructors, we use a compound literal with initialization
        args = [self.transpile_expression(arg) for arg in call.arguments]
        
        # Use compound literal: (Point){.x = 10, .y = 20}
        # But for now, let's use a simpler approach that works with our method system
        dummy_var = f"(({call.struct_name}){{}})"
        
        if args:
            args_str = f"&{dummy_var}, " + ", ".join(args)
        else:
            args_str = f"&{dummy_var}"
        
        # Call the constructor method with a dummy struct
        return f"{call.struct_name}_new({args_str})"


def transpile_to_c(ast: Program) -> str:
    """Convenience function to transpile Era AST to C code"""
    transpiler = CTranspiler(ast)
    return transpiler.transpile()
