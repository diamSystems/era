# Structs in Era - v1.5.0

## Overview

Era now supports **structs** - custom data types with named fields. This is a major milestone toward object-oriented programming!

---

## Syntax

### Defining a Struct

```era
struct StructName {
    type field1.
    type field2.
    type field3.
}
```

### Example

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
```

---

## Using Structs

### Declaration

```era
Point p.
Person alice.
```

### Field Assignment

```era
p.x = 10.
p.y = 20.

alice.name = "Alice".
alice.age = 30.
alice.height = 5.6.
```

### Field Access

```era
int x_coord = p.x.
string name = alice.name.

[Backstage sing: "Point: (%d, %d)", p.x, p.y].
[Backstage sing: "Person: %s", alice.name].
```

---

## Nested Structs

Structs can contain other struct types!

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
    
    // Assign nested structs
    Point p1.
    p1.x = 0.
    p1.y = 0.
    rect.topLeft = p1.
    
    // Access nested fields
    Point tl = rect.topLeft.
    [Backstage sing: "Top-left: (%d, %d)", tl.x, tl.y].
    
    return 0.
}
```

---

## Type Checking

All struct operations are fully type-checked at compile time!

### Valid

```era
struct Point {
    int x.
    int y.
}

Point p.
p.x = 10.        // ✅ OK: int to int
p.y = 20.        // ✅ OK: int to int
```

### Type Errors

```era
p.x = "hello".   // ❌ Error: cannot assign string to int field
p.z = 10.        // ❌ Error: struct Point has no field 'z'

string s = p.x.  // ❌ Error: cannot assign int to string
```

---

## Complete Example

```era
use Backstage.

era StructDemo {
    struct Point {
        int x.
        int y.
    }
    
    struct Person {
        string name.
        int age.
        double height.
    }
    
    struct Rectangle {
        Point topLeft.
        Point bottomRight.
    }
    
    track void(main) -> int {
        // Basic struct
        Point p1.
        p1.x = 10.
        p1.y = 20.
        [Backstage sing: "Point: (%d, %d)", p1.x, p1.y].
        
        // Multiple types
        Person alice.
        alice.name = "Alice".
        alice.age = 30.
        alice.height = 5.6.
        [Backstage sing: "Person: %s, age %d", alice.name, alice.age].
        
        // Nested structs
        Point p2.
        p2.x = 100.
        p2.y = 200.
        
        Rectangle rect.
        rect.topLeft = p1.
        rect.bottomRight = p2.
        
        Point tl = rect.topLeft.
        Point br = rect.bottomRight.
        
        int width = br.x - tl.x.
        int height = br.y - tl.y.
        [Backstage sing: "Rectangle: %d x %d", width, height].
        
        return 0.
    }
}
```

---

## Generated C Code

Era structs transpile to C `typedef struct`:

**Era:**
```era
struct Point {
    int x.
    int y.
}

Point p.
p.x = 10.
p.y = 20.
```

**Generated C:**
```c
typedef struct Point {
    int x;
    int y;
} Point;

Point p;
p.x = 10;
p.y = 20;
```

---

## Supported Field Types

- ✅ `int`
- ✅ `double`
- ✅ `string`
- ✅ `bool`
- ✅ Other struct types (nested structs)
- ✅ Arrays (e.g., `int[5]`)

---

## Features

### ✅ Implemented

- **Struct definitions** - Define custom types
- **Field access** - Read struct fields
- **Field assignment** - Write struct fields
- **Nested structs** - Structs containing structs
- **Type checking** - Full compile-time validation
- **Arrays of structs** - Coming soon!

### 🚧 Coming Next (v1.6.0)

- **Constructors** - Initialize structs with `new`
- **Methods** - Functions attached to structs
- **this/self** - Reference to current instance

---

## Limitations (Current Version)

1. **No constructors yet** - Must assign fields individually
2. **No methods yet** - Can't attach functions to structs
3. **No default values** - Fields are uninitialized
4. **No array of structs** - `Point[10]` not yet supported

These will be added in upcoming versions!

---

## Benefits

### Data Organization

**Before (separate variables):**
```era
int player_x.
int player_y.
string player_name.
int player_health.
```

**After (struct):**
```era
struct Player {
    int x.
    int y.
    string name.
    int health.
}

Player p.
p.x = 10.
p.name = "Hero".
```

### Type Safety

```era
struct Config {
    int width.
    int height.
}

Config cfg.
cfg.width = 800.
cfg.height = "600".  // ❌ Compile error! Can't assign string to int
```

### Cleaner APIs

**Before:**
```era
track int x, int y, int w, int h(createWindow) -> void.
```

**After:**
```era
struct Point { int x. int y. }
struct Size { int width. int height. }

track Point pos, Size size(createWindow) -> void.
```

---

## Implementation Details

### Parser

- Added `struct` keyword
- Parse struct definitions in era body
- Parse struct types in variable declarations
- Parse field access (`.` operator)

### Type Checker

- Register struct definitions
- Validate struct field access
- Check field types match
- Ensure fields exist

### Transpiler

- Generate C `typedef struct`
- Transpile field access to C
- Handle nested struct fields

---

## Examples

See `examples/struct_test.era` for complete working examples!

---

## Roadmap

### v1.5.0 ✅ (Current)
- Struct definitions
- Field access/assignment
- Nested structs
- Type checking

### v1.6.0 (Next)
- Constructors (`Point.new(10, 20)`)
- Methods on structs
- `this` keyword

### v1.7.0
- Default field values
- Struct arrays
- Struct initialization syntax

### v2.0.0
- Full OOP support
- Inheritance
- Interfaces

---

## Conclusion

**Structs are now fully implemented and working!**

This unlocks:
- ✅ Better code organization
- ✅ Type-safe data structures
- ✅ Foundation for OOP
- ✅ Ready for GUI frameworks (Stage!)

**Next step:** Constructors and methods → Stage GUI framework! 🎭

---

*Era Language v1.5.0 - Built with structs!* 🏗️
