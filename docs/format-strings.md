# Era Format Strings Reference

## Overview

Era's `[Backstage sing]` function supports **printf-style format strings** for easy output formatting, making it much simpler than string concatenation.

## Format Specifiers

| Specifier | Type | Description | Example |
|-----------|------|-------------|---------|
| `%d` | `int` | Integer (decimal) | `[Backstage sing: "Age: %d", 25]` → `Age: 25` |
| `%i` | `int` | Integer (same as %d) | `[Backstage sing: "Count: %i", 10]` → `Count: 10` |
| `%f` | `double` | Floating-point | `[Backstage sing: "Pi: %f", 3.14]` → `Pi: 3.14` |
| `%s` | `string` | String | `[Backstage sing: "Name: %s", "Alice"]` → `Name: Alice` |
| `%b` | `bool` | Boolean (Era-specific) | `[Backstage sing: "Active: %b", true]` → `Active: true` |
| `%%` | - | Literal percent sign | `[Backstage sing: "100%% done"]` → `100% done` |

## Basic Usage

### Simple Format

```era
int age = 25.
[Backstage sing: "Age: %d", age].
// Output: Age: 25
```

### Multiple Values

```era
string name = "Bob".
int age = 30.
[Backstage sing: "%s is %d years old", name, age].
// Output: Bob is 30 years old
```

### All Types

```era
string name = "Alice".
int score = 95.
double average = 94.5.
bool passed = true.

[Backstage sing: "Student: %s", name].
[Backstage sing: "Score: %d/100", score].
[Backstage sing: "Average: %f", average].
[Backstage sing: "Passed: %b", passed].
```

## Examples

### Without Format Strings (String Concatenation)
```era
// Old way - more complex
[Backstage sing: "Name: " + name].
[Backstage sing: "Age: " + age].
```

### With Format Strings (Recommended)
```era
// New way - cleaner!
[Backstage sing: "Name: %s", name].
[Backstage sing: "Age: %d", age].
```

### Calculations in Output

```era
int x = 10.
int y = 3.
[Backstage sing: "%d + %d = %d", x, y, x + y].
// Output: 10 + 3 = 13
```

### Percentages

```era
double score = 95.5.
[Backstage sing: "Score: %f%%", score].
// Output: Score: 95.5%
```

### Complex Formatting

```era
string player = "Alex".
int level = 42.
double health = 87.5.
bool alive = true.

[Backstage sing: "Player: %s | Level: %d | Health: %f%% | Status: %b", 
     player, level, health, alive].
// Output: Player: Alex | Level: 42 | Health: 87.5% | Status: true
```

## Comparison

### String Concatenation (Both Supported)
```era
// Works, but more verbose
int age = 25.
[Backstage sing: "Age: " + age].  // Requires type conversion
```

### Format Strings (Recommended)
```era
// Cleaner and more efficient
int age = 25.
[Backstage sing: "Age: %d", age].  // No conversion needed
```

## Tips

1. **Use the right specifier**: `%d` for int, `%f` for double, `%s` for string, `%b` for bool
2. **Multiple values**: Just add more format specifiers and arguments
3. **Literal %**: Use `%%` to print a percent sign
4. **No spaces needed**: Format specifiers work without spaces: `%d` is the same as `% d`

## Why Format Strings?

✅ **Cleaner code** - Less clutter than concatenation  
✅ **Better performance** - No string conversion overhead  
✅ **Type safe** - Compiler handles type matching  
✅ **Familiar** - Works like C's `printf()` or Python's `%` formatting  
✅ **More readable** - Clear what's being printed

## Complete Example

```era
use Backstage.

era Demo {
    track void(main) -> int {
        string name = "Taylor".
        int age = 34.
        double height = 5.11.
        bool isArtist = true.
        
        [Backstage sing: "======= Artist Profile ======="].
        [Backstage sing: "Name:    %s", name].
        [Backstage sing: "Age:     %d years", age].
        [Backstage sing: "Height:  %f feet", height].
        [Backstage sing: "Artist:  %b", isArtist].
        [Backstage sing: "Summary: %s (%d) is %f ft tall", name, age, height].
        [Backstage sing: "=============================="].
        
        return 0.
    }
}
```

Output:
```
======= Artist Profile =======
Name:    Taylor
Age:     34 years
Height:  5.11 feet
Artist:  true
Summary: Taylor (34) is 5.11 ft tall
==============================
```


## Not supported

Width and precision modifiers (`%5d`, `%.2f`) and the `%c` / `%x` specifiers are not supported; they are printed literally.
