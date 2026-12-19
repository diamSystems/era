# Chapter 10 – Collections, Strings & the Daemon Runtime

This chapter covers the features that make Era practical for real programs: managed lists, string helpers, iteration over collections, the garbage collector's contract, and the Backstage APIs used to write system daemons.

All examples compile with `erac` as of the current toolchain.

---

## 10.1 `list[T]` — managed arrays

`list[T]` is a heap-allocated, garbage-collected sequence. Declare one with a type and optionally a literal:

```era
use Backstage.

era Lists {
    track void(main) -> int {
        list[int] nums = [1, 2, 3].
        list[string] words.

        nums.push(4).                 // append
        words.push("Era").
        words.push("rocks").

        [Backstage sing: "len=%d first=%d", nums.len(), nums[0]].
        [Backstage sing: "item=%s", words[1]].

        nums.set(0, 99).              // nums[0] == 99
        int last = nums.pop().        // removes and returns 4
        [Backstage sing: "popped=%d", last].

        int removed = nums.remove(1). // removes and returns element at 1
        [Backstage sing: "removed=%d len=%d", removed, nums.len()].
        return 0.
    }
}
```

Notes:

- `push`, `set`, `pop`, `remove` and `len` are methods — call them with dot syntax.
- `pop()` and `remove(i)` **return** the removed element.
- Indexing is `xs[i]`; out-of-range reads return a default value.
- `list[string]` contents are marked by the garbage collector — strings
  inside lists survive collection.
- List literals work in declarations *and* assignments:
  `nums = [7, 8, 9].`

`[Backstage splitAll: text, ","]` returns a `list[string]` — the standard
way to turn delimited text into a list.

---

## 10.2 String helpers

Strings are GC-managed `char*` values; literals allocate automatically.

```era
string s = "  Hello, World!  ".
[Backstage sing: "[%s]", [Backstage trim: s]].
[Backstage sing: "starts=%b ends=%b",
    [Backstage startsWith: s, "  He"],
    [Backstage endsWith: s, "!  "]].
[Backstage sing: "replaced=%s",
    [Backstage replace: "a-b-a", "a", "x"]].   // "x-b-x" — replaces ALL
```

| Helper | Signature | Notes |
|---|---|---|
| `trim` | `string -> string` | strips leading/trailing whitespace |
| `startsWith` / `endsWith` | `(string, string) -> bool` | |
| `replace` | `(string, old, new) -> string` | replaces **all** occurrences |
| `splitAll` | `(string, delim) -> list[string]` | literal delimiter, not a char set |
| `substring` | `(string, start, end) -> string` | end-exclusive |
| `length` | `string -> int` | |
| `contains` | `(string, substr) -> bool` | |

`splitAll` matches the delimiter **literally** — `splitAll("a.b.c", ".")`
gives `["a","b","c"]`, and `","` won't split on spaces.

Char literals `'x'` produce 1-character strings, so delimiter checks are
easy:

```era
string ch = "|".
if ch == '|' {
    // ...
}.
```

---

## 10.3 Iteration

`for x in collection` iterates lists, arrays and struct-field lists:

```era
list[string] names = ["ada", "grace", "linus"].
for n in names {
    [Backstage sing: "hello %s", n].
}.

// Ranges still work — end-exclusive:
for i in 0..names.len() {
    [Backstage sing: "%d: %s", i, names[i]].
}.
```

Inside the loop body, `x` has the element type — `string` here — so you
can pass it straight to string helpers.

`break` and `continue` are supported in `for` and `while` loops.

---

## 10.4 The garbage collector — what you must know

Era uses a precise mark-and-sweep collector (`gc.c`). The transpiler
roots every `string` and `list[...]` variable automatically — locals are
rooted on declaration and unrooted when their scope exits; globals live
for the program's duration. Struct fields of GC types (`string`,
`list[...]`) are rooted too, including `this.field` inside methods.

Two practical rules:

1. **You don't manage memory.** Don't free anything; don't worry about
   lifetimes. Long-lived state should live in globals or structs.
2. **Objects survive one GC cycle after allocation** (a tenure grace
   period), so temporaries inside expressions are safe:
   `f(g(), "literal")` won't collect its own arguments mid-call.

You can force a collection for testing:

```era
[Backstage gc_collect:].
[Backstage gc_stats:].
```

---

## 10.5 Backstage for daemons & system tools

The daemon-side API surface — everything the diamos-* daemons use:

### Time

| Function | Returns |
|---|---|
| `[Backstage epochSec]` | current Unix time, `int` seconds |
| `[Backstage epochNow]` | current Unix time, `double` |
| `[Backstage localHour]` | hour of day, `int` |
| `[Backstage monoNow]` | monotonic clock, `double` seconds |
| `[Backstage sleep: s]` / `[Backstage sleepMs: ms]` | pause |
| `[Backstage now]` | human-readable timestamp string |

### Processes & files

| Function | Purpose |
|---|---|
| `[Backstage getpid]` / `[Backstage geteuid]` | process identity |
| `[Backstage kill: pid, sig]` | send a signal |
| `[Backstage execCapture: cmd]` | run a command, return trimmed stdout |
| `[Backstage system: cmd]` | run a command, return exit status |
| `[Backstage env: "NAME"]` | environment variable (`""` if unset) |
| `[Backstage environGet: pid, "NAME"]` | var from `/proc/<pid>/environ` |
| `[Backstage fileExists:]` `[Backstage isDir:]` `[Backstage fileSize:]` | file tests |
| `[Backstage readFile:]` `[Backstage writeFile:path, data]` | file I/O |
| `[Backstage makeDir:]` `[Backstage removeFile:]` `[Backstage renameFile:a, b]` | fs ops |
| `[Backstage listDir:]` | newline-separated entry names |
| `[Backstage readLink:]` | `readlink` target |
| `[Backstage glob: "/sys/class/net/*"]` | `list[string]` of matches |
| `[Backstage warmFile: path, maxBytes]` | page-cache warming (prefetch) |

### Text processing

| Function | Purpose |
|---|---|
| `[Backstage words: text]` | whitespace tokenizer → `list[string]` |
| `[Backstage parseInt:]` / `[Backstage parseDouble:]` | string → number |
| `[Backstage regexMatch: text, pattern]` | POSIX ERE test → `bool` |

### JSON

| Function | Purpose |
|---|---|
| `[Backstage jsonGet: json, "a.b.c"]` | dotted-path lookup; arrays via numeric segments (`"items.0.name"`); missing → `""` |
| `[Backstage jsonKeys: json, "a.b"]` | keys (or array indices `"0".."n-1"`) at a path; `""` = root |
| `[Backstage jsonEscape: str]` | escape for embedding in a JSON string literal |

Era reads JSON but doesn't serialize it — build JSON text by hand with
`jsonEscape` for string values (see `State.era` in diamos-sleep for the
pattern).

### Signals

```era
[Backstage installTermHandler:].        // once, early in main
daemonLoop().
// ...
while [Backstage termRequested:] == 0 {
    // work
}.
```

### Math

`sqrt`, `pow`, `abs`, `random(min, max)` — plus full `c { }` escape
hatch for anything else (Chapter 7).

---

## 10.6 A complete daemon skeleton

```era
use Backstage.

era MiniDaemon {
    track void(main) -> int {
        [Backstage installTermHandler:].
        [Backstage sing: "mini-daemon starting (pid %d)", [Backstage getpid:]].

        while [Backstage termRequested:] == 0 {
            string status = [Backstage readFile: "/run/mini.status"].
            [Backstage sing: "tick: %s", [Backstage trim: status]].
            [Backstage sleepMs: 5000].
        }.
        [Backstage sing: "mini-daemon exiting"].
        return 0.
    }
}
```

Compile with `erac main.era -o mini-daemon` — the binary is a few
dozen KB, statically contains the Backstage runtime, and needs nothing
but libc.

---

## 10.7 Exercises

1. **Word frequency** – Read a file, `splitAll` on whitespace, count
   occurrences in a parallel `list[string]`/`list[int]` pair, print the
   top 5.
2. **`/proc` scanner** – `glob("/proc/[0-9]*/comm")`, `readFile` each,
   print pid → comm pairs.
3. **JSON config** – Hand-write a small JSON config file, read it with
   `jsonGet`, and use `jsonKeys` to enumerate a list of sections.
4. **Signal-aware worker** – Extend the skeleton above to write a
   heartbeat file every second and exit cleanly on SIGTERM.

The real-world examples live in the diamos-build tree:
`src/diamos-prefetch/daemon/era/` and `src/diamos-sleep/daemon/era/`
are complete multi-module daemons built entirely from these APIs.
