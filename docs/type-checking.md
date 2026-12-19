# Era Type Checking System 🔍

## Overview

Era v1.1.0 now includes **compile-time type checking**! This catches type errors before your code runs, making Era programs safer and more reliable.

---

## What Gets Checked

### ✅ Variable Assignments

**❌ Error:**
```era
string name = "Alice".
int age = name.  // Type mismatch!
```

**Output:**
```
Type checking failed with 1 error(s):
  • Type mismatch: cannot assign 'string' to variable 'age' of type 'int'
```

**✓ Correct:**
```era
string name = "Alice".
string copy = name.  // Same types ✓
```

---

### ✅ Function Arguments

**❌ Error:**
```era
track int a, int b(add) -> int {
    return a + b.
}

track void(main) -> int {
    int result = add("5", "10").  // Wrong types!
    return 0.
}
```

**Output:**
```
Type checking failed with 2 error(s):
  • Type mismatch in argument 1 of function 'add': expected 'int', got 'string'
  • Type mismatch in argument 2 of function 'add': expected 'int', got 'string'
```

**✓ Correct:**
```era
int result = add(5, 10).  // Correct types ✓
```

---

### ✅ Return Types

**❌ Error:**
```era
track void(getAge) -> int {
    return "twenty-five".  // Wrong return type!
}
```

**Output:**
```
  • Type mismatch: returning 'string' from function with return type 'int'
```

**✓ Correct:**
```era
track void(getAge) -> int {
    return 25.  // Correct ✓
}
```

---

### ✅ Conditional Expressions

**❌ Error:**
```era
int x = 5.
if x {  // x is int, not bool!
    [Backstage sing: "This won't work"].
}
```

**Output:**
```
  • Type mismatch: if condition must be 'bool', got 'int'
```

**✓ Correct:**
```era
if x > 0 {  // Comparison returns bool ✓
    [Backstage sing: "Positive"].
}
```

---

### ✅ Loop Ranges

**❌ Error:**
```era
for i in "start".."end" {  // Range must be integers!
    [Backstage sing: "%d", i].
}
```

**Output:**
```
  • Range start must be 'int', got 'string'
  • Range end must be 'int', got 'string'
```

**✓ Correct:**
```era
for i in 0..10 {  // Integer range ✓
    [Backstage sing: "%d", i].
}
```

---

### ✅ Binary Operations

**❌ Error:**
```era
int num = 5.
string text = "hello".
int result = num + text.  // Can't add int and string!
```

**Output:**
```
  • Type mismatch: operator '+' cannot be applied to 'int' and 'string'
```

**✓ Correct:**
```era
int a = 5.
int b = 10.
int sum = a + b.  // Same types ✓

// Or for strings:
string greeting = "Hello, " + "World!".  // String concatenation ✓
```

---

## Type Promotion

Era supports **automatic type promotion** from `int` to `double`:

```era
int x = 5.
double y = 3.14.
double result = x + y.  // int promoted to double ✓
```

---

## Type Conversion Functions

When you need to convert between incompatible types, use Backstage functions:

```era
// String → Int
string input = [Backstage input: "Enter age: "].
int age = [Backstage parseInt: input].

// String → Double
string priceInput = [Backstage input: "Enter price: "].
double price = [Backstage parseDouble: priceInput].
```

---

## Common Mistakes & Fixes

### 1. Assigning User Input to Int

**❌ Wrong:**
```era
int age = [Backstage input: "Age? "].  // input() returns string!
```

**✓ Correct:**
```era
string input = [Backstage input: "Age? "].
int age = [Backstage parseInt: input].
```

### 2. Using String in Arithmetic

**❌ Wrong:**
```era
string five = "5".
int result = five * 2.  // Can't multiply string!
```

**✓ Correct:**
```era
string five = "5".
int num = [Backstage parseInt: five].
int result = num * 2.
```

### 3. Wrong Comparison Types

**❌ Wrong:**
```era
if "true" {  // String, not bool!
    [Backstage sing: "Won't work"].
}
```

**✓ Correct:**
```era
bool isReady = true.
if isReady {
    [Backstage sing: "Works!"].
}
```

---

## How It Works

### Compilation Pipeline

```
1. Lexer:         Source Code → Tokens
2. Parser:        Tokens → AST (Abstract Syntax Tree)
3. Type Checker:  AST → Type Validation ← NEW! Errors caught here
4. Transpiler:    AST → C Code
5. GCC:           C Code → Binary
```

### Symbol Table

The type checker maintains a **symbol table** tracking:
- All declared variables and their types
- All functions and their signatures
- Scope information (global vs. local)

### Type Rules

| Operation | Allowed Types | Result Type |
|-----------|---------------|-------------|
| `+` | `int + int` | `int` |
| `+` | `double + double` | `double` |
| `+` | `int + double` | `double` |
| `+` | `string + string` | `string` |
| `+` | `string + anything` | `string` |
| `-`, `*`, `/`, `%` | numeric types | `int` or `double` |
| `==`, `!=`, `<`, etc. | compatible types | `bool` |
| `and`, `or`, `not` | `bool` only | `bool` |

---

## Benefits

### 🔴 Prevents Runtime Bugs

**Before Type Checking:**
```era
string name = "Alice".
int age = name.  // Compiles, but crashes or gives garbage at runtime!
```

**With Type Checking:**
```bash
$ erac myfile.era
Type checking failed:
  • Type mismatch: cannot assign 'string' to variable 'age' of type 'int'
```

Error caught **before running**! ✅

### 🟢 Better Documentation

Function signatures are validated:
```era
track int quantity, double price(calculateTotal) -> double {
    return quantity * price.  // ✓ Types match
}
```

Compiler ensures you use it correctly:
```era
double total = calculateTotal(5, 19.99).  // ✓ Correct
double wrong = calculateTotal("5", "19.99").  // ❌ Type error!
```

### 🟡 Safer Refactoring

Change a function's type:
```era
// Change return type from int to string
track void(getName) -> string {  // Was: -> int
    return "Alice".
}
```

Compiler finds all places that need updating:
```
  • Type mismatch: cannot assign 'string' to variable 'age' of type 'int'
```

---

## Examples

### Full Working Program

```era
use Backstage.

era Calculator {
    track int a, int b(add) -> int {
        return a + b.
    }
    
    track double a, double b(multiply) -> double {
        return a * b.
    }
    
    track void(main) -> int {
        // All type-safe!
        int sum = add(10, 20).
        double product = multiply(3.5, 2.0).
        
        [Backstage sing: "Sum: %d", sum].
        [Backstage sing: "Product: %f", product].
        
        return 0.
    }
}
```

**Compile:**
```bash
$ erac calculator.era -v
Reading calculator.era...
Lexical analysis...
Generated 87 tokens
Parsing...
Parsed 1 era(s)
Type checking...
✓ Type checking passed
Transpiling to C...
Successfully compiled to: calculator
```

---

## Advanced: Type Inference

The type checker **infers** expression types:

```era
int x = 5.
int y = 10.
// Compiler knows (x + y) is type 'int'
int result = x + y.  // ✓

double pi = 3.14.
// Compiler knows (x + pi) is type 'double' (int promoted)
double sum = x + pi.  // ✓
```

---

## Limitations (For Now)

Currently **not checked**:
- Array bounds (arrays not implemented yet)
- Null pointer safety
- Memory leaks
- Integer overflow

These will be added in future versions!

---

## Disabling Type Checking

Type checking **always runs** and cannot be disabled. This is by design to ensure code safety.

If you need to bypass a type error temporarily, use proper type conversion:
```era
// Instead of forcing wrong types, convert properly:
string input = [Backstage input: "Number: "].
int num = [Backstage parseInt: input].  // Explicit conversion
```

---

## Summary

✅ **Type checking catches bugs before runtime**  
✅ **Clear error messages tell you exactly what's wrong**  
✅ **Works automatically - no configuration needed**  
✅ **Makes Era code safer and more reliable**  

Era is now a **statically-typed** language with full compile-time safety! 🎉

---

**See also:**
- `CHANGELOG.md` - Version history
- `SPEC.md` - Language specification
- `ROADMAP.md` - Future features
