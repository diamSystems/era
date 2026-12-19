> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Roadmap to Stage (GTK Bindings for Era)

## 🎭 Vision: Stage - Era's GUI Framework

Your proposed API is **beautiful**! But Era needs a few more features first.

### Your Example (Target API)

```era
use Backstage.
use Stage.

era CounterApp {
    int count = 0.  // Global state
    
    track void(main) -> int {
        App app = App("com.example.counter").
        Window win = Window(app).
        win.title = "Era Stage Counter".
        
        Button button = Button("Tap Me").
        button.onClick {
            count = count + 1.
        }.
        
        return app.run().
    }
}
```

---

## ✅ What Era Has (v1.4.0)

| Feature | Status | Notes |
|---------|--------|-------|
| **Garbage Collector** | ✅ Ready | Perfect for GUI objects! |
| **Type Checking** | ✅ Ready | Ensures type safety |
| **Multi-file Modules** | ✅ Ready | Can have separate `Stage.era` |
| **Functions** | ✅ Ready | Parameters and return values |
| **Arrays** | ✅ Ready | Fixed-size arrays work |
| **Module calls** | ✅ Partial | `Module.function()` works |

---

## ❌ What Era Needs

### 1. **Structs/Objects** ⭐ CRITICAL

**Current:**
```era
// Can't do this yet:
Window win = Window(app).  // ❌ No constructors
win.title = "Hello".        // ❌ No field access
```

**Needed:**
```era
struct Window {
    string title.
    int width.
    int height.
    bool visible.
}

track void(main) -> int {
    Window win.
    win.title = "Hello".
    win.width = 400.
    [Backstage sing: "Title: %s", win.title].
}
```

### 2. **Constructors** ⭐ CRITICAL

**Needed:**
```era
struct App {
    string id.
    
    // Constructor
    track string appId(new) -> App {
        App instance.
        instance.id = appId.
        return instance.
    }
}

track void(main) -> int {
    App app = App.new("com.example").
    // Or with syntactic sugar:
    App app = App("com.example").  // Calls App.new()
}
```

### 3. **Methods (Functions on Structs)** ⭐ CRITICAL

**Current:**
```era
// Only works with modules:
[Backstage input: "prompt"].  // ✅ Works
```

**Needed:**
```era
struct Window {
    string title.
    
    track string newTitle(setTitle) -> void {
        // 'this' or 'self' refers to the instance
        this.title = newTitle.
    }
    
    track void(show) -> void {
        // Show the window
    }
}

track void(main) -> int {
    Window win.
    win.setTitle("Hello").  // Method call on instance
    win.show().
}
```

### 4. **Closures/Lambda Functions** (for callbacks)

**Your example:**
```era
button.onClick {
    count = count + 1.
    updateLabel(label).
}.
```

**This is actually:**
```era
button.onClick(lambda() {
    count = count + 1.
    updateLabel(label).
}).
```

**Needed:**
```era
// Define callback type
type Callback = track(void) -> void.

struct Button {
    Callback clickHandler.
    
    track Callback handler(onClick) -> void {
        this.clickHandler = handler.
    }
    
    track void(triggerClick) -> void {
        if this.clickHandler != null {
            this.clickHandler().  // Call the callback
        }
    }
}
```

### 5. **C FFI (Foreign Function Interface)** ⭐ CRITICAL

**Needed to call GTK:**
```era
// Bindings to C functions
extern track int* argc, char*** argv(gtk_init) -> void.
extern track int type(gtk_window_new) -> void*.
extern track void* window, string title(gtk_window_set_title) -> void.

struct Window {
    void* gtk_window.  // Pointer to C GTK window
    
    track void(new) -> Window {
        Window win.
        win.gtk_window = gtk_window_new(0).  // GTK_WINDOW_TOPLEVEL
        return win.
    }
    
    track string title(setTitle) -> void {
        gtk_window_set_title(this.gtk_window, title).
    }
}
```

### 6. **Global Variables** (outside tracks)

**Your example:**
```era
era CounterApp {
    int count = 0.  // ❌ Not supported yet
    
    track void(main) -> int {
        // ...
    }
}
```

**Needed:**
```era
era CounterApp {
    // Global module-level variables
    global int count = 0.
    global string appName = "Counter".
    
    track void(main) -> int {
        count = count + 1.  // Access global
        [Backstage sing: "Count: %d", count].
    }
}
```

### 7. **Tuples** (optional, for convenience)

**Your example:**
```era
win.size = (400, 250).  // Tuple
```

**Could work with:**
```era
struct Size {
    int width.
    int height.
}

win.size = Size(400, 250).
```

### 8. **Operator Overloading** (optional)

**For nicer syntax:**
```era
struct Point {
    int x.
    int y.
    
    track operator+(Point other) -> Point {
        return Point(this.x + other.x, this.y + other.y).
    }
}

Point p1 = Point(10, 20).
Point p2 = Point(5, 5).
Point p3 = p1 + p2.  // Point(15, 25)
```

---

## 📋 Implementation Priority

### Phase 1: Structs (v1.5.0) ⭐ START HERE

**Essential for GUI:**
```era
struct Window {
    string title.
    int width.
    int height.
}

track void(main) -> int {
    Window win.
    win.title = "Hello".
    win.width = 400.
    return 0.
}
```

**What to build:**
1. ✅ Parser: Parse `struct` keyword and field declarations
2. ✅ Type checker: Validate struct types and field access
3. ✅ Transpiler: Generate C structs
4. ✅ GC integration: Allocate structs on heap with GC

**Estimated effort:** 2-3 hours

---

### Phase 2: Constructors (v1.5.1)

**Essential for GUI:**
```era
struct Window {
    string title.
    
    track string t(new) -> Window {
        Window w.
        w.title = t.
        return w.
    }
}

Window win = Window.new("Hello").
```

**What to build:**
1. ✅ Parser: Special `new` track inside struct
2. ✅ Type checker: Validate constructor signature
3. ✅ Transpiler: Generate constructor function
4. ✅ Syntactic sugar: `Window("Hello")` → `Window.new("Hello")`

**Estimated effort:** 1-2 hours

---

### Phase 3: Methods (v1.6.0)

**Essential for GUI:**
```era
struct Window {
    string title.
    
    track string t(setTitle) -> void {
        this.title = t.
    }
}

Window win.
win.setTitle("Hello").
```

**What to build:**
1. ✅ Parser: Methods inside struct
2. ✅ Type checker: Implicit `this` parameter
3. ✅ Transpiler: Pass instance as first parameter
4. ✅ Syntax: `object.method()` → `StructName_method(object)`

**Estimated effort:** 2-3 hours

---

### Phase 4: C FFI (v1.7.0) ⭐ CRITICAL FOR GTK

**Essential for GTK bindings:**
```era
// Declare external C function
extern track void(gtk_init) -> void.
extern track int type(gtk_window_new) -> void*.

track void(main) -> int {
    gtk_init().
    void* window = gtk_window_new(0).
    return 0.
}
```

**What to build:**
1. ✅ Parser: `extern` keyword for C functions
2. ✅ Type checker: Allow `void*` pointer type
3. ✅ Transpiler: Generate C function declarations
4. ✅ Linker: Link with `-lgtk-3` or `-lgtk-4`

**Estimated effort:** 3-4 hours

---

### Phase 5: Closures/Callbacks (v1.8.0)

**For event handlers:**
```era
button.onClick {
    count = count + 1.
}.
```

**What to build:**
1. ✅ Parser: Lambda syntax `{ ... }`
2. ✅ Type checker: Function types
3. ✅ Transpiler: Generate C function pointers
4. ✅ Closure capture: Capture surrounding variables

**Estimated effort:** 4-5 hours

---

### Phase 6: Stage Library (v2.0.0) 🎭

**The actual GTK wrapper:**

**File: `Stage.era`**
```era
use Backstage.

era Stage {
    // GTK initialization
    track void(init) -> void {
        extern_gtk_init().
    }
    
    struct App {
        string appId.
        void* gtk_app.
        
        track string id(new) -> App {
            App instance.
            instance.appId = id.
            instance.gtk_app = extern_gtk_application_new(id, 0).
            return instance.
        }
        
        track void(run) -> int {
            return extern_g_application_run(this.gtk_app, 0, null).
        }
    }
    
    struct Window {
        void* gtk_window.
        string title.
        
        track App app(new) -> Window {
            Window win.
            win.gtk_window = extern_gtk_application_window_new(app.gtk_app).
            return win.
        }
        
        track string t(setTitle) -> void {
            this.title = t.
            extern_gtk_window_set_title(this.gtk_window, t).
        }
        
        track int w, int h(setSize) -> void {
            extern_gtk_window_set_default_size(this.gtk_window, w, h).
        }
        
        track void(show) -> void {
            extern_gtk_widget_show_all(this.gtk_window).
        }
    }
    
    struct Button {
        void* gtk_button.
        string label.
        
        track string lbl(new) -> Button {
            Button btn.
            btn.label = lbl.
            btn.gtk_button = extern_gtk_button_new_with_label(lbl).
            return btn.
        }
        
        track Callback handler(onClick) -> void {
            // Connect signal
            extern_g_signal_connect(this.gtk_button, "clicked", handler, null).
        }
    }
}
```

**Estimated effort:** 1-2 weeks for full Stage library

---

## 🎯 Minimal Viable Stage

**What you could build TODAY with Era v1.4.0:**

You can't do the nice object syntax yet, but you can make a **functional-style** wrapper:

```era
use Backstage.

era Stage {
    // Functional API (no objects yet)
    
    track string appId(createApp) -> int {
        // Call C GTK functions directly
        // Return an app ID (handle)
        return 1.
    }
    
    track int appId, string title(createWindow) -> int {
        // Create window, return window ID
        return 1.
    }
    
    track int windowId(showWindow) -> void {
        // Show the window
    }
    
    track int appId(runApp) -> int {
        // Run the app event loop
        return 0.
    }
}

era CounterApp {
    track void(main) -> int {
        int app = Stage.createApp("com.example.counter").
        int win = Stage.createWindow(app, "Era Stage Counter").
        Stage.showWindow(win).
        return Stage.runApp(app).
    }
}
```

**This works NOW** but isn't as nice as your proposed API.

---

## 📊 Feature Comparison

| Feature | Needed for Stage | Era v1.4.0 | Priority |
|---------|------------------|------------|----------|
| Structs | ✅ Yes | ❌ No | ⭐⭐⭐ |
| Constructors | ✅ Yes | ❌ No | ⭐⭐⭐ |
| Methods | ✅ Yes | ❌ No | ⭐⭐⭐ |
| C FFI | ✅ Yes | ❌ No | ⭐⭐⭐ |
| Closures | Nice to have | ❌ No | ⭐⭐ |
| Global vars | Nice to have | ❌ No | ⭐ |
| Tuples | Nice to have | ❌ No | ⭐ |

---

## 🚀 Recommended Path

### Step 1: Structs (NEXT!)

**This is the foundation for everything.**

```bash
# Implement structs
v1.5.0 - Struct definitions
       - Field declarations
       - Field access (struct.field)
       - Heap allocation with GC
```

### Step 2: Constructors + Methods

```bash
v1.6.0 - Constructors (new)
       - Methods on structs
       - 'this' keyword
```

### Step 3: C FFI

```bash
v1.7.0 - extern keyword
       - C function bindings
       - void* pointer type
       - Link with C libraries
```

### Step 4: Build Stage

```bash
v2.0.0 - Stage.era library
       - GTK bindings
       - High-level wrapper API
       - Examples and docs
```

---

## 💡 Alternative: Stage v1 (Functional)

**Build Stage TODAY using only functions:**

```era
use Stage.

era CounterApp {
    track void(main) -> int {
        // Functional API - no objects
        int app = Stage_app_new("com.example").
        int window = Stage_window_new(app, "Counter", 400, 250).
        int button = Stage_button_new("Tap Me").
        int label = Stage_label_new("Count: 0").
        
        Stage_window_add_child(window, button).
        Stage_window_show(window).
        
        return Stage_app_run(app).
    }
}
```

**Pros:**
- ✅ Works with Era v1.4.0
- ✅ No new language features needed
- ✅ Can build GTK apps NOW

**Cons:**
- ❌ Not as elegant as object syntax
- ❌ More verbose
- ❌ Uses integer handles instead of objects

---

## 🎯 My Recommendation

**Two-phase approach:**

### Phase 1: Build "Stage-Functional" (This Week)

- Use current Era v1.4.0
- Functional API only
- Prove GTK integration works
- Build real GUI apps

### Phase 2: Build "Stage-OOP" (Next Month)

- Implement structs/objects first
- Add constructors and methods
- Add C FFI
- Rewrite Stage with beautiful object API

---

## 📝 Next Steps

**Want to move forward? Here are your options:**

### Option A: Implement Structs First ⭐ RECOMMENDED

```
1. Implement struct syntax
2. Add field access
3. Integrate with GC
4. Then build Stage
```

**Time:** 1 week total

### Option B: Build Functional Stage Now

```
1. Write C wrapper for GTK
2. Create Era bindings
3. Build functional API
4. Ship apps today!
```

**Time:** 2-3 days

### Option C: Do Both!

```
1. Build functional Stage now (get GTK working)
2. Implement structs in parallel
3. Migrate to object API later
```

**Time:** Best of both worlds

---

## 🎭 The Vision

**Your proposed API is PERFECT!** It's:
- ✅ Clean and readable
- ✅ Type-safe
- ✅ Swifty and elegant
- ✅ Beginner-friendly

**We just need structs first.** Once we have those, Stage will be incredible!

---

**Which path do you want to take?**

1. **Implement structs now** → Then build Stage properly
2. **Build functional Stage now** → Get GTK working ASAP
3. **Do both in parallel** → Best of both worlds

I'm ready to start whichever you choose! 🚀
