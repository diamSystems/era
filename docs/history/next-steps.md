> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era - Quick Next Steps 🚀

A simplified view of what's next for Era language.

---

## 🔴 Must Have (Critical)

### 1. Type Checking
**Why:** Catch `int x = "hello"` type errors before running  
**How:** Build symbol table, check types during parsing  
**Effort:** 2-3 weeks

### 2. Multi-File Projects
**Why:** Can't build real apps in one file  
**How:** Support `use MyModule` to import other .era files  
**Effort:** 3-4 weeks  
**Example:**
```era
// math.era
era Math {
    track int a, int b(add) -> int { ... }
}

// main.era
use Math.
track void(main) -> int {
    int x = Math.add(5, 3).
}
```

---

## 🟡 Really Important (High Priority)

### 3. Arrays & Lists
**Why:** Need to work with collections of data  
**Effort:** 2 weeks  
**Example:**
```era
int numbers[5] = [1, 2, 3, 4, 5].
list[string] names.
names.append("Alice").

for num in numbers {
    [Backstage sing: "%d", num].
}
```

### 4. Structs
**Why:** Group related data together  
**Effort:** 1-2 weeks  
**Example:**
```era
struct Person {
    string name.
    int age.
}

Person p.
p.name = "Bob".
p.age = 30.
```

### 5. Better Error Messages
**Why:** Help developers fix mistakes faster  
**Effort:** 1 week  
**Example:**
```
Error: Type mismatch at line 5
  |
5 | int age = input.
  |           ^^^^^ expected 'int', found 'string'
  |
Help: Use [Backstage parseInt: input] to convert
```

### 6. More Standard Library
**Why:** Make Era practical for real projects  
**Add:**
- Math: `sqrt()`, `pow()`, `abs()`, `random()`
- String: `split()`, `join()`, `replace()`, `trim()`
- File: `exists()`, `listDir()`, `deleteFile()`
- JSON: `parseJSON()`, `toJSON()`

---

## 🟢 Nice to Have (Medium Priority)

### 7. IDE Support
**Why:** Autocomplete, error checking in editor  
**How:** Implement Language Server Protocol (LSP)  
**Effort:** 4-6 weeks

### 8. Testing Framework
**Why:** Write reliable code  
**Example:**
```era
test "math works" {
    assert(2 + 2 == 4).
}
```

### 9. Package Manager
**Why:** Use third-party libraries  
**How:** `era install http-client`

---

## 🎯 Start Here

**Week 1-2:** Type checking  
**Week 3-5:** Arrays/Lists  
**Week 6-9:** Multi-file projects  
**Week 10+:** Structs, better errors, stdlib

---

## Quick Wins (Can Do Now)

These are easy additions that add value:

✅ **More Backstage functions** (1 day each)
- `[Backstage random: min, max]`
- `[Backstage sleep: milliseconds]`
- `String.length(str)`
- `String.toUpper(str)`

✅ **Better compiler messages** (2-3 days)
- Show context around errors
- Suggest fixes

✅ **More examples** (ongoing)
- Game examples
- Web scraper
- Todo list app

---

## File Organization (Future)

```
myproject/
├── era.toml              # Project config
├── src/
│   ├── main.era         # Entry point
│   ├── utils.era        # Helpers
│   └── models.era       # Data structures
└── build/               # Output
```

Build entire project:
```bash
erac build
```

---

## The Big Picture

```
Phase 1 (Now): Single-file programs ✅
Phase 2 (Next): Multi-file projects
Phase 3 (Future): Full ecosystem (packages, IDE, testing)
```

---

**See `ROADMAP.md` for detailed technical specifications.**
