# Grade Tracker

A small multi-file Era application: enter five test scores (or run the built-in demo) and get totals, an average, a letter grade, GPA points and a pass/fail status.

It exists to show how a real Era project is laid out: one entry file plus helper modules that are pulled in automatically with `use`.

## Layout

```
grade_tracker/
├── build.sh
└── src/
    ├── App.era         entry point: menu, input, report
    ├── Grader.era      letter grades, GPA points, pass/fail
    ├── Calculator.era  add / percentage / safe division
    └── Display.era     banners, dividers, success/error messages
```

`App.era` imports the others with `use Grader.`, `use Calculator.` and `use Display.`; `erac` resolves and type-checks them as one program.

## Build and run

```bash
./build.sh                 # produces ./grade-tracker
./grade-tracker            # interactive menu
echo 2 | ./grade-tracker   # menu option 2: demo with sample data
```

Or by hand, from the repository root:

```bash
bin/erac examples/apps/grade_tracker/src/App.era -o grade-tracker
```

## What it demonstrates

- multi-file projects and cross-module calls (`Calculator.add(...)`, `Grader.getLetterGrade(...)`)
- fixed-size arrays (`int scores[5]`)
- string input and `[Backstage parseInt: ...]`
- the `track <params>(name) -> type` function syntax
