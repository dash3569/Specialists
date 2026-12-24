#!/usr/bin/env python3
"""Practice runs: build many small games in a row with one model, so that its good steps are recorded for training.

    python3 tools/practice.py --settings FILE [--prefix practice] [--until 07:30] [--job-minutes 90] [--wait-for LOGFILE TEXT]

Each request in requests/practice/ becomes a job called <prefix>_<name> (practice_<name> unless --prefix is given;
use another prefix for each model, so one model never carries on another model's jobs), built with the 'practice' recipe and no
pauses. Jobs that are already done are skipped, so running it again carries on where it stopped. Every builder and
fixer answer goes into training/steps.jsonl (see tools/teaching.py).

Safety: it stops at the --until time, gives up on one job after --job-minutes, waits for the processor to cool down
when it is hotter than 85 C, and stops before the next job if a file called STOP_PRACTICE is in the Specialists folder.
"""
import argparse
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME / "tools"))
import teaching  # noqa: E402

REQUESTS = HOME / "requests" / "practice"
STOP_FILE = HOME / "STOP_PRACTICE"
HOT, COOL = 85, 70


def say(text):
    print(f"{datetime.datetime.now():%H:%M:%S}  {text}", flush=True)


def cpu_temperature():
    """The hottest processor temperature in degrees C, or None if this computer doesn't report it."""
    temps = []
    for zone in Path("/sys/class/thermal").glob("thermal_zone*"):
        try:
            if "pkg" in (zone / "type").read_text() or "cpu" in (zone / "type").read_text().lower():
                temps.append(int((zone / "temp").read_text()) / 1000)
        except (OSError, ValueError):
            continue
    return max(temps) if temps else None


def wait_until_cool():
    t = cpu_temperature()
    if t is None or t < HOT:
        return
    say(f"The processor is at {t:.0f} C: waiting for it to cool below {COOL} C.")
    while (t := cpu_temperature()) is not None and t > COOL:
        time.sleep(30)
    say(f"Cooled to {t:.0f} C. Going on.")


def past(deadline):
    return deadline is not None and datetime.datetime.now() >= deadline


def deadline_from(text):
    if not text:
        return None
    h, m = (int(x) for x in text.split(":"))
    now = datetime.datetime.now()
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return when if when > now else when + datetime.timedelta(days=1)


def job_name(prefix, request):
    return f"{prefix}_{Path(request).stem}"


def job_phase(name):
    state = HOME / "jobs" / name / "job.json"
    try:
        return json.loads(state.read_text()).get("phase")
    except (OSError, ValueError):
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--settings", required=True, help="settings file naming the model to practise with")
    p.add_argument("--recipe", default="practice")
    p.add_argument("--prefix", default="practice", help="start of the job names, e.g. practice35 for another model")
    p.add_argument("--until", help="stop starting jobs at this time, HH:MM (a running job is stopped too)")
    p.add_argument("--job-minutes", type=int, default=90, help="give up on one job after this many minutes")
    p.add_argument("--wait-for", nargs=2, metavar=("LOGFILE", "TEXT"), help="first wait until LOGFILE contains TEXT")
    a = p.parse_args()
    deadline = deadline_from(a.until)
    if a.wait_for:
        say(f"Waiting for '{a.wait_for[1]}' in {a.wait_for[0]} before starting...")
        while a.wait_for[1] not in (Path(a.wait_for[0]).read_text(errors="ignore") if Path(a.wait_for[0]).exists() else ""):
            time.sleep(20)
    before = sum(1 for s in teaching.read_steps() if s["result"] == "passed")
    requests = sorted(REQUESTS.glob("*.txt"))
    say(f"Practice: {len(requests)} requests" + (f", stopping at {deadline:%H:%M}" if deadline else "") + ".")
    for req in requests:
        name = job_name(a.prefix, req)
        if STOP_FILE.exists():
            say(f"Found {STOP_FILE.name}: stopping. Delete it to allow practice again.")
            break
        if past(deadline):
            say("It's the stopping time.")
            break
        phase = job_phase(name)
        if phase == "done":
            continue
        wait_until_cool()
        command = [sys.executable, str(HOME / "specialists.py"), "--settings", a.settings]
        command += (["continue", name] if phase else ["new", name, str(req), "--recipe", a.recipe, "--pause", "none"])
        say(f"{'Carrying on with' if phase else 'Starting'} {name}")
        limit = a.job_minutes * 60
        if deadline:
            limit = min(limit, max(60, (deadline - datetime.datetime.now()).total_seconds()))
        try:
            subprocess.run(command, cwd=HOME, timeout=limit)
        except subprocess.TimeoutExpired:
            say(f"{name} took too long and was stopped (it can carry on another night).")
        say(f"{name}: {job_phase(name) or 'not started'}")
    after = sum(1 for s in teaching.read_steps() if s["result"] == "passed")
    say(f"Finished. New good steps tonight: {after - before}.")
    print(teaching.summary(), flush=True)


if __name__ == "__main__":
    main()
