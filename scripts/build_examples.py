#!/usr/bin/env python3
"""Build every example into build/examples (GTK ones only if GTK 3 is installed)."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from erac.cli import compile_era  # noqa: E402

MODULES = {"gtk/Stage.era", "multifile/math.era", "multifile/utils.era"}
SKIP_PREFIX = "apps/grade_tracker/src/"
ENTRY_OK = {"apps/grade_tracker/src/App.era"}

has_gtk = (shutil.which("pkg-config") and
           subprocess.run(["pkg-config", "--exists", "gtk+-3.0"]).returncode == 0)

out_root = ROOT / "build" / "examples"
work = out_root / "_src"
if work.exists():
    shutil.rmtree(work)
shutil.copytree(ROOT / "examples", work)

failed = 0
for f in sorted((work).rglob("*.era")):
    rel = f.relative_to(work).as_posix()
    if rel in MODULES or (rel.startswith(SKIP_PREFIX) and rel not in ENTRY_OK):
        continue
    gtk = rel.startswith("gtk/") and "sketch" not in rel
    if gtk and not has_gtk:
        print(f"skip  {rel} (GTK 3 not found)")
        continue
    exe = out_root / rel.replace("/", "_").removesuffix(".era")
    rc = compile_era(str(f), str(exe), pkg_configs=["gtk+-3.0"] if gtk else ())
    print(("ok    " if rc == 0 else "FAIL  ") + rel)
    failed += rc != 0
shutil.rmtree(work)
sys.exit(1 if failed else 0)
