"""Shared runner for the per-lesson guided labs.

Every lesson lab ships the same small harness:

  exercises.py            the functions you write (TODOs)
  reference/solution.py   the reference implementation
  test_exercises.py       checks for the TODOs
  scenarios.py            baseline, drill, security and SRE scenarios
  lab.py                  command-line entry point used by the Makefile

Set LAB_REFERENCE=1 (or pass REFERENCE=1 to make) to run the reference
implementation instead of your own exercises.py.
"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def using_reference():
    return os.environ.get("LAB_REFERENCE") == "1"


def load_impl():
    """Return the module under test: exercises.py, or reference/solution.py."""
    if using_reference():
        path = ROOT / "reference" / "solution.py"
        spec = importlib.util.spec_from_file_location("reference_solution", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    sys.path.insert(0, str(ROOT))
    return importlib.import_module("exercises")


def which():
    return "reference/solution.py" if using_reference() else "exercises.py"


def run_tests():
    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT), pattern="test_exercises.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def _scenarios():
    sys.path.insert(0, str(ROOT))
    return importlib.import_module("scenarios")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "help"
    if cmd == "test":
        print(f"Testing {which()}")
        return run_tests()
    if cmd == "run":
        if len(argv) < 2:
            print("usage: lab.py run <scenario>")
            return 2
        scen = _scenarios()
        name = argv[1]
        fn = getattr(scen, "SCENARIOS", {}).get(name)
        if fn is None:
            print(f"unknown scenario {name!r}; available: {', '.join(scen.SCENARIOS)}")
            return 2
        print(f"Scenario {name!r} using {which()}")
        try:
            fn(load_impl())
        except NotImplementedError as e:
            print()
            print(f"Stopped: {e}")
            print("Implement the TODOs in exercises.py, or run with REFERENCE=1 to use the reference solution.")
            return 1
        return 0
    if cmd == "list":
        scen = _scenarios()
        for name, fn in scen.SCENARIOS.items():
            print(f"{name:12s} {(fn.__doc__ or '').strip().splitlines()[0] if fn.__doc__ else ''}")
        return 0
    print("usage: lab.py test | list | run <scenario>")
    return 2


# ---------------------------------------------------------------- printing

def table(rows, headers):
    """Print a list of rows (lists of values) as an aligned text table."""
    rows = [[_fmt(c) for c in r] for r in rows]
    widths = [len(h) for h in headers]
    for r in rows:
        for i, c in enumerate(r):
            widths[i] = max(widths[i], len(c))
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    print(line)
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print("  ".join(c.ljust(widths[i]) for i, c in enumerate(r)))


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.4g}" if abs(v) < 1e6 else f"{v:.3e}"
    if isinstance(v, bool):
        return "yes" if v else "no"
    return str(v)


def pct(x, digits=2):
    return f"{100 * x:.{digits}f}%"


def percentile(values, p):
    """Nearest-rank percentile; p in 0..100."""
    if not values:
        return float("nan")
    s = sorted(values)
    k = max(0, min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1))
    return s[k]


def heading(text):
    print()
    print(text)
    print("=" * len(text))
