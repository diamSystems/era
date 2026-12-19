> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era Language Changelog

## v1.5.0 - Structs! (November 2025)

### 🎉 Major Features

#### Custom Data Types with Structs!

Era now supports **struct definitions** - create your own custom data types!

**Example:**
```era
struct Point {
    int x.
    int y.
}

struct Person {
    string name.
    int age.
    double height.
}

track void(main) -> int {
    Point p.
    p.x = 10.
    p.y = 20.
    
    Person alice.
    alice.name = "Alice".
    alice.age = 30.
    
    [Backstage sing: "Point: (%d, %d)", p.x, p.y].
    [Backstage sing: "Person: %s, age %d", alice.name, alice.age].
    
    return 0.
}
```

**Features:**
- ✅ **Struct definitions** - Define custom types with named fields
- ✅ **Field access** - Use `.` operator to access fields
- ✅ **Field assignment** - Assign values to struct fields
- ✅ **Nested structs** - Structs can contain other struct types
- ✅ **Type checking** - Full type safety for struct operations
- ✅ **Multiple types** - Fields can be `int`, `double`, `string`, `bool`, or other structs

**Nested Structs:**
```era
struct Point {
    int x.
    int y.
}

struct Rectangle {
    Point topLeft.
    Point bottomRight.
}

track void(main) -> int {
    Rectangle rect.
    rect.topLeft.x = 0.
    rect.topLeft.y = 0.
    rect.bottomRight.x = 100.
    rect.bottomRight.y = 200.
    
    return 0.
}
```

**Generated C Code:**
```c
typedef struct Point {
    int x;
    int y;
} Point;

typedef struct Rectangle {
    Point topLeft;
    Point bottomRight;
} Rectangle;

int main(void) {
    Rectangle rect;
    rect.topLeft.x = 0;
    rect.topLeft.y = 0;
    // ...
}
```

**Benefits:**
- ✅ **Data organization** - Group related data together
- ✅ **Type safety** - Compiler ensures correct field access
- ✅ **Clean code** - More readable than separate variables
- ✅ **Foundation for OOP** - First step toward methods & constructors

**Syntax:**
```era
struct StructName {
    type field1.
    type field2.
}
```

**Type Checking:**
- Fields must match declared types
- Struct names must be defined before use
- Field names must exist in struct definition
- Full compile-time validation

See `examples/struct_test.era` for complete demo!

---

## v1.4.0 - Garbage Collector! (November 2025)

### 🎉 Major Features

#### Automatic Garbage Collection
Era now has **automatic memory management** with a mark-and-sweep garbage collector!

**What Changed:**
- ✅ **Unlimited allocations** - No more 1024 string limit
- ✅ **Automatic cleanup** - Memory freed during runtime
- ✅ **Zero configuration** - GC runs automatically
- ✅ **Statistics API** - Monitor GC performance

**Before (v1.3.0 - String Pool):**
```era
// Would CRASH after 1024 iterations
track void(test) -> void {
    int i = 0.
    while i < 2000 {
        string s = "Hello" + "World".
        i = i + 1.
    }
}
// Error: String pool overflow
```

**Now (v1.4.0 - With GC):**
```era
// Runs FOREVER with constant memory!
track void(test) -> void {
    int i = 0.
    while i < 2000 {
        string s = "Hello" + "World".
        i = i + 1.
    }
}
// ✓ GC automatically frees old strings
```

**New Backstage Functions:**
```era
// View GC statistics
[Backstage gc_stats].

// Manually trigger collection
[Backstage gc_collect].
```

**Example Output:**
```
═══════════════════════════════════════
  Era Garbage Collector Statistics
═══════════════════════════════════════
Objects allocated:    2900
Objects freed:        2900
Objects alive:        0
Bytes allocated:      142000
Bytes freed:          142000
Bytes in use:         0
GC collections:       2
Next GC threshold:    102400 bytes
═══════════════════════════════════════
```

**How It Works:**
- **Mark Phase:** Traces reachable objects from roots
- **Sweep Phase:** Frees unmarked (garbage) objects
- **Auto Trigger:** Runs when memory threshold exceeded
- **Heap Growth:** Threshold doubles after each collection

**Performance:**
- Initial threshold: 100KB
- Collection time: Microseconds for typical programs
- Memory overhead: 16 bytes per object
- Zero runtime cost when under threshold

See `MEMORY_MANAGEMENT.md` for complete documentation.

---

## v1.3.0 - Arrays! (November 2025)

### 🎉 Major Features

#### Fixed-Size Arrays
Era now supports arrays!

**Example:**

```era
use Backstage.

era ArrayDemo {
    track void(main) -> int {
        // Declare array with literal
        int numbers[5] = [10, 20, 30, 40, 50].
        
        // Access elements
        int first = numbers[0].
        [Backstage sing: "First element: %d", first].
        
        // Modify elements
        numbers[2] = 99.
        [Backstage sing: "Modified: %d", numbers[2]].
        
        return 0.
    }
}
```

**Features:**
- ✅ C-style array declarations: `int arr[5]`
- ✅ Array literals: `[1, 2, 3, 4, 5]`
- ✅ Array indexing: `arr[0]`, `arr[1]`
- ✅ Element assignment: `arr[0] = 10`
- ✅ Type checking for arrays
- ✅ Mixed type detection in literals

**Type Safety:**
```era
int numbers[3] = [1, 2, 3].     // ✓ OK
int mixed[3] = [1, "two", 3].   // ❌ Type error!
string text = numbers.           // ❌ Type error!
int value = numbers["0"].        // ❌ Type error! (index must be int)
```

---

## v1.2.0 - Multi-File Projects! (November 2025)

### 🎉 Major Features

#### Multi-File Module System
Era now supports splitting code across multiple files!

**Example:**

```era
// File: math.era
era Math {
    track int a, int b(add) -> int {
        return a + b.
    }
}

// File: main.era
use Math.  // Import Math module

era App {
    track void(main) -> int {
        int result = Math.add(10, 20).
        [Backstage sing: "Result: %d", result].
        return 0.
    }
}
```

**Compile:**
```bash
$ ./erac main.era
Multi-file project detected, resolving modules...
Loaded 2 module(s):
  - Math
  - main
✓ Type checking passed
Successfully compiled to: main
```

**Features:**
- ✅ Automatic module discovery
- ✅ Dependency resolution
- ✅ Topological sorting (correct compile order)
- ✅ Type checking across modules
- ✅ Zero configuration needed
- ✅ Case-insensitive file matching

**How it Works:**
1. Write `use ModuleName.` in your Era code
2. Compiler finds `modulename.era` automatically
3. Recursively loads all dependencies
4. Compiles in correct order
5. Type checks everything together

**Benefits:**
- 📦 **Better organization** - Split large projects into logical modules
- 🔍 **Type safety** - Type checking works across module boundaries
- 🚀 **No build files needed** - Just use `use ModuleName.`
- ⚡ **Automatic** - Compiler handles everything

See `MULTIFILE.md` for complete documentation.

---

## v1.1.0 - Type Checking Added! (November 2025)

### 🎉 Major Features

#### Type Checking System
Era now catches type errors **before** compilation!

**Before:**
```era
string text = "hello".
int num = text.  // Compiled, but gave garbage at runtime! 😱
```

**After:**
```bash
$ ./erac myfile.era
Type checking failed with 1 error(s):
  • Type mismatch: cannot assign 'string' to variable 'num' of type 'int'
```

**What's Checked:**
- ✅ Variable assignments (`int x = "text"` → ERROR)
- ✅ Function arguments (`add("hello", "world")` when expecting `int` → ERROR)
- ✅ Return types (returning `string` from `int` function → ERROR)
- ✅ Binary operations (`"text" * 5` → ERROR)
- ✅ Conditional expressions (`if "text" { }` → ERROR, must be `bool`)
- ✅ Loop ranges (`for i in "start".."end"` → ERROR, must be `int`)

**Example Errors Caught:**

1. **Type Mismatch in Assignment:**
```era
string name = "Alice".
int age = name.  // ❌ Type error!
```
```
• Type mismatch: cannot assign 'string' to variable 'age' of type 'int'
```

2. **Wrong Function Arguments:**
```era
track int a, int b(add) -> int {
    return a + b.
}

track void(main) -> int {
    int result = add("5", "10").  // ❌ Type error!
}
```
```
• Type mismatch in argument 1 of function 'add': expected 'int', got 'string'
```

3. **Wrong Return Type:**
```era
track void(getAge) -> int {
    return "twenty-five".  // ❌ Type error!
}
```
```
• Type mismatch: returning 'string' from function with return type 'int'
```

4. **Invalid Conditions:**
```era
if "hello" {  // ❌ Type error!
    [Backstage sing: "This is wrong"].
}
```
```
• Type mismatch: if condition must be 'bool', got 'string'
```

### ✨ Other Improvements

#### Printf-Style Format Strings
Added easier output formatting:

```era
// Old way (still works):
[Backstage sing: "Age: " + age].

// New way (recommended):
[Backstage sing: "Age: %d", age].
```

**Format Specifiers:**
- `%d` / `%i` → `int`
- `%f` → `double`
- `%s` → `string`
- `%b` → `bool` (Era-specific!)
- `%%` → Literal `%`

#### Type Conversion Functions
Added to Backstage standard library:

```era
string input = [Backstage input: "Enter number: "].
int num = [Backstage parseInt: input].
double decimal = [Backstage parseDouble: input].
```

### 📝 Technical Details

**Symbol Table:**
- Tracks all variables and functions
- Maintains scope (global, function-local)
- Prevents duplicate declarations

**Type Inference:**
- Automatic `int` → `double` promotion
- Smart handling of string concatenation
- Validates all expressions recursively

**Compilation Pipeline:**
```
Source Code
    ↓
Lexer (tokenize)
    ↓
Parser (build AST)
    ↓
Type Checker (NEW! validate types) ← Catches errors here!
    ↓
Transpiler (generate C)
    ↓
GCC/Clang (compile to binary)
```

### 🔧 Breaking Changes

None! All existing Era code continues to work.

### 📊 Impact

- 🔴 **Critical bugs prevented** - No more runtime type errors
- 🟢 **Better developer experience** - Errors caught immediately
- 🟡 **Safer code** - Type safety without sacrificing simplicity

---

## v1.0.0 - Initial Release (November 2025)

### Features

- Single-file Era programs
- Basic types: `int`, `double`, `string`, `bool`
- Functions (tracks), conditionals, loops
- C transpilation
- Backstage standard library
- Format strings for output
- User input and file I/O

---

**Next Up:** Multi-file projects, arrays/lists, structs!

See `ROADMAP.md` for future plans.
