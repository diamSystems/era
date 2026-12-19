> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era Language Roadmap 🗺️

This document outlines the next steps for evolving Era into a more powerful and feature-complete language.

---

## 🎯 Current Status

**What Works Today:**
- ✅ Single-file programs
- ✅ Basic types: `int`, `double`, `string`, `bool`
- ✅ Functions (tracks), conditionals, loops
- ✅ Format strings for output
- ✅ User input and basic I/O
- ✅ Transpilation to C and compilation
- ✅ Backstage standard library basics

---

## 🚀 Phase 1: Language Fundamentals (High Priority)

### 1.1 Type System Improvements

**Problem:** Currently can't detect type mismatches at compile time
```era
// This compiles but gives wrong results:
string text = "hello".
int num = text.  // Should be an ERROR!
```

**Solution:**
- [ ] Add **type checking** during parsing
- [ ] Build a **symbol table** to track variable types
- [ ] Report **type errors** before transpilation
- [ ] Add type inference for better error messages

**Impact:** 🔴 Critical - Prevents runtime bugs

---

### 1.2 Arrays and Lists

**Problem:** No way to work with collections of data
```era
// Can't do this yet:
int scores[5].           // Arrays
list[int] numbers.       // Dynamic lists
```

**Solution:**
- [ ] Implement **fixed-size arrays**: `int arr[10]`
- [ ] Implement **dynamic lists**: `list[int]`
- [ ] Add list operations: `append()`, `get()`, `length()`
- [ ] Support list literals: `[1, 2, 3, 4, 5]`
- [ ] For-each loops: `for item in myList { }`

**Implementation:**
```era
// Future syntax:
track void(main) -> int {
    int numbers[5] = [1, 2, 3, 4, 5].
    list[string] names.
    
    names.append("Alice").
    names.append("Bob").
    
    for name in names {
        [Backstage sing: "Hello, %s", name].
    }
    
    return 0.
}
```

**Impact:** 🟡 High - Essential for real programs

---

### 1.3 String Improvements

**Current State:** Strings work but are limited
```era
string name = "Alice".
// Can't easily: split, substring, concat safely, etc.
```

**Solution:**
- [ ] Add **string methods**:
  - `str.length()` - Get string length
  - `str.substring(start, end)` - Extract substring
  - `str.split(delimiter)` - Split into list
  - `str.contains(substr)` - Check if contains
  - `str.toUpper()` / `str.toLower()` - Case conversion
- [ ] Improve string concatenation type inference
- [ ] Add string interpolation: `"Hello, ${name}!"`

**Example:**
```era
string text = "Hello, World!".
int len = text.length().              // 13
string upper = text.toUpper().         // "HELLO, WORLD!"
list[string] parts = text.split(", "). // ["Hello", "World!"]
```

**Impact:** 🟡 High - Makes strings practical

---

## 🏗️ Phase 2: Multi-File Projects (Critical for Growth)

### 2.1 Module System

**Problem:** Everything must be in one file
```era
// Can't split code across files
// Can't import from other .era files
```

**Solution:**

**Import Syntax:**
```era
// File: math.era
era Math {
    track int a, int b(add) -> int {
        return a + b.
    }
    
    track int a, int b(multiply) -> int {
        return a * b.
    }
}

// File: main.era
use Math.  // Import Math era

era App {
    track void(main) -> int {
        int result = Math.add(5, 3).
        [Backstage sing: "Result: %d", result].
        return 0.
    }
}
```

**Implementation Tasks:**
- [ ] Parse `use ModuleName` statements
- [ ] Resolve module paths (same directory, relative paths)
- [ ] Track module dependencies
- [ ] Compile modules in correct order
- [ ] Handle circular dependencies (error or allow?)
- [ ] Generate proper C includes for multi-file compilation

**Impact:** 🔴 Critical - Enables real projects

---

### 2.2 Project Structure

**Problem:** No organized way to structure Era projects

**Solution:**

**Standard Project Layout:**
```
myproject/
├── era.toml              # Project configuration
├── src/
│   ├── main.era         # Entry point
│   ├── utils.era        # Utility functions
│   └── models.era       # Data structures
├── lib/                 # External dependencies
└── build/               # Compiled output
```

**Project Configuration (`era.toml`):**
```toml
[project]
name = "myapp"
version = "1.0.0"
entry = "src/main.era"

[dependencies]
# Future: external libraries

[build]
output = "myapp"
optimize = true
```

**Implementation Tasks:**
- [ ] Define project file format (TOML recommended)
- [ ] Update `erac` to read project files
- [ ] Build entire projects with one command: `erac build`
- [ ] Support source directories and build output

**Impact:** 🟡 High - Professional development

---

## 📦 Phase 3: Advanced Features

### 3.1 Structs / Records

**Problem:** Can't group related data together

**Solution:**
```era
// Define a struct
struct Person {
    string name.
    int age.
    bool isStudent.
}

track void(main) -> int {
    // Create and use
    Person p.
    p.name = "Alice".
    p.age = 25.
    p.isStudent = true.
    
    [Backstage sing: "%s is %d years old", p.name, p.age].
    return 0.
}
```

**Implementation:**
- [ ] Add `struct` keyword to lexer/parser
- [ ] Parse struct definitions
- [ ] Support struct member access with `.`
- [ ] Transpile to C structs
- [ ] Add struct initialization syntax

**Impact:** 🟡 High - Organize complex data

---

### 3.2 Enums

**Problem:** No way to define named constants or choices

**Solution:**
```era
enum Status {
    Pending,
    Active,
    Completed,
    Failed
}

track void(main) -> int {
    Status current = Status.Active.
    
    if current == Status.Active {
        [Backstage sing: "Currently active"].
    }
    
    return 0.
}
```

**Impact:** 🟢 Medium - Code clarity

---

### 3.3 Error Handling (Try/Catch)

**Current State:** Try/catch syntax exists but doesn't work properly

**Solution:**
- [ ] Implement proper exception mechanism (using setjmp/longjmp in C)
- [ ] Add error types
- [ ] Support throwing errors
- [ ] Add `Result` type for safer error handling

```era
track int a, int b(divide) -> int {
    if b == 0 {
        throw Error("Division by zero").
    }
    return a / b.
}

track void(main) -> int {
    try {
        int result = divide(10, 0).
        [Backstage sing: "Result: %d", result].
    } catch err {
        [Backstage sing: "Error: %s", err.message].
    }
    
    return 0.
}
```

**Impact:** 🟡 High - Production readiness

---

## 🛠️ Phase 4: Developer Experience

### 4.1 Better Error Messages

**Current:** Basic syntax errors
```
Syntax Error: Expected PERIOD, got ASSIGN at line 5:24
```

**Future:** Helpful, colorful errors
```
Error: Type mismatch at line 5, column 13
  |
5 | int Age = input.
  |           ^^^^^ expected 'int', found 'string'
  |
Help: Use [Backstage parseInt: input] to convert string to int
```

**Tasks:**
- [ ] Add error highlighting with context
- [ ] Suggest fixes for common mistakes
- [ ] Add warnings (unused variables, etc.)
- [ ] Colorize terminal output

**Impact:** 🟢 Medium - Better learning curve

---

### 4.2 Language Server / IDE Support

**Goal:** Smart autocomplete and inline errors in VS Code, etc.

**Tasks:**
- [ ] Implement Language Server Protocol (LSP)
- [ ] Add autocomplete for keywords, functions
- [ ] Show type information on hover
- [ ] Jump to definition
- [ ] Real-time error checking

**Impact:** 🟢 Medium - Professional tooling

---

### 4.3 Debugger

**Problem:** Can't step through Era code easily

**Solution:**
- [ ] Generate debug symbols in C output
- [ ] Map C line numbers back to Era source
- [ ] Support GDB/LLDB debugging
- [ ] Create Era-aware debugger wrapper

**Impact:** 🟢 Medium - Development productivity

---

## 📚 Phase 5: Standard Library Expansion

### 5.1 More Backstage Functions

**Current:** Basic I/O, file operations

**Add:**
```era
// Math functions
[Backstage sqrt: double x] -> double
[Backstage pow: double base, double exp] -> double
[Backstage abs: int x] -> int
[Backstage random: int min, int max] -> int

// String utilities
[Backstage join: list[string] items, string sep] -> string
[Backstage format: string template, ...] -> string

// File system
[Backstage exists: string path] -> bool
[Backstage listDir: string path] -> list[string]
[Backstage deleteFile: string path] -> void

// Time and date
[Backstage sleep: int milliseconds] -> void
[Backstage timestamp] -> int

// JSON
[Backstage parseJSON: string json] -> map[string, any]
[Backstage toJSON: any value] -> string
```

**Impact:** 🟡 High - Real-world usability

---

### 5.2 Package Manager

**Goal:** Install and use third-party libraries

```bash
# Install packages
era install http-client
era install json-parser

# In code:
use HTTPClient.
use JSONParser.
```

**Tasks:**
- [ ] Design package format
- [ ] Create package registry (or use existing)
- [ ] Implement `era install` command
- [ ] Handle versioning and dependencies

**Impact:** 🟢 Medium - Ecosystem growth

---

## ⚡ Phase 6: Performance & Optimization

### 6.1 Optimization Passes

**Current:** Transpiled C code is straightforward but not optimized

**Add:**
- [ ] Constant folding
- [ ] Dead code elimination
- [ ] Inline small functions
- [ ] Optimize string operations (reduce allocations)

**Impact:** 🟢 Low - Performance gains

---

### 6.2 Memory Management Improvements

**Current:** String pool is simple but limited

**Improve:**
- [ ] Better garbage collection strategy
- [ ] Reference counting for strings
- [ ] Memory profiling tools
- [ ] Detect memory leaks

**Impact:** 🟡 High - Long-running programs

---

## 🎨 Phase 7: Syntax Sugar & Convenience

### 7.1 Shorter Syntax Options

```era
// Current
track void(main) -> int {
    int x = 5.
    return 0.
}

// Potential additions:
// 1. Type inference
let x = 5.           // Infer int
let name = "Alice".  // Infer string

// 2. Lambda functions
list[int] nums = [1, 2, 3, 4, 5].
list[int] doubled = nums.map(n => n * 2).

// 3. Range syntax
for i in 1..=10 {    // Inclusive range
    [Backstage sing: "%d", i].
}
```

**Impact:** 🟢 Low - Nice to have

---

### 7.2 String Interpolation

**Current:**
```era
[Backstage sing: "Name: %s, Age: %d", name, age].
```

**Future:**
```era
[Backstage sing: "Name: ${name}, Age: ${age}"].
```

**Impact:** 🟢 Low - Convenience

---

## 🧪 Phase 8: Testing & Quality

### 8.1 Unit Testing Framework

```era
use Testing.

era MathTests {
    test "addition works correctly" {
        assert(2 + 2 == 4).
        assert(10 + 5 == 15).
    }
    
    test "division by zero throws error" {
        assertThrows(() => divide(5, 0)).
    }
}
```

**Tasks:**
- [ ] Add `test` keyword
- [ ] Implement assertion functions
- [ ] Create test runner
- [ ] Generate test reports

**Impact:** 🟡 High - Code quality

---

### 8.2 Standard Library Tests

**Tasks:**
- [ ] Write comprehensive tests for Backstage
- [ ] Add regression tests for compiler
- [ ] Continuous integration setup

**Impact:** 🟡 High - Reliability

---

## 📊 Priority Matrix

| Feature | Priority | Difficulty | Impact |
|---------|----------|------------|--------|
| **Type Checking** | 🔴 Critical | Medium | Prevents bugs |
| **Multi-file Projects** | 🔴 Critical | High | Enables growth |
| **Arrays/Lists** | 🟡 High | Medium | Essential feature |
| **Structs** | 🟡 High | Medium | Data organization |
| **Error Handling** | 🟡 High | Hard | Production ready |
| **Better Errors** | 🟡 High | Easy | UX improvement |
| **Standard Library** | 🟡 High | Medium | Usability |
| **Package Manager** | 🟢 Medium | Hard | Ecosystem |
| **IDE Support** | 🟢 Medium | Hard | Developer joy |
| **Optimization** | 🟢 Low | Medium | Performance |
| **Syntax Sugar** | 🟢 Low | Easy | Convenience |

---

## 🎯 Recommended Implementation Order

### Quarter 1: Foundation
1. **Type checking system** - Catch errors early
2. **Arrays and lists** - Essential data structures
3. **Struct support** - Organize data

### Quarter 2: Scalability
4. **Multi-file projects** - Real applications
5. **Module system** - Code organization
6. **Improved errors** - Better DX

### Quarter 3: Completeness
7. **Error handling** - Production ready
8. **Standard library expansion** - More features
9. **Testing framework** - Code quality

### Quarter 4: Polish
10. **IDE support** - Professional tooling
11. **Package manager** - Ecosystem
12. **Optimization** - Performance

---

## 🚧 Breaking Changes to Consider

Some improvements may require syntax changes:

1. **Type inference** might conflict with explicit typing
2. **Module syntax** may change how `use` works
3. **String interpolation** would be a new feature

**Recommendation:** Version these changes (Era 1.0, 2.0, etc.)

---

## 🤝 Community Contributions

**Easy First Issues:**
- [ ] Add more string methods to Backstage
- [ ] Improve error messages
- [ ] Write documentation examples
- [ ] Add standard library functions

**Medium Difficulty:**
- [ ] Implement arrays
- [ ] Add struct support
- [ ] Better type error messages

**Advanced:**
- [ ] Multi-file compilation
- [ ] LSP implementation
- [ ] Package manager

---

## 📝 Notes

- **Backward Compatibility:** Try to maintain it where possible
- **C Interop:** Keep C code readable for debugging
- **Performance:** Don't sacrifice runtime speed for features
- **Simplicity:** Era should stay easy to learn

---

## 🎬 Conclusion

Era has a solid foundation! The next steps focus on:

1. 🔴 **Safety** - Type checking catches bugs
2. 🔴 **Scale** - Multi-file projects enable real apps
3. 🟡 **Features** - Arrays, structs, better stdlib
4. 🟢 **Polish** - Great errors, IDE support, tooling

**Start with Phase 1 & 2** - they unlock everything else!

---

*Last updated: November 2025*
*Era Language v1.0.0*
