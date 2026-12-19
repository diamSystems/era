"""
Build (and, where possible, run) every example.

Examples are copied to a temp directory first, because erac writes its
intermediate .c files next to the source.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from erac.cli import compile_era

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

# Files that are only imported by other examples and have no `main`.
MODULE_ONLY = {
    "gtk/Stage.era",
    "multifile/math.era",
    "multifile/utils.era",
    "apps/grade_tracker/src/Calculator.era",
    "apps/grade_tracker/src/Display.era",
    "apps/grade_tracker/src/Grader.era",
}

# path -> (stdin, substring expected in stdout). Examples not listed are only built.
RUN_CHECKS = {
    "basics/hello.era": ("", "Hello, World!"),
    "basics/conditionals.era": ("", ""),
    "basics/loops.era": ("", ""),
    "basics/fibonacci.era": ("", ""),
    "basics/arrays.era": ("", ""),
    "basics/input.era": ("Ada\nOxford\n", "Nice to meet you"),
    "basics/variables_and_input.era": ("30\n", "Age: 30"),
    "structs/structs.era": ("", ""),
    "structs/records.era": ("", "1.0.0"),
    "structs/methods.era": ("", "Distance:"),
    "structs/constructors.era": ("", "Point: (50, 60)"),
    "memory/gc_stats.era": ("", ""),
    "memory/gc_stress.era": ("", ""),
    "memory/gc_full.era": ("", ""),
    "interop/c_block.era": ("", "value = 84"),
    "interop/extern_libc.era": ("", "abs(-42)    = 42"),
    "multifile/src/main.era": ("", "Math results"),
    "apps/grade_tracker/src/App.era": ("2\n", "Student Report"),
    "tour.era": ("", "ERA LANGUAGE CRASH COURSE"),
}

HAS_GTK = (
    shutil.which("pkg-config") is not None
    and subprocess.run(["pkg-config", "--exists", "gtk+-3.0"]).returncode == 0
)


def _all_examples():
    files = sorted(p.relative_to(EXAMPLES).as_posix() for p in EXAMPLES.rglob("*.era"))
    return [f for f in files if f not in MODULE_ONLY]


@pytest.fixture(scope="module")
def workdir(tmp_path_factory):
    dst = tmp_path_factory.mktemp("examples") / "examples"
    shutil.copytree(EXAMPLES, dst)
    return dst


@pytest.mark.parametrize("rel", _all_examples())
def test_example_builds_and_runs(rel, workdir):
    is_gtk = rel.startswith("gtk/") and rel != "gtk/counter_api_sketch.era"
    if is_gtk and not HAS_GTK:
        pytest.skip("GTK 3 development files not installed (pkg-config gtk+-3.0)")

    exe = workdir / (rel.replace("/", "_") + ".out")
    status = compile_era(
        str(workdir / rel),
        str(exe),
        pkg_configs=["gtk+-3.0"] if is_gtk else (),
    )
    assert status == 0, f"{rel} failed to build"

    if is_gtk:
        # Building and linking is the minimum. With a virtual display available
        # (xvfb-run) the demo is also executed to catch GTK start-up crashes.
        if shutil.which("xvfb-run"):
            result = subprocess.run(["xvfb-run", "-a", str(exe)], capture_output=True,
                                    text=True, timeout=60)
            assert result.returncode == 0, result.stderr
        return

    if rel in RUN_CHECKS:
        stdin, expected = RUN_CHECKS[rel]
        result = subprocess.run([str(exe)], input=stdin, capture_output=True,
                                text=True, timeout=30)
        assert result.returncode == 0, result.stderr
        assert expected in result.stdout
