"""Build and fix one stage of kestrel_hollow, then stop so that Claude can review it (it never starts the local reviewer)."""
import json, pathlib, subprocess, sys
J=pathlib.Path(__file__).resolve().parent; R=J.parent.parent
state=lambda: json.loads((J/"job.json").read_text())
first=state()["stage"]
while True:
    if subprocess.call([sys.executable,str(R/"specialists.py"),"--settings",str(J/"settings.txt"),"continue",J.name]): break
    s=state()
    if s["phase"] not in ("build","fix","review_fix") or s["stage"]!=first: break
s=state(); print(f"STOPPED FOR REVIEW: phase {s['phase']}, {s['stage']} of {len(s['stages'])} stages built")
