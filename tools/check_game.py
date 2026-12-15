#!/usr/bin/env python3
"""Check and test a game made of several files, the same way for everyone who works on it.

    python3 tools/check_game.py jobs/sundered_gorge [seconds]

1. Reads every .py file in GAME/game/ for mistakes (the project's own code check).
2. Runs the tests in GAME/tests/ if there are any (python unittest, files named test_*.py).
3. Plays GAME/game/main.py in the sandbox on an invisible screen and saves screenshot.png.
Ends with PASSED or FAILED (exit code 0 or 1).
"""
import os, subprocess, sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import specialists as sp


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 12
    game = folder / "game"
    files = {p.name: p.read_text() for p in sorted(game.glob("*.py"))}
    bad = sp.check_project(SimpleNamespace(files=lambda: files, code_path=game / "main.py"))
    if bad:
        print(bad["output"])
        sys.exit("FAILED: " + bad["reason"])
    print(f"Code check: {len(files)} file(s), no problems.")

    tests = folder / "tests"
    if any(tests.glob("test_*.py")):
        env = dict(os.environ, PYTHONPATH=str(game), PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(tests)], env=env)
        if done.returncode:
            sys.exit("FAILED: the tests in tests/ did not all pass.")
    else:
        print("No tests in tests/ yet.")

    result = sp.run_program(game / "main.py", seconds, screenshot_to=folder / "screenshot.png", project_dir=game)
    if not result["passed"]:
        print(result["output"][-4000:])
        sys.exit("FAILED: " + result["reason"])
    print(f"PASSED: {result['reason']} Look at {folder / 'screenshot.png'} too.")


if __name__ == "__main__":
    main()
