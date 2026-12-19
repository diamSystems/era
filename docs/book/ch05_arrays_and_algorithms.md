# Chapter 5 – Arrays & Algorithms

Arrays give Era programs structured collections. While the standard library is small, arrays plus loops unlock most introductory algorithms. This chapter covers declaration, iteration patterns, and a few classic problems.

---

## 5.1 Arrays 101

Syntax:

```era-fragment
int numbers[5].
numbers[0] = 1.
numbers[1] = 2.
```

- Arrays must have a compile-time size (for now).
- Indices are zero-based.
- Initialise inline with square brackets: `int primes[4] = [2, 3, 5, 7].`

---

## 5.2 Iteration Patterns

### For loop with indices

`for i in a..b` declares `i` for you and stops *before* `b`:

```era-fragment
for i in 0..count {
    [Backstage sing: "idx=%d val=%d", i, numbers[i]].
}
```

### While loop

```era-fragment
int idx = 0.
while idx < count {
    // use numbers[idx]
    idx = idx + 1.
}
```

Keep the loop bounds in sync with the array size: hardcode a constant or store the length in a variable.

---

## 5.3 Sharing arrays between tracks

Tracks cannot take array parameters yet (see the known issues). Declare the array directly inside the `era` instead: every track in that era can read and write it. That is enough for the classic algorithms.

### Sum, average and minimum

```era
use Backstage.

era Stats {
    int values[5] = [4, 8, 15, 16, 23].
    int count = 5.

    track void(average) -> double {
        int sum = 0.
        for i in 0..count {
            sum = sum + values[i].
        }
        double total = sum.
        return total / count.
    }

    track void(minimum) -> int {
        int min = values[0].
        for i in 1..count {
            if values[i] < min {
                min = values[i].
            }
        }
        return min.
    }

    track void(main) -> int {
        [Backstage sing: "average = %f", average()].
        [Backstage sing: "minimum = %d", minimum()].
        return 0.
    }
}
```

---

## 5.4 Searching & Sorting

### Linear search and bubble sort

```era
use Backstage.

era Search {
    int data[6] = [9, 4, 7, 1, 8, 2].
    int count = 6.

    track int needle(find) -> int {
        for i in 0..count {
            if data[i] == needle {
                return i.
            }
        }
        return 0 - 1.
    }

    track void(bubble) -> void {
        bool swapped = true.
        while swapped {
            swapped = false.
            for i in 0..(count - 1) {
                if data[i] > data[i + 1] {
                    int tmp = data[i].
                    data[i] = data[i + 1].
                    data[i + 1] = tmp.
                    swapped = true.
                }
            }
        }
    }

    track void(main) -> int {
        [Backstage sing: "7 is at index %d", find(7)].
        [Backstage sing: "5 is at index %d", find(5)].
        bubble().
        for i in 0..count {
            [Backstage sing: "sorted[%d] = %d", i, data[i]].
        }
        return 0.
    }
}
```

> Bubble sort is simple but slow (`O(n^2)`). Use it only for teaching or tiny datasets. Note that negative numbers are written `0 - 1` in a `return`.

---

## 5.5 Mini Project – Sensor Dashboard

Goal: Read five integer readings, compute stats, and flag anomalies.

```era
use Backstage.

era Sensors {
    track void(main) -> int {
        int data[5].
        for i in 0..5 {
            [Backstage sing: "Reading %d:", i].
            data[i] = [Backstage parseInt: [Backstage input: ""]].
        }

        int sum = 0.
        int min = data[0].
        int max = data[0].
        for i in 0..5 {
            int value = data[i].
            sum = sum + value.
            if value < min {
                min = value.
            }
            if value > max {
                max = value.
            }
        }
        double avg = sum / 5.0.
        [Backstage sing: "avg=%f min=%d max=%d", avg, min, max].

        double limit = avg * 1.5.
        for i in 0..5 {
            double reading = data[i].
            if reading > limit {
                [Backstage sing: "Reading %d is high!", i].
            }
        }
        return 0.
    }
}
```

---

## 5.6 Exercises

1. **Rolling Average** – Maintain an array of the last 10 samples, update as new values arrive (shift left, append new).
2. **Histogram** – Count letter frequencies in a string by iterating characters (hint: convert char to index via a small C helper).
3. **Matrix Multiply (2×2)** – Store matrices as `int m[4]` (row-major) and implement multiplication.

Related programs are in `examples/basics/arrays.era`.
