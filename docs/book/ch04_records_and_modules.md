# Chapter 4 – Records & Modules

Records are Era’s struct-like types for bundling related data. Modules (eras) provide namespacing and multi-file organization. This chapter shows how to model richer data, share code across files, and keep projects tidy.

---

## 4.1 Declaring Records

```era
record Song {
    string title.
    string artist.
    int durationSeconds.
}
```

Place records inside an `era` to scope them. Each field ends with a period.

### Instantiating & Using Records

```era
use Backstage.

era Library {
    record Song {
        string title.
        string artist.
        int durationSeconds.
    }

    track Song song(describe) -> void {
        [Backstage sing: "%s by %s (%d s)", song.title, song.artist, song.durationSeconds].
    }

    track void(main) -> int {
        Song s.
        s.title = "Era Mode".
        s.artist = "Zohaib".
        s.durationSeconds = 210.
        describe(s).
        return 0.
    }
}
```

> Fields default to zero values when the record is declared. Assign only what you need.

---

## 4.2 Records with Helper Tracks

Treat the containing era as a namespace of methods:

```era
use Backstage.

era PointOps {
    record Point {
        double x.
        double y.
    }

    track Point a, Point b(distance) -> double {
        double dx = a.x - b.x.
        double dy = a.y - b.y.
        return [Backstage sqrt: (dx * dx) + (dy * dy)].
    }
}
```

---

## 4.3 Modules & Imports

Each `.era` file usually defines one main era plus helper records/tracks. Import another module with `use Name.` (or relative paths like `use ..common.Logger.` from Chapter 1).

Example project layout:

```
examples/music/
├── player.era       (uses Library.)
├── library.era      (defines Song record)
└── utils/format.era (provides Format.formatSong)
```

Inside `player.era`:

```era
use Backstage.
use Library.
use utils.Format.

era Player {
    track void(main) -> int {
        Song song = Library.create("Era Mode", "Zohaib", 210).
        [Backstage sing: Format.formatSong(song)].
        return 0.
    }
}
```

> Struct types from other modules are used by their plain name (`Song`). Qualified type names such as `Library.Song` are not supported; qualify only track calls (`Library.create(...)`).

---

## 4.4 Relative Imports Refresher

To import from a parent directory:

```era
use ..shared.Logger.
```

The compiler resolves `..` segments relative to the importing file’s folder (see Chapter 1 update). Keep modules organized in folders to avoid name clashes.

---

## 4.5 Mini Project – Contact Book

Structure:

```
projects/contact/
├── main.era
├── contacts.era
└── io.era
```

### `contacts.era`

```era
use Backstage.

era Contacts {
    record Entry {
        string name.
        string phone.
        string email.
    }

    track string name, string phone, string email(create) -> Entry {
        Entry e.
        e.name = name.
        e.phone = phone.
        e.email = email.
        return e.
    }
}
```

### `io.era`

```era
use Backstage.
use Contacts.

era ContactIO {
    track Entry entry(print) -> void {
        [Backstage sing: "%s | %s | %s", entry.name, entry.phone, entry.email].
    }
}
```

### `main.era`

```era
use Backstage.
use Contacts.
use ContactIO.

era ContactApp {
    track void(main) -> int {
        Entry me = Contacts.create("Zohaib", "+44 000", "zohaib@example.com").
        ContactIO.print(me).
        return 0.
    }
}
```

Compile with:

```bash
erac projects/contact/main.era -o contact_app
```

---

## 4.6 Exercises

1. **Playlist Builder** – Create `record Track { string title; string artist; int bpm; }` and a `Playlist` module with `add`, `list`, and `totalDuration` tracks.
2. **Todo Module** – Split logic across `todo/core.era` (record + operations) and `todo/cli.era` (user interaction). Practice relative imports.
3. **Config Loader** – Define a `Settings` record and a helper era with a `fromEnv()` track that fills fields from `[Backstage argv: i]` command-line arguments. Use this config in `main.era`.
