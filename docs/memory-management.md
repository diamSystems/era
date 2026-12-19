> **Note:** the `list[T]` examples below are design discussion. `list` types are not usable in statements yet (see [known-issues.md](known-issues.md)); strings are the GC-managed type today.

# Memory Management in Era

## Current Status (v1.3.0)

### Simple String Pool Approach

Era currently uses a **string pool** for basic memory management:

```c
// Fixed-size pool
#define BACKSTAGE_STRING_POOL_SIZE 1024

typedef struct {
    char* strings[1024];
    int count;
} StringPool;
```

**How it works:**
1. All dynamically allocated strings are stored in a global pool
2. Pool tracks up to 1024 string pointers
3. `era_cleanup_strings()` frees all strings on program exit

**Example:**
```c
char* result = era_concat("Hello", " World");
// Stored in pool automatically
_era_string_pool.strings[count++] = result;
```

---

## ❌ Current Problems

### 1. Fixed Pool Size
```era
// This will crash after 1024 concatenations!
track void(test) -> void {
    int i = 0.
    while i < 2000 {
        string s = "Hello" + "World".  // Allocates memory
        i = i + 1.
    }
}
```

**Error:** `String pool overflow` after 1024 iterations

### 2. No Runtime Deallocation
```era
track void(longRunning) -> void {
    while true {
        string data = processLargeFile().  // Keeps allocating
        // Old strings never freed - memory leak!
    }
}
```

### 3. Limited to Strings Only
```era
// Future features that need heap allocation:
list[int] numbers.     // Dynamic list - needs malloc
struct Person p.        // Struct on heap - needs malloc  
string large = repeat("x", 1000000).  // Large allocation
```

---

## 🚀 Solution: Garbage Collection

### Proposed: Mark-and-Sweep GC

A classic, simple GC that works great for Era's use case.

### How Mark-and-Sweep Works

#### 1. **Allocation Phase**
```
User code runs → Allocates objects → Tracks in linked list
```

#### 2. **Mark Phase** (when GC triggers)
```
Start from "roots" (local variables, globals)
→ Mark all reachable objects
→ Recursively mark objects they reference
```

#### 3. **Sweep Phase**
```
Walk all allocated objects
→ If marked: Keep it (unmark for next cycle)
→ If unmarked: Free it (unreachable = garbage)
```

---

## 📋 Implementation Plan

### Phase 1: GC Infrastructure

**File: `erac/runtime/gc.h`**
```c
typedef struct EraObject {
    bool marked;              // GC mark bit
    size_t size;              // Object size
    EraObjectType type;       // string, array, etc.
    struct EraObject* next;   // Linked list
} EraObject;

// GC state
typedef struct {
    EraObject* first_object;   // All allocated objects
    size_t bytes_allocated;    // Current heap size
    size_t next_gc;            // Trigger GC threshold
} EraGC;
```

**Core Functions:**
```c
void* era_gc_alloc(size_t size, EraObjectType type);
void era_gc_collect(void);          // Run GC
void era_gc_mark_object(void* obj); // Mark as reachable
```

### Phase 2: Compiler Integration

**Transpiler changes:**

1. **Track stack variables (GC roots)**
```c
// Generated C code
int main() {
    // Register local variables as GC roots
    string name;
    era_gc_add_root(&name);
    
    name = "Alice";
    
    // Deregister on scope exit
    era_gc_remove_root(&name);
}
```

2. **Trigger GC automatically**
```c
void* era_gc_alloc(size_t size) {
    if (bytes_allocated > next_gc) {
        era_gc_collect();  // Automatic GC
    }
    // ... allocate ...
}
```

### Phase 3: Replace String Pool

**Old (current):**
```c
char* era_concat(const char* s1, const char* s2) {
    char* result = malloc(len);
    _era_string_pool.strings[count++] = result;  // Pool
    return result;
}
```

**New (with GC):**
```c
char* era_concat(const char* s1, const char* s2) {
    char* result = era_gc_alloc(len, ERA_OBJ_STRING);
    // GC tracks it automatically!
    return result;
}
```

---

## 📊 GC Performance

### When GC Runs

**Automatic triggering:**
```
Initial threshold: 100KB allocated
After first GC:    200KB (doubled)
After second GC:   400KB (doubled again)
...
```

**Manual triggering:**
```era
// Future Era syntax
[Backstage gc]  // Force GC run
```

### Example: String Concatenation

**Without GC (current):**
```
Iteration 1:    "Hello" + "World" → malloc (pool slot 0)
Iteration 2:    "Hello" + "World" → malloc (pool slot 1)
...
Iteration 1024: "Hello" + "World" → CRASH! Pool full
```

**With GC:**
```
Iteration 1:     malloc 11 bytes (11 bytes total)
Iteration 2:     malloc 11 bytes (22 bytes total)
...
Iteration 100:   malloc 11 bytes (1100 bytes) → GC triggers!
                 → Mark reachable (just current string)
                 → Sweep 99 old strings
                 → Free 1089 bytes
                 → Continue with 11 bytes
```

---

## 🎯 Benefits of GC

### 1. **No More Pool Limits**
```era
// This now works forever!
while true {
    string s = "test" + "ing".
    [Backstage sing: s].
    // Old strings automatically freed
}
```

### 2. **Memory Efficient**
```era
track void(processFiles) -> void {
    int i = 0.
    while i < 10000 {
        string content = [Backstage readFile: "data.txt"].
        // Process content...
        i = i + 1.
        // GC frees old content automatically
    }
}
```

### 3. **Supports Future Features**
```era
// Dynamic lists (future feature)
list[string] names.
names.append("Alice").
names.append("Bob").
// GC manages list memory

// Structs (future feature)
struct Person {
    string name.
    int age.
}

Person p.
p.name = "Charlie".  // GC tracks this
```

---

## 🔧 Implementation Details

### Object Header Layout

```
Every allocated object:

[EraObject Header | Actual Data]
   16 bytes            N bytes

Header contains:
- type:   1 byte  (string, array, list, etc.)
- marked: 1 byte  (GC mark bit)
- size:   8 bytes (object size)
- next:   8 bytes (pointer to next object)
```

### GC Root Stack

```c
// Transpiler-generated code tracks locals
typedef struct {
    void** roots[1024];  // Pointers to local vars
    int count;
} RootStack;

// Function entry
void some_function() {
    string name;
    era_gc_add_root(&name);  // Track this local
    
    // ... function body ...
    
    era_gc_remove_root(&name);  // Untrack on exit
}
```

### Mark Algorithm

```c
void era_gc_mark_object(void* ptr) {
    if (!ptr) return;
    
    EraObject* obj = GET_HEADER(ptr);
    if (obj->marked) return;  // Already marked
    
    obj->marked = true;
    
    // Recursively mark referenced objects
    if (obj->type == ERA_OBJ_ARRAY) {
        // Mark array elements
    } else if (obj->type == ERA_OBJ_STRUCT) {
        // Mark struct fields
    }
}
```

### Sweep Algorithm

```c
void era_gc_sweep() {
    EraObject** obj = &gc.first_object;
    
    while (*obj) {
        if (!(*obj)->marked) {
            // Unreachable - free it
            EraObject* garbage = *obj;
            *obj = garbage->next;
            free(garbage);
            stats.objects_freed++;
        } else {
            // Keep it, unmark for next cycle
            (*obj)->marked = false;
            obj = &(*obj)->next;
        }
    }
}
```

---

## 📈 Migration Path

### Step 1: Add GC (Non-Breaking)
- Implement GC alongside current string pool
- Add `--gc` flag to compiler
- Test with existing programs

### Step 2: Make GC Default
- Enable GC by default
- Keep string pool as fallback with `--no-gc`

### Step 3: Remove String Pool
- Delete old pool code
- GC is now the only memory manager

---

## 🎓 Alternative Approaches

### 1. Reference Counting
```c
typedef struct {
    int ref_count;
    char data[];
} RefCountedString;

string s1 = "Hello";     // ref_count = 1
string s2 = s1;          // ref_count = 2
// s2 goes out of scope  // ref_count = 1
// s1 goes out of scope  // ref_count = 0 → free
```

**Pros:** Immediate deallocation, deterministic
**Cons:** Circular references leak, overhead on every assignment

### 2. Arena Allocator
```c
// Allocate in arenas, free whole arena at once
Arena* arena = arena_create();
string s1 = arena_alloc(arena, 100);
string s2 = arena_alloc(arena, 100);
arena_destroy(arena);  // Free everything
```

**Pros:** Fast, simple, predictable
**Cons:** All-or-nothing, can't free individual objects

### 3. Manual Memory Management
```era
// Expose to Era programmer (like C)
string s = [Backstage malloc: 100].
[Backstage free: s].
```

**Pros:** Maximum control
**Cons:** Burden on programmer, error-prone

---

## 🏆 Recommendation: Mark-and-Sweep GC

**Why:**
- ✅ **Automatic** - Programmers don't think about memory
- ✅ **Simple** - ~300 lines of C code
- ✅ **Extensible** - Works for strings, arrays, lists, structs
- ✅ **Proven** - Used in Lua, Ruby, early Java

**When:**
- After arrays ✅ (done)
- Before lists (need GC for dynamic allocation)
- Before structs (need GC for heap-allocated structs)

---

## 📝 Next Steps

1. **Implement GC** (`erac/runtime/gc.c`, `erac/runtime/gc.h`)
2. **Update transpiler** to track GC roots
3. **Replace string pool** with GC allocations
4. **Add GC stats** (`[Backstage gc_stats]`)
5. **Test thoroughly** with stress tests
6. **Document** in user guide

---

## 💡 Example: Before vs After

### Before (Current - String Pool)

```era
track void(test) -> int {
    int i = 0.
    while i < 2000 {
        string s = "Hello" + " World".
        [Backstage sing: s].
        i = i + 1.
    }
    return 0.
}
```

**Result:** ❌ Crashes at iteration 1024 (pool overflow)

### After (With GC)

```era
track void(test) -> int {
    int i = 0.
    while i < 2000 {
        string s = "Hello" + " World".
        [Backstage sing: s].
        i = i + 1.
    }
    return 0.
}
```

**Result:** ✅ Runs successfully
- GC triggers every ~100 iterations
- Frees old strings automatically
- Memory stays constant (~100 bytes)

---

## 🎯 Conclusion

**Current:** Simple string pool, limited to 1024 strings, no runtime deallocation

**Future:** Mark-and-sweep GC, unlimited objects, automatic memory management

**Timeline:** Implement in v1.4.0 (before lists/structs)

---

*Era v1.4.0: Automatic Memory Management* 🚀
