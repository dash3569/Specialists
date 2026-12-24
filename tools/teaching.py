"""Teaching a small model, two ways.

1. Worked examples: short, correct programs in examples/<set>/ that the builder and fixer are shown when their
   task matches. Each file starts with "# Example: ..." and "# Use when: word, word, ...".
2. Step recording: every builder and fixer answer is saved in training/steps.jsonl with what it was sent and
   whether the program then passed its test. Later, the passed steps can train (fine-tune) a model.
"""
import datetime
import json
import re
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
EXAMPLES = HOME / "examples"
TRAINING = HOME / "training"
STEPS_FILE = "steps.jsonl"
RECORDED_ROLES = ("builder", "fixer")

EXAMPLE_BUDGET = 6000          # characters of examples in one message (about 2,000 tokens)
MOST_EXAMPLES = 3


# ---------- worked examples ----------

def load_examples(set_name, folder=None):
    """Every example in a set: [{"name", "title", "keywords", "code"}]."""
    base = Path(folder) if folder else EXAMPLES / set_name
    found = []
    if not set_name or not base.is_dir():
        return found
    for path in sorted(base.glob("*.py")):
        code = path.read_text()
        title = re.search(r"^#\s*Example:\s*(.+)$", code, re.M)
        words = re.search(r"^#\s*Use when:\s*(.+)$", code, re.M)
        if not title or not words:
            continue
        keywords = [w.strip().lower() for w in words.group(1).split(",") if w.strip()]
        found.append({"name": path.name, "title": title.group(1).strip(), "keywords": keywords, "code": code})
    return found


def score(example, task):
    """How well an example fits a task: one point per "Use when" word or phrase found in it."""
    text = " " + re.sub(r"[^a-z0-9]+", " ", task.lower()) + " "
    hits = 0
    for word in example["keywords"]:
        phrase = " " + re.sub(r"[^a-z0-9]+", " ", word).strip() + " "
        if phrase.strip() and phrase in text:
            hits += 1
    return hits


def pick_examples(set_name, task, budget=EXAMPLE_BUDGET, most=MOST_EXAMPLES, folder=None):
    """The best-fitting examples for a task, best first, that fit in the budget. Ties go to the shorter one."""
    ranked = sorted(((score(e, task), -len(e["code"]), e) for e in load_examples(set_name, folder)),
                    key=lambda t: (t[0], t[1]), reverse=True)
    chosen, used = [], 0
    for points, _, example in ranked:
        if points < 2 or len(chosen) >= most:      # one matching word is too weak a reason
            continue
        if used + len(example["code"]) > budget:
            continue
        chosen.append(example)
        used += len(example["code"])
    return chosen


def examples_text(set_name, task, folder=None):
    """The examples part of a builder or fixer message, or "" when none fit."""
    chosen = pick_examples(set_name, task, folder=folder)
    if not chosen:
        return ""
    parts = ["# Worked examples\n\nThese small programs are known to work. Where your task needs the same thing, "
             "use the same way of doing it (adapt names and sizes to this program; don't copy the demo parts)."]
    for e in chosen:
        parts.append(f"## {e['title']} ({e['name']})\n\n```python\n{e['code'].rstrip()}\n```")
    return "\n\n".join(parts) + "\n\n"


# ---------- step recording ----------

def record(job_name, role, label, model, system, user, answer, stage=None):
    """One step waiting for its test result. Keep it in a list and pass the list to settle()."""
    return {"time": datetime.datetime.now().isoformat(timespec="seconds"), "job": job_name, "role": role,
            "label": label, "model": model, "stage": stage, "system": system, "user": user, "answer": answer,
            "result": None, "reason": ""}


def settle(pending, result, reason="", folder=None):
    """Give every waiting step a result ("passed", "failed" or "not tested"; "unusable" ones keep theirs),
    add them to the training file, and empty the list. Never stops the job: a full disk only loses the record."""
    if not pending:
        return 0
    base = Path(folder) if folder else TRAINING
    try:
        base.mkdir(parents=True, exist_ok=True)
        with open(base / STEPS_FILE, "a", encoding="utf-8") as f:
            for step in pending:
                if step["result"] is None:
                    step["result"], step["reason"] = result, reason
                f.write(json.dumps(step, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"  (Couldn't save the training record: {e})")
    n = len(pending)
    pending.clear()
    return n


def read_steps(folder=None):
    path = (Path(folder) if folder else TRAINING) / STEPS_FILE
    if not path.exists():
        return []
    steps = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            steps.append(json.loads(line))
        except ValueError:
            continue                                   # a line cut off when the computer stopped
    return steps


def summary(folder=None):
    """A short plain-words report of what has been recorded."""
    steps = read_steps(folder)
    if not steps:
        return "Nothing recorded yet. Every builder and fixer step of the next jobs will be saved in training/."
    counts = {}
    for s in steps:
        key = (s["role"], s["result"])
        counts[key] = counts.get(key, 0) + 1
    lines = [f"Recorded steps: {len(steps)} (from {len({s['job'] for s in steps})} job(s))"]
    for role in RECORDED_ROLES:
        parts = [f"{counts.get((role, r), 0)} {r}" for r in ("passed", "failed", "unusable", "not tested")]
        lines.append(f"  {role}: " + ", ".join(parts))
    good = sum(1 for s in steps if s["result"] == "passed")
    lines.append(f"Good examples for training: {good}. Aim for about 1,000 before training a model.")
    return "\n".join(lines)


def export(out_path, max_chars=0, folder=None):
    """Write the passed steps as chat examples (one JSON object per line: {"messages": [...]}) for training.
    max_chars > 0 leaves out steps longer than that, to fit a small graphics card. Returns (written, left out)."""
    written = skipped = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for s in read_steps(folder):
            if s["result"] != "passed":
                continue
            if max_chars and len(s["system"]) + len(s["user"]) + len(s["answer"]) > max_chars:
                skipped += 1
                continue
            f.write(json.dumps({"messages": [{"role": "system", "content": s["system"]},
                                             {"role": "user", "content": s["user"]},
                                             {"role": "assistant", "content": s["answer"]}]},
                               ensure_ascii=False) + "\n")
            written += 1
    return written, skipped
