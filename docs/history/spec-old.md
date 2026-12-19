> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era Language Specification Document

## 1. Overview

Era is a high-level, Swift/Taylor Swift–inspired programming language designed for CLI and scripting applications. Programs in Era are transpiled to C code, which is then compiled using a standard C compiler (e.g., GCC or Clang).

Era emphasizes readability, lyrical syntax (period `.` as statement terminator), and Swift-themed keywords while remaining fully functional for general-purpose programming.

## 2. Syntax Conventions

- **Statement terminator**: `.` (period) instead of `;`
- **Comments**:
  - Single-line: `// comment`
  - Multi-line: `/* comment */`
- **Case sensitivity**: Keywords are case-sensitive (`track` ≠ `Track`)
- **Identifiers**: Letters, digits, `_` (cannot start with digit)
- **Keywords** (reserved words): `era`, `track`, `use`, `sing`, `return`, `if`, `else`, `while`, `for`, `break`, `continue`, `try`, `catch`, `finally`, `true`, `false`, `@declarations`

## 3. Program Structure

### 3.1 Function Declarations

Function declarations must be wrapped in an `@declarations {}` block at the top level:

```era
@declarations {
    - track void(main) -> int.
    - track string name(greet) -> void.
}
```

- The `-` prefix indicates a forward declaration
- Declarations are required for all functions
- Parameters come before the function name in the syntax

### 3.2 Modules (Eras)

```era
era MyApp {
    // code
}
```

- `era` defines a namespace or module
- Can contain tracks (functions), variables, and constants

### 3.3 Imports / Standard Library

```era
use Backstage.
```

- `use` imports a library
- Standard library is called `Backstage`
- Functions in Backstage:
  - `[Backstage input: prompt: string] → string`
  - `[Backstage readFile: path: string] → string`
  - `[Backstage writeFile: path: string, content: string]`
  - `[Backstage now] → datetime`
  - `[Backstage argv] → list[string]`

## 4. Functions (Tracks)

```era
track parameters(functionName) -> returnType {
    // body
}
```

- Keyword: `track`
- Supports parameters with explicit types
- Must specify return type via `->` or inferred from return

### Function Calls

Era supports bracket syntax for function calls:

```era
// Function without arguments
[functionName].

// Function with arguments
[functionName arg1, arg2].

// Method calls (using Backstage)
[Backstage sing: "Hello"].
```

- Bracket syntax: `[functionName]` for no arguments
- Bracket syntax with args: `[functionName arg1, arg2]`
- Method calls use two identifiers: `[Object method: args]`
- Traditional syntax `functionName(args)` is also supported

Example:
```era
track void(getAge) -> int {
    int Age = [Backstage input: "What is your age? "].
    return Age.
}

track void(main) -> int {
    int Age = [getAge].
    [Backstage sing: "Age: %d", Age].
    return 0.
}
```

## 5. Data Types

| Era Type | Description | C Equivalent |
|----------|-------------|--------------|
| `int` | Integer | `int` |
| `double` | Floating-point number | `double` |
| `string` | Text | `char*` |
| `bool` | True / False | `_Bool` |
| `list[T]` | Ordered collection of T | `struct / array` |
| `map[K,V]` | Key-value dictionary | `struct / hashmap` |

**Literals**:
- Integer: `42`
- Double: `3.141592654`
- String: `"hello"`
- Boolean: `true` / `false`

## 6. Variables and Assignment

```era
int Age = 16.
string Name = "Zohaib".
double pi = 3.14.
bool isTall = false.
```

- Assignment uses `=`
- No `var` keyword required, type must be declared

## 7. Expressions and Operators

- **Arithmetic**: `+` `-` `*` `/` `%`
- **Comparison**: `==` `!=` `<` `<=` `>` `>=`
- **Logical**: `and`, `or`, `not`
- **Concatenation** for strings: `+`
- **Parentheses** for precedence: `(a + b) * c`

## 8. Control Flow

### 8.1 Conditional

```era
if Age > 18 {
    [Backstage sing: "Adult"].
} else {
    [Backstage sing: "Minor"].
}
```

### 8.2 Loops

```era
while i < 10 {
    [Backstage sing: i].
    i = i + 1.
}

for i in 0..10 {
    [Backstage sing: i].
}
```

## 9. Input / Output

- **Output to console**: `[Backstage sing: "Hello"]`
- **Input from console**: `[Backstage input: prompt]`

## 10. Error Handling

```era
try {
    riskyCode().
} catch err {
    [Backstage sing: "Error: " + err].
} finally {
    [Backstage sing: "Done"].
}
```

## 11. Standard Library (Backstage)

| Function | Description |
|----------|-------------|
| `input(prompt: string) -> string` | Prompt user input |
| `readFile(path: string) -> string` | Read file contents |
| `writeFile(path: string, content: string)` | Write to file |
| `now() -> datetime` | Current date/time |
| `argv() -> list[string]` | CLI arguments |

## 12. Compilation / Transpilation

1. Era source file: `myapp.era`
2. Transpiler generates C code: `myapp.c`
3. Compile C code:
   ```bash
   gcc myapp.c -o myapp
   ./myapp
   ```

Runtime library provides Backstage support and type conversions.

## 13. Example Era Program

```era
use Backstage.

@declarations {
    - track void(main) -> int.
    - track int getAge(void) -> int.
}

era MyApp {
    track int getAge(void) -> int {
        int Age = [Backstage input: "What is your age? "].
        return Age.
    }

    track void(main) -> int {
        int Age = [getAge].
        string Name = "Zohaib".
        double pi = 3.141592654.
        bool isTall = false.

        [Backstage sing: "Name: %s", Name].
        [Backstage sing: "Age: %d", Age].
        [Backstage sing: "Pi: %f", pi].
        [Backstage sing: "Is Tall? %s", isTall].

        return 0.
    }
}
```

## 14. Notes for Compiler Implementation

- Each Era `track` → C function
- Each `era` → C namespace / static struct prefix
- Standard library (Backstage) → compiled C runtime library
- Period `.` → statement terminator, handled in parser
- Type checking during transpilation (Era is statically typed)
- String concatenation, boolean-to-string, numeric conversions handled by runtime
