"""
Era to C Transpiler
Converts Era AST to C source code
"""

from typing import List, Optional
from erac.parser import *


class CTranspiler:
    def __init__(self, ast: Program):
        self.ast = ast
        self.indent_level = 0
        self.current_era = None
        self.temp_var_counter = 0
        self.variable_types = {}  # Track variable types for method calls
        self._global_types = {}   # era-level var types, visible inside every track
        self.extern_functions = set()  # Track extern function names
        # GC root tracking: stack of scopes; each scope holds names of
        # string/list variables declared inside it. Roots are removed
        # when the scope closes (or at return for the whole function).
        self._root_scopes = []
        # Stack of _root_scopes indices that are loop bodies. break and
        # continue must drop the GC roots of every scope the jump exits —
        # otherwise stale roots keep dead stack slots alive in the GC.
        self._loop_scope_stack = []
        self._in_function = False
        self._current_struct = None
        self._global_roots = []   # era-level vars rooted for program lifetime
        self._global_lists = []   # era-level list vars needing runtime init
        self._global_inits = []   # era-level GC vars: (name, init_expr) run in main()
        self._struct_fields = {}  # StructName -> {field: era_type}
        self._var_decl_scope = {} # var name -> index into _root_scopes (-1 = global)
        self._rooted_lvalues = set()  # field lvalues already rooted
        self._current_struct = None
    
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

    def _gc_fields_of(self, type_name) -> list:
        """Field names of a struct type that hold GC-managed values."""
        if not isinstance(type_name, str):
            return []
        fields = self._struct_fields.get(type_name, {})
        return [fn for fn, ft in fields.items() if self._is_gc_type(ft)]

    def _is_struct_type(self, type_name) -> bool:
        return isinstance(type_name, str) and type_name in self._struct_fields

    def _record_lvalue_root(self, lvalue: str, scope_idx):
        """Root a struct-field lvalue (e.g. 'p.name') in the given scope.
        scope_idx -1/None means program-global."""
        if lvalue in self._rooted_lvalues:
            return
        self._rooted_lvalues.add(lvalue)
        if scope_idx is not None and scope_idx >= 0 and self._in_function \
                and scope_idx < len(self._root_scopes):
            self._root_scopes[scope_idx].append(lvalue)
        else:
            self._global_roots.append(lvalue)

    def _root_field_lvalue(self, lvalue: str, var_name: str):
        """Root &lvalue in the scope where var_name was declared."""
        if var_name in self._var_decl_scope:
            scope_idx = self._var_decl_scope[var_name]
        else:
            # Params and undeclared vars: innermost open scope is safest
            scope_idx = len(self._root_scopes) - 1 if self._root_scopes else -1
        self._record_lvalue_root(lvalue, scope_idx)

    def _pop_root_scope(self):
        return self._root_scopes.pop() if self._root_scopes else []

    def _root_removal_lines(self, names) -> List[str]:
        return [f"{self.indent()}era_gc_remove_root(&{n});" for n in names]

    def _close_root_scope(self, code: list):
        """Emit remove_root lines for the innermost scope (still indented)."""
        for name in self._pop_root_scope():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
            self._rooted_lvalues.discard(name)
    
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
            for lname in self._global_lists:
                code.append(f"    {lname} = era_list_new();")
            for gname, gexpr in self._global_inits:
                code.append(f"    {gname} = {gexpr};")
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
        
        # Function body — variable_types is scoped per track so locals
        # from earlier functions can't leak into type resolution here.
        # Seed with era-level globals declared so far.
        saved_variable_types = self.variable_types
        self.variable_types = dict(self._global_types)
        self.indent_level += 1
        self._in_function = True
        self._var_decl_scope = {}
        self._rooted_lvalues = set()
        self._push_root_scope()
        for param in track.parameters:
            self.variable_types[param.name] = param.type
            self._var_decl_scope[param.name] = 0
            if self._is_gc_type(param.type):
                code.append(f"{self.indent()}era_gc_add_root(&{param.name});")
                self._register_root(param.name)
            if self._is_struct_type(param.type):
                for fname in self._gc_fields_of(param.type):
                    lval = f"{param.name}.{fname}"
                    if lval not in self._rooted_lvalues:
                        self._rooted_lvalues.add(lval)
                        code.append(f"{self.indent()}era_gc_add_root(&{lval});")
                        self._root_scopes[0].append(lval)
        for stmt in track.body:
            stmt_code = self.transpile_statement(stmt)
            if stmt_code:
                code.append(stmt_code)
        # Function exit: drop all remaining roots (covers fallthrough)
        for name in self._open_root_names():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
            self._rooted_lvalues.discard(name)
        self._root_scopes = []
        self._loop_scope_stack = []
        self._in_function = False
        self._current_struct = None
        self.indent_level -= 1
        self.variable_types = saved_variable_types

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
    
    def _transpile_loop_jump(self, keyword: str) -> str:
        """break/continue: unroot every GC var in scopes the jump exits.

        Root scopes deeper than or equal to the innermost loop body are
        abandoned by the jump, so their remove_root lines (emitted at
        block end) would never run. Emit them eagerly here instead;
        era_gc_remove_root is idempotent so the normal-exit paths are
        unaffected.
        """
        lines = []
        if self._loop_scope_stack:
            loop_idx = self._loop_scope_stack[-1]
            for scope in self._root_scopes[loop_idx:]:
                for name in scope:
                    lines.append(f"{self.indent()}era_gc_remove_root(&{name});")
        lines.append(f"{self.indent()}{keyword};")
        return "\n".join(lines)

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
        elif isinstance(stmt, ForInStatement):
            return self.transpile_for_in(stmt)
        elif isinstance(stmt, BreakStatement):
            return self._transpile_loop_jump("break")
        elif isinstance(stmt, ContinueStatement):
            return self._transpile_loop_jump("continue")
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
        if not self._in_function:
            self._global_types[var_decl.name] = var_decl.type

        # Remember which root scope this var lives in (for field rooting)
        if self._in_function:
            self._var_decl_scope[var_decl.name] = len(self._root_scopes) - 1
        else:
            self._var_decl_scope[var_decl.name] = -1

        # Struct-typed vars: root every GC-managed field up front.
        # Covers constructor returns and struct copies — fields may hold
        # strings/lists the GC must see. NULL fields are safe to root.
        field_root_lines = []
        if self._is_struct_type(var_decl.type):
            for fname in self._gc_fields_of(var_decl.type):
                lval = f"{var_decl.name}.{fname}"
                if lval not in self._rooted_lvalues:
                    self._rooted_lvalues.add(lval)
                    field_root_lines.append(
                        f"{self.indent()}era_gc_add_root(&{lval});")
                    scope_idx = self._var_decl_scope[var_decl.name]
                    if self._in_function and scope_idx >= 0:
                        self._root_scopes[scope_idx].append(lval)
                    else:
                        self._global_roots.append(lval)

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
            if self._in_function:
                lines = [f"{self.indent()}EraList* {var_decl.name} = era_list_new();"]
            else:
                # Globals can't call functions in initializers — init in main()
                lines = [f"{self.indent()}EraList* {var_decl.name} = NULL;"]
                self._global_lists.append(var_decl.name)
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
            field_suffix = ("\n" + "\n".join(field_root_lines)) if field_root_lines else ""
            
            if var_decl.value:
                value_code = self.transpile_expression(var_decl.value)
                if not self._in_function and self._is_gc_type(var_decl.type):
                    # Globals can't call era_string_alloc/era_list_new in a
                    # static initializer — declare NULL, assign in main().
                    self._global_inits.append((var_decl.name, value_code))
                    return (f"{self.indent()}{c_type} {var_decl.name} = NULL;"
                            + _root_suffix() + field_suffix)
                return (f"{self.indent()}{c_type} {var_decl.name} = {value_code};"
                        + _root_suffix() + field_suffix)
            else:
                return (f"{self.indent()}{c_type} {var_decl.name};"
                        + _root_suffix() + field_suffix)
    
    def transpile_assignment(self, assign: Assignment) -> str:
        """Transpile assignment statement"""
        var_type = self.variable_types.get(assign.name)
        if (isinstance(var_type, str) and var_type.startswith("list[")
                and isinstance(assign.value, ArrayLiteral)):
            value_code = self.list_literal_expr(assign.value, var_type[5:-1])
        else:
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
        self._loop_scope_stack.append(len(self._root_scopes) - 1)
        for stmt in while_stmt.body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self._loop_scope_stack.pop()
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
        self._loop_scope_stack.append(len(self._root_scopes) - 1)
        for stmt in for_stmt.body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self._loop_scope_stack.pop()
        self.indent_level -= 1

        code.append(f"{self.indent()}}}")

        return "\n".join(code)
    
    def transpile_for_in(self, for_stmt: ForInStatement) -> str:
        """Transpile iterable loop: for x in list_or_array"""
        iter_code = self.transpile_expression(for_stmt.iterable)
        iter_type = self._expr_era_type(for_stmt.iterable)

        if isinstance(iter_type, str) and iter_type.startswith("list["):
            elem_type = iter_type[5:-1]
            elem_c = self.era_type_to_c(elem_type)
            len_expr = f"era_list_len({iter_code})"
            get_expr = f"era_list_{self.list_get_fn(elem_type)}({iter_code}, _era_fi)"
        elif isinstance(iter_type, str) and '[' in iter_type:
            elem_type = iter_type.split('[')[0]
            elem_c = self.era_type_to_c(elem_type)
            size = iter_type.split('[')[1].split(']')[0]
            len_expr = size
            get_expr = f"{iter_code}[_era_fi]"
        else:
            # Unknown iterable: treat elements as int (permissive)
            elem_type = "int"
            elem_c = "int"
            len_expr = f"era_list_len({iter_code})"
            get_expr = f"era_list_get_int({iter_code}, _era_fi)"

        self.temp_var_counter += 1
        idx = f"_era_fi{self.temp_var_counter}"
        code = []
        code.append(f"{self.indent()}for (int {idx} = 0; {idx} < {len_expr}; {idx}++) {{")
        self.indent_level += 1
        code.append(f"{self.indent()}{elem_c} {for_stmt.variable} = {get_expr.replace('_era_fi', idx)};")
        self.variable_types[for_stmt.variable] = elem_type
        self._push_root_scope()
        self._loop_scope_stack.append(len(self._root_scopes) - 1)
        if self._is_gc_type(elem_type):
            code.append(f"{self.indent()}era_gc_add_root(&{for_stmt.variable});")
            self._register_root(for_stmt.variable)
            self._var_decl_scope[for_stmt.variable] = len(self._root_scopes) - 1
        for stmt in for_stmt.body:
            code.append(self.transpile_statement(stmt))
        self._close_root_scope(code)
        self._loop_scope_stack.pop()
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

    def list_literal_expr(self, arr_lit: ArrayLiteral, elem_type: str) -> str:
        """Build a list[T] value in expression position using a GNU
        statement-expression: roots the list while elements are pushed so
        intermediate GCs can't free it."""
        self.temp_var_counter += 1
        tmp = f"_era_lt{self.temp_var_counter}"
        elem_c = self.list_elem_c_type(elem_type)
        push_fn = self.list_push_fn(elem_type)
        parts = [f"EraList* {tmp} = era_list_new()",
                 f"era_gc_add_root(&{tmp})"]
        for elem in arr_lit.elements:
            elem_code = self.transpile_expression(elem)
            parts.append(f"era_list_{push_fn}({tmp}, {elem_code})")
        parts.append(f"era_gc_remove_root(&{tmp})")
        parts.append(tmp)
        return "({" + "; ".join(parts) + "; })"
    
    def list_elem_c_type(self, elem_type: str) -> str:
        """C suffix for list element helpers: int/double/string/bool"""
        return {"int": "int", "double": "double", "string": "string",
                "bool": "bool"}.get(elem_type, "int")

    def list_push_fn(self, elem_type: str) -> str:
        return f"push_{self.list_elem_c_type(elem_type)}"

    def list_get_fn(self, elem_type: str) -> str:
        return f"get_{self.list_elem_c_type(elem_type)}"

    def _expr_era_type(self, expr) -> Optional[str]:
        """Best-effort Era type of an expression (Identifier, field access, index)."""
        if isinstance(expr, Identifier):
            if expr.name == "this":
                return self._current_struct
            return self.variable_types.get(expr.name)
        if isinstance(expr, StructFieldAccess):
            owner = self._expr_era_type(expr.struct_expr)
            if owner and owner in self._struct_fields:
                return self._struct_fields[owner].get(expr.field)
            return None
        if isinstance(expr, ArrayAccess):
            t = self._expr_era_type(expr.array)
            if isinstance(t, str) and t.startswith("list["):
                return t[5:-1]
            if isinstance(t, str) and '[' in t:
                return t.split('[')[0]
            return None
        return None

    def _object_type(self, name: str) -> Optional[str]:
        """Resolve the Era type of a method-call object, incl. dotted paths
        like 'p.tags' or 'this.name'."""
        if name in self.variable_types:
            return self.variable_types[name]
        if name.startswith("this."):
            t = self._current_struct
            for part in name[5:].split("."):
                t = self._struct_fields.get(t, {}).get(part) if t else None
            return t
        parts = name.split(".")
        t = self.variable_types.get(parts[0])
        for part in parts[1:]:
            t = self._struct_fields.get(t, {}).get(part) if t else None
        return t

    def _object_c_expr(self, name: str) -> str:
        """Convert a dotted Era object path to a valid C lvalue expression."""
        if name.startswith("this."):
            return "this->" + name[5:]
        return name

    def transpile_array_access(self, arr_access: ArrayAccess) -> str:
        """Transpile array indexing to C array access"""
        array_code = self.transpile_expression(arr_access.array)
        index_code = self.transpile_expression(arr_access.index)
        # list[T] indexing goes through the runtime accessor
        arr_type = self._expr_era_type(arr_access.array)
        if isinstance(arr_type, str) and arr_type.startswith("list["):
            elem = arr_type[5:-1]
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
            var_type = self.variable_types.get(expr.name, "")
            if var_type == "string" or var_type.startswith("string["):
                return expr.name
            # For identifiers, we need a runtime conversion function that handles all types
            # For now, we'll wrap it in a generic converter
            return f"era_to_string({expr.name})"
        elif isinstance(expr, ArrayAccess):
            if self.is_string_expression(expr):
                return self.transpile_expression(expr)
            return f"era_to_string({self.transpile_expression(expr)})"
        elif isinstance(expr, BinaryOp):
            # Nested string concat already yields char*; anything else is numeric/bool
            if expr.operator == '+' and self.is_string_expression(expr):
                return self.transpile_expression(expr)
            return f"era_to_string({self.transpile_expression(expr)})"
        elif isinstance(expr, (FunctionCall, StructFieldAccess)):
            if self.is_string_expression(expr):
                return self.transpile_expression(expr)
            return f"era_to_string({self.transpile_expression(expr)})"
        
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
        
        # Method call on a list (variable or struct field): xs.push(v), p.tags.len()
        if call.is_method:
            obj_type = self._object_type(call.object)
            if isinstance(obj_type, str) and obj_type.startswith("list["):
                elem = obj_type[5:-1]
                obj_expr = self._object_c_expr(call.object)
                if call.name == "push":
                    args = ", ".join([obj_expr] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_{self.list_push_fn(elem)}({args})"
                elif call.name == "set":
                    args = ", ".join([obj_expr] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_set_{self.list_elem_c_type(elem)}({args})"
                elif call.name == "len":
                    return f"era_list_len({obj_expr})"
                elif call.name == "pop":
                    return f"era_list_pop_{self.list_elem_c_type(elem)}({obj_expr})"
                elif call.name == "remove":
                    args = ", ".join([obj_expr] + [self.transpile_expression(a) for a in call.arguments])
                    return f"era_list_remove_{self.list_elem_c_type(elem)}({args})"
                elif call.name == "clear":
                    return f"era_list_clear({obj_expr})"

        # Method call on struct instance (or struct-typed field)
        if call.is_method:
            var_type = self._object_type(call.object)
            # Check if it's a struct type (not int, double, string, bool)
            if var_type and var_type not in ['int', 'double', 'string', 'bool'] and '[' not in var_type:
                # It's a struct method call
                func_name = f"{var_type}_{call.name}"
                # Pass address of object as first parameter
                obj_expr = self._object_c_expr(call.object)
                args_list = [f"&{obj_expr}"] + [self.transpile_expression(arg) for arg in call.arguments]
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
            # Daemon / system support
            "env": "backstage_env",
            "sleep": "backstage_sleep",
            "sleepMs": "backstage_sleep_ms",
            "monoNow": "backstage_mono",
            "fileExists": "backstage_file_exists",
            "makeDir": "backstage_make_dir",
            "removeFile": "backstage_remove_file",
            "renameFile": "backstage_rename",
            "listDir": "backstage_list_dir",
            "getpid": "backstage_getpid",
            "kill": "backstage_kill",
            "geteuid": "backstage_geteuid",
            "execCapture": "backstage_exec_capture",
            "jsonGet": "backstage_json_get",
            "jsonKeys": "backstage_json_keys",
            "jsonEscape": "backstage_json_escape",
            "regexMatch": "backstage_regex_match",
            "epochNow": "backstage_epoch_now",
            "epochSec": "backstage_epoch_sec",
            "localHour": "backstage_local_hour",
            "fileSize": "backstage_file_size",
            "isDir": "backstage_is_dir",
            "readLink": "backstage_read_link",
            "environGet": "backstage_environ_get",
            "warmFile": "backstage_warm_file",
            "glob": "backstage_glob",
            "words": "backstage_words",
            "installTermHandler": "backstage_install_term_handler",
            "termRequested": "backstage_term_requested",
            "getPriority": "backstage_getpriority",
            "setPriority": "backstage_setpriority",
            "fileAtime": "backstage_file_atime",
            "fileMtime": "backstage_file_mtime",
            "isLink": "backstage_is_link",
            "makeSymlink": "backstage_make_symlink",
            "loadAvg": "backstage_load_avg",
            "fileUid": "backstage_file_uid",
            "toLower": "backstage_to_lower",
            "procCmdline": "backstage_proc_cmdline",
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
        # Record field types for GC field-rooting decisions
        self._struct_fields[struct.name] = {
            f.name: f.type for f in struct.fields
        }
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
    
    def _gc_field_type(self, var_name: str, field: str):
        """Return the Era type of a struct field if it is GC-managed."""
        owner = self._current_struct if var_name == "this" else self.variable_types.get(var_name)
        if not owner or owner not in self._struct_fields:
            return None
        ftype = self._struct_fields[owner].get(field)
        return ftype if ftype and self._is_gc_type(ftype) else None

    def transpile_struct_field_assignment(self, stmt: StructFieldAssignment) -> str:
        """Transpile struct field assignment (struct.field = value or this.field = value)"""
        owner_var = stmt.struct_expr.name if isinstance(stmt.struct_expr, Identifier) else None

        struct_expr = self.transpile_expression(stmt.struct_expr)
        ftype = self._gc_field_type(owner_var, stmt.field) if owner_var else None
        owner_type = self._expr_era_type(stmt.struct_expr)
        field_list_type = None
        if owner_type and owner_type in self._struct_fields:
            ft = self._struct_fields[owner_type].get(stmt.field)
            if isinstance(ft, str) and ft.startswith("list["):
                field_list_type = ft
        if field_list_type and isinstance(stmt.value, ArrayLiteral):
            value = self.list_literal_expr(stmt.value, field_list_type[5:-1])
        else:
            value = self.transpile_expression(stmt.value)

        # Root GC-managed fields so strings/lists stored in structs survive
        root_line = ""
        if ftype:
            lval = f"this->{stmt.field}" if struct_expr == "this" else f"{struct_expr}.{stmt.field}"
            if lval not in self._rooted_lvalues:
                self._rooted_lvalues.add(lval)
                self._record_lvalue_root(lval, self._var_decl_scope.get(owner_var, -1))
                root_line = f"{self.indent()}era_gc_add_root(&{lval});\n"

        # If it's 'this', use pointer access
        if struct_expr == "this":
            return root_line + f"{self.indent()}this->{stmt.field} = {value};"
        else:
            return root_line + f"{self.indent()}{struct_expr}.{stmt.field} = {value};"
    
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
        saved_variable_types = self.variable_types
        self.variable_types = dict(self._global_types)
        code = []
        code.append(f"{c_return_type} {func_name}({params_str}) {{")

        self.indent_level += 1
        self._in_function = True
        self._var_decl_scope = {}
        self._rooted_lvalues = set()
        self._push_root_scope()
        self._current_struct = struct_name
        for param in method.parameters:
            self.variable_types[param.name] = param.type
            self._var_decl_scope[param.name] = 0
            if self._is_gc_type(param.type):
                code.append(f"{self.indent()}era_gc_add_root(&{param.name});")
                self._register_root(param.name)
            if self._is_struct_type(param.type):
                for fname in self._gc_fields_of(param.type):
                    lval = f"{param.name}.{fname}"
                    if lval not in self._rooted_lvalues:
                        self._rooted_lvalues.add(lval)
                        code.append(f"{self.indent()}era_gc_add_root(&{lval});")
                        self._root_scopes[0].append(lval)
        for stmt in method.body:
            code.append(self.transpile_statement(stmt))
        for name in self._open_root_names():
            code.append(f"{self.indent()}era_gc_remove_root(&{name});")
            self._rooted_lvalues.discard(name)
        self._root_scopes = []
        self._loop_scope_stack = []
        self._in_function = False
        self._current_struct = None
        self.indent_level -= 1
        self.variable_types = saved_variable_types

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
