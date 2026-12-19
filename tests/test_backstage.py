"""End-to-end tests for the Backstage standard library (type checker + C runtime)."""

import subprocess

from erac.cli import compile_era

SOURCE = """
use Backstage.

era BackstageCheck {
    track void(main) -> int {
        string s = "Hello Era".
        [Backstage sing: "len=%d", [Backstage length: s]].
        [Backstage sing: "sub=%s", [Backstage substring: s, 0, 5]].
        [Backstage sing: "up=%s low=%s", [Backstage toUpper: s], [Backstage toLower: s]].
        if [Backstage contains: s, "Era"] {
            [Backstage sing: "contains=yes"].
        }
        [Backstage sing: "split=%s", [Backstage split: "a,b,c", ",", 1]].
        [Backstage sing: "abs=%d", [Backstage abs: 0 - 7]].
        int r = [Backstage random: 1, 6].
        if r >= 1 and r <= 6 {
            [Backstage sing: "random=ok"].
        }
        return 0.
    }
}
"""


def test_backstage_string_and_math_functions(tmp_path):
    src = tmp_path / "bs.era"
    src.write_text(SOURCE)
    exe = tmp_path / "bs"

    assert compile_era(str(src), str(exe)) == 0
    out = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)

    assert out.returncode == 0, out.stderr
    for expected in ("len=9", "sub=Hello", "up=HELLO ERA low=hello era",
                     "contains=yes", "split=b", "abs=7", "random=ok"):
        assert expected in out.stdout


def test_string_escapes(tmp_path):
    src = tmp_path / "esc.era"
    src.write_text(
        'use Backstage.\n'
        'era Esc {\n'
        '    track void(main) -> int {\n'
        '        [Backstage sing: "a\\nb\\tc \\"q\\" \\\\ d"].\n'
        '        return 0.\n'
        '    }\n'
        '}\n'
    )
    exe = tmp_path / "esc"
    assert compile_era(str(src), str(exe)) == 0
    out = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
    assert out.stdout == 'a\nb\tc "q" \\ d\n'
