# Building GTK apps

Era can already call GTK 3: Era compiles to C, `extern track` declares C functions, and `erac` can link libraries for you.

```bash
erac examples/gtk/03_constructors.era --pkg-config gtk+-3.0
```

`--pkg-config gtk+-3.0` adds the output of `pkg-config --cflags --libs gtk+-3.0` to the C compiler command. You need GTK 3 and `pkg-config` installed (`brew install gtk+3 pkg-config` on macOS, `apt install libgtk-3-dev` on Debian/Ubuntu).

## Stage

`examples/gtk/Stage.era` is the start of a wrapper library, **Stage**, that gives GTK an Era-flavoured API built from structs with constructors:

```era-fragment
App app = App("com.example.hello").
Window window = Window(app).
window.setTitle("Hello").
window.setSize(500, 300).
window.show().
```

The examples, in order:

| File | Shows |
|------|-------|
| `01_raw_gtk.era` | calling GTK functions directly through Stage's `extern` declarations |
| `02_stage_module.era` | the wrapper types used from another file (`use Stage.`): windows, a vertical box, three buttons |
| `03_constructors.era` | the whole thing in a single file, using the constructor syntax |
| `counter_api_sketch.era` | the API Era is aiming for; it only prints, no GTK |

## How GTK objects are represented

GTK objects are pointers. Stage declares them as Era `string` values (a `char*`) and passes them around opaquely. This works because only the pointer value matters across the call, and no C header is involved, so there are no type clashes.

## What is missing before real apps

The demos create widgets but never reach a working event loop. The blockers are language features rather than GTK problems:

1. **Callbacks.** GTK apps are driven by signals (`g_signal_connect`, and `activate` on the application), which need a function pointer. Era has no function-pointer type yet. Until it does, callbacks have to be written in a `c { }` block and registered from there.
2. **Window creation order.** GTK expects windows to be created inside the application's `activate` handler. Without callbacks the demos create the window directly, and GTK prints a warning.
3. **Nested access.** Chained access such as `window.layout.add(...)` isn't supported, which shapes how Stage's API has to look.

See [roadmap.md](roadmap.md) for the order I'd tackle these in.
