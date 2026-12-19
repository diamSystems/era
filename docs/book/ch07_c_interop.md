# Chapter 7 – C Interop & Native Helpers

Era’s `c { ... }` blocks let you call into C directly, wrap third-party libraries, or drop down for performance-critical sections. This chapter explains how to structure extern declarations, manage linkage, and integrate with build flags.

---

## 7.1 Extern Tracks

Declare the signature in Era, implement in C:

```era
era NativeMath {
    extern track int x(square) -> int.

    c {
        int square(int x) {
            return x * x;
        }
    }
}
```

- Use `extern track` so the type checker knows the function exists.
- Inside the `c` block, either reimplement or include a header.

If you omit `extern track`, the type checker assumes return type `int` (fallback for quick experiments).

---

## 7.2 Embedding Headers & Libraries

Include C headers within the block:

```era
c {
    #include <math.h>
    double hypotenuse(double a, double b) {
        return sqrt((a * a) + (b * b));
    }
}
```

Link additional libraries when invoking `erac`:

```bash
erac demo.era -o demo --cc "gcc -lraylib"
```

(Wrapper scripts often capture these flags; consider `Makefile` or shell helpers.)

---

## 7.3 Struct Interop

To expose C structs, mirror their layout in Era records and ensure the C side uses matching definitions. Alternatively, operate through opaque pointers handled entirely in C and bridge via helper tracks.

```era
era Timer {
    extern track void(now_ns) -> double.

    c {
        #include <time.h>
        double now_ns(void) {
            struct timespec ts;
            clock_gettime(CLOCK_MONOTONIC, &ts);
            return ts.tv_sec * 1e9 + ts.tv_nsec;
        }
    }
}
```

---

## 7.4 Wrapping a Library – Raylib Example

```era
use Backstage.

era RaylibWrapper {
    extern track int width, int height, string title(InitWindow) -> void.
    extern track void(CloseWindow) -> void.
    extern track void(WindowShouldClose) -> bool.
    extern track void(BeginDrawing) -> void.
    extern track void(EndDrawing) -> void.
    extern track int color(ClearBackground) -> void.

    c {
        #include "raylib.h"

        void InitWindow(int width, int height, const char *title) {
            ::InitWindow(width, height, title);
        }
        void CloseWindow(void) {
            ::CloseWindow();
        }
        bool WindowShouldClose(void) {
            return ::WindowShouldClose();
        }
        void BeginDrawing(void) {
            ::BeginDrawing();
        }
        void EndDrawing(void) {
            ::EndDrawing();
        }
        void ClearBackground(int color) {
            ::ClearBackground((Color){ color, color, color, 255 });
        }
    }

    track void(main) -> int {
        InitWindow(640, 360, "Era + Raylib").
        while not WindowShouldClose() {
            BeginDrawing().
            ClearBackground(50).
            [Backstage sing: "Rendering..."].
            EndDrawing().
        }
        CloseWindow().
        return 0.
    }
}
```

Compile with `erac raylib_demo.era -o raydemo --cc "gcc -lraylib"` (adjust include/lib paths as needed).

---

## 7.5 Calling Era from C

Advanced: expose Era tracks to C by declaring them `extern` on the C side and calling through function pointers. This requires stable naming (Era emits `EraName_trackName`) and manual header generation—future tooling will provide `.h` files automatically.

---

## 7.6 Exercises

1. **Random Words** – Wrap a C word list (array of strings) and expose `getRandomWord()` to Era.
2. **Image Blitter** – Use `stb_image.h` inside a `c` block to load PNG data, then expose a simplified API (`loadImage`, `width`, `height`).
3. **System Monitor** – Embed a small C helper that reads `/proc/stat` (Linux) or platform-specific APIs to show CPU usage.
