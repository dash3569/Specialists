"""Stories for Trouble at Millbrook, written by the Specialists. Part of specialists.py: jobs with the millbrook_story recipe.

    python3 specialists.py new millbrook_story_2 "Surprise me." --recipe millbrook_story      (or the window's "New story" button)

The story planner makes the plan, the program checks that it can be finished, the story checker looks for what doesn't make
sense, the planner repairs it, and the quest writer writes the words. In the job's folder: story.md is for people, story.json is
for the game, live.txt is what is being written now, log/ has everything that was asked and answered.
The roles are text files in specialists/: story_planner.md, story_checker.md and quest_writer.md.
"""
import json
import random
import re
from pathlib import Path

HOME = Path(__file__).resolve().parent
MILLBROOK = HOME / "jobs" / "trouble_at_millbrook"
OBSTACLES = ("fight", "search", "talk", "puzzle", "sneak", "journey")
REPAIRS = 3                      # so often the planner may repair a plan that the program refuses
PARTS = {"title": str, "idea": str, "start": str, "villain": dict, "twist": str, "people": list, "tasks": list, "ending": str}
TASK_TEXTS = ("title", "place", "asked_by", "why_now", "goal", "obstacle", "obstacle_is", "other_way")

# Rolled for every story. Left to itself a model tells the same story again and again.
INGREDIENTS = {
    "The trouble in town": (
        "people come home from the forest road without their memories", "the stream has turned black and the mill has stopped",
        "travellers vanish between the bridge and the town", "graves are found open and empty", "children sing a song nobody taught them",
        "every animal refuses to go near the road", "coins from the town's chest turn to lead", "fires start by themselves at night",
        "someone is buying all the silver in town", "a bell is heard every midnight, and there is no bell"),
    "The villain is": (
        "a priest of a forgotten god", "a bandit captain with an old grudge", "a failed magician", "a dead knight who won't lie down",
        "a smuggler who found something worse than gold", "a goblin who is much cleverer than the others", "a respected citizen's lost brother or sister",
        "a ghost who doesn't know it is dead", "a healer who will pay any price for a cure", "a tomb robber who woke something up"),
    "The kind of twist": (
        "somebody in town has been helping the villain, for a good reason", "the one who asked for help caused the trouble",
        "the villain is trying to stop something worse", "the treasure everybody wants is worthless, and the villain knows it",
        "the victim is in on it", "two different people are behind it, and neither knows about the other"),
    "Something that must matter in the story": (
        "a broken millstone", "a music box", "a debt that was never paid", "a map with one wrong road", "a wedding ring", "a ship's lantern, far from any sea",
        "a recipe", "a game of cards", "a dog that keeps coming back", "a locked trunk in the tavern")}


def places(world):
    """{"town": [...], "outdoors": [...], "dungeon": [...]} out of world.md."""
    found, where = {}, None
    for line in world.splitlines():
        if line.startswith("## "):
            where = next((name for name in ("town", "outdoors", "dungeon") if "Places" in line and name in line), None)
        elif where and line.startswith("- "):
            found.setdefault(where, []).append(line[2:].strip())
    return found


def read_plan(answer):
    """The JSON out of an answer. Raises ValueError with words for the planner."""
    block = re.search(r"```(?:json)?\s*\n(.*?)```", answer, re.S)
    text = block.group(1) if block else answer[answer.find("{"):answer.rfind("}") + 1]
    try:
        plan = json.loads(text)
    except ValueError as e:
        raise ValueError(f"The JSON can't be read: {e}")
    if not isinstance(plan, dict):
        raise ValueError("The answer must be one JSON object.")
    return plan


def same(thing):
    return " ".join(str(thing).lower().split())


def problems(plan, world):
    """What makes a plan impossible to play, in words for the planner. An empty list: it can be finished."""
    wrong = [f'"{name}" is missing or has the wrong form.' for name, kind in PARTS.items() if not isinstance(plan.get(name), kind) or not plan[name]]
    if wrong:
        return wrong
    for name in ("name", "what", "wants", "why", "weakness"):
        if not isinstance(plan["villain"].get(name), str) or not plan["villain"][name].strip():
            wrong.append(f'The villain has no "{name}".')
    where = places(world)
    people = [one for one in plan["people"] if isinstance(one, dict) and one.get("name")]
    if len(people) != len(plan["people"]) or not 4 <= len(people) <= 6:
        wrong.append(f"There must be 4 to 6 people, each with a name. There are {len(people)}.")
    for one in people:
        if one.get("place") not in where["town"]:
            wrong.append(f'{one["name"]}: "{one.get("place")}" is not a place in the town.')
    tasks = plan["tasks"]
    if not all(isinstance(task, dict) and all(isinstance(task.get(name), str) and task[name].strip() for name in TASK_TEXTS)
               and all(isinstance(task.get(name), list) for name in ("needs", "gives")) for task in tasks):
        return wrong + [f'Every task must have {", ".join(TASK_TEXTS)} as text, and needs and gives as lists.']
    if not 6 <= len(tasks) <= 8:
        wrong.append(f"There must be 6 to 8 tasks. There are {len(tasks)}.")
    names, have, zones = {same(one["name"]) for one in people} | {"none"}, {}, []
    for number, task in enumerate(tasks, 1):
        zone = next((zone for zone, those in where.items() if task["place"] in those), None)
        zones.append(zone)
        if not zone:
            wrong.append(f'Task {number}: "{task["place"]}" is not a place in the world.')
        if task["obstacle"] not in OBSTACLES:
            wrong.append(f'Task {number}: the obstacle must be one of {", ".join(OBSTACLES)}, not "{task["obstacle"]}".')
        if same(task["asked_by"]) not in names:
            wrong.append(f'Task {number}: asked_by "{task["asked_by"]}" is not one of the people.')
        for thing in task["needs"]:
            if same(thing) not in have:
                wrong.append(f'Task {number} needs "{thing}", but no earlier task gives exactly that.')
            else:
                have[same(thing)] = True
        for thing in task["gives"]:
            if same(thing) in have:
                wrong.append(f'Task {number} gives "{thing}", but the heroes already have that. It must give something new, and a later task must need it.')
            have.setdefault(same(thing), False)
    for number, task in enumerate(tasks[:-1], 1):
        if not any(have.get(same(thing)) for thing in task["gives"]):
            wrong.append(f"Nothing that task {number} gives is needed by a later task.")
    if zones[0] != "town":
        wrong.append("The first task must be in the town.")
    if zones[-1] != "dungeon":
        wrong.append("The last task must be in the dungeon.")
    if zones.count("outdoors") < 2 or zones.count("dungeon") < 2:
        wrong.append("At least two tasks must be outdoors and at least two in the dungeon.")
    if "dungeon" in zones and any(zone != "dungeon" for zone in zones[zones.index("dungeon"):]):
        wrong.append("Once the heroes are in the dungeon, all the tasks that follow must be in the dungeon.")
    if sum(task["obstacle"] == "fight" for task in tasks[:-1]) > 3:
        wrong.append("There may be no more than three fights before the last task.")
    return wrong


# What the story checker must answer, one line each, before it may say PASS. The labels are also in specialists/story_checker.md.
QUESTIONS = {
    "TWIST HINTS": "at least two tasks before the last must hint at the twist",
    "WEAKNESS LEARNED": "the heroes must learn the villain's weakness in a task before the last",
    "WEAKNESS USED": "the heroes must be able to use the weakness in the last task",
    "VILLAIN": "what the villain knows, wants and does must fit together, and fit the twist",
    "SPECIAL THING": "the thing that must matter in the story must matter in at least two tasks"}


def unproven(found):
    """The checker's questions that it answered with MISSING or WRONG, or not at all, in words for the planner."""
    bad = []
    for label, rule in QUESTIONS.items():
        line = re.search(rf"^[\W\d]*{label}\W*(.*)$", found, re.M | re.I)
        if not line or not line.group(1).strip() or re.match(r"(MISSING|WRONG)\b", line.group(1), re.I):
            bad.append(f"{label}: {rule}.")
    return bad


def passes(found):
    """PASS counts only when every question has a good answer too."""
    verdict = re.split(r"^\W*PROBLEMS\b\W*", found, flags=re.M | re.I)[-1]
    return not unproven(found) and bool(re.match(r"\W*PASS\b", verdict, re.I))


def in_words(plan):
    """The plan for people to read."""
    villain = plan["villain"]
    lines = [f"# {plan['title']}", "", "*This gives away the whole story.*", "", plan["idea"], "", "## How it starts", "", plan["start"], "", "## The villain", "",
             f"**{villain['name']}**, {villain['what']}", "", f"- Wants: {villain['wants']}", f"- Why: {villain['why']}",
             f"- Weakness: {villain['weakness']}", "", "## The twist", "", plan["twist"], "", "## People in Millbrook", ""]
    for one in plan["people"]:
        lines.append(f"- **{one['name']}**, {one.get('job', '')} ({one['place']}). Wants: {one.get('wants', '')} Secret: {one.get('secret', 'none')}")
    lines += ["", "## The tasks", ""]
    for number, task in enumerate(plan["tasks"], 1):
        lines += [f"### {number}. {task['title']} ({task['place']})", "", f"{task['why_now']}", "", f"- Goal: {task['goal']}",
                  f"- In the way ({task['obstacle']}): {task['obstacle_is']}", f"- Another way: {task['other_way']}",
                  f"- Needs: {', '.join(map(str, task['needs'])) or 'nothing'}", f"- Gives: {', '.join(map(str, task['gives'])) or 'the end of the story'}", ""]
    return "\n".join(lines + ["## How it ends", "", plan["ending"], ""])


def stop(words):
    """The same Stop that specialists.py catches: that file may be running as the main program."""
    import sys
    program = next(sys.modules[name] for name in ("__main__", "specialists") if hasattr(sys.modules.get(name), "Stop"))
    return program, program.Stop(words)


def ask(job, settings, role, user, label):
    program, _ = stop("")
    job.note(f"{program.load_specialist(job.recipe[role])['name']}: {label}")
    answer = program.call(job, settings, role, user, label)
    job.save()
    return answer


def good_plan(job, settings, world, user, label):
    """Ask the planner until the program finds nothing wrong."""
    request = user
    for attempt in range(REPAIRS + 1):
        answer = ask(job, settings, "story_planner", request, label if not attempt else f"{label}, repair {attempt}")
        try:
            plan = read_plan(answer)
            wrong = problems(plan, world)
        except ValueError as e:
            wrong = [str(e)]
        if not wrong:
            job.note("  Passed: every task can be finished.")
            return plan
        for one in wrong:
            job.state["problems"].append({"stage": "plan", "found_by": "program", "problem": one})
        job.note("  Sent back to the planner: " + " | ".join(wrong[:6]))
        request = f"{user}\n\n# Your last answer\n\n{answer}\n\n# What is wrong with it\n\n" + "\n".join(f"- {one}" for one in wrong) \
            + "\n\nAnswer with the complete corrected JSON. Keep everything that was right."
    raise stop("The planner couldn't make a plan that can be finished. Press Continue to let it try again, or start a new story.")[1]


def write(job, name, what):
    text = what if isinstance(what, str) else json.dumps(what, ensure_ascii=False, indent=1)
    (job.dir / name).write_text(text.rstrip() + "\n")


SHAPE = ("For each task write:\n\n### Task NUMBER: TITLE\n**Arriving:** what you see\n**NAME:** \"what the person who asks says\" (leave this line out if "
         "nobody asks)\n**In the way:** what happens at the obstacle\n**Done:** what you find or learn, with everything in \"gives\"\n"
         "**Hint:** one line for a player who is stuck")
EXTRAS = ("Two parts.\n\n### Rumours\nSix things patrons say in the tavern, as a numbered list. Four are true hints about this story, two are wrong. End each "
          "with (true) or (wrong).\n\n### Side quests\nThree small, optional jobs from residents, with nothing to do with the main story. For each: **Title**, "
          "who asks and where, what they say, what has to be done and where, a small surprise, and the reward (5 to 40 gold, or a useful thing).")


def advance(job, settings):
    """Carry a story forward. Every finished step is a file, so a story that was stopped goes on where it was."""
    s, world = job.state, (MILLBROOK / "world.md").read_text()

    def phase(name):
        s["phase"] = name
        job.save()
        return s["pause"] == "every_step"
    if not job.text("ingredients.txt"):
        write(job, "ingredients.txt", "\n".join(f"- {what}: {random.choice(those)}" for what, those in INGREDIENTS.items()))
        job.note("The ingredients of this story:\n" + job.text("ingredients.txt").rstrip())
    start = f"# The world\n\n{world}\n\n# The ingredients of this story\n\n{job.text('ingredients.txt')}\n\n# What the owner of the game asks for (it goes " \
            f"before the ingredients)\n\n{job.text('request.md')}\n\nThe heroes are level 1."
    if not job.text("draft.json"):
        phase("plan")
        draft = good_plan(job, settings, world, start, "plan")
        write(job, "draft.json", draft)
        write(job, "plan.md", in_words(draft))
        if phase("story_check"):
            return
    if not job.text("story.json"):
        draft = job.text("draft.json")
        if not job.text("check.md"):
            phase("story_check")
            write(job, "check.md", ask(job, settings, "story_checker", f"# The world\n\n{world}\n\n# The ingredients of this story\n\n{job.text('ingredients.txt')}"
                                         f"\n\n# The plan\n\n{draft}", "does it make sense?"))
        found, plan = job.text("check.md").strip(), json.loads(draft)
        if passes(found):
            job.note("  Story checker: PASS")
        else:
            if unproven(found):
                found += "\n\nThe plan must also make these true:\n" + "\n".join(f"- {one}" for one in unproven(found))
            job.note("  Story checker found:\n" + found)
            if phase("story_repair"):
                return
            plan = good_plan(job, settings, world, f"{start}\n\n# Your plan\n\n{draft}\n\n# What the story checker found\n\n{found}\n\nRepair these problems "
                             "with the smallest changes that work, and keep the rest. Answer with the complete JSON.", "improve the plan")
        write(job, "story.json", plan)
        write(job, "plan.md", in_words(plan))
        stopping = phase("story_words")
        if stopping or s["pause"] == "after_plan":
            job.note("Paused: the story plan is ready. Read the Plan tab, then press Continue to have the words written.")
            return
    plan = json.loads(job.text("story.json"))
    told = f"# The world\n\n{world}\n\n# The story plan\n\n{json.dumps(plan, ensure_ascii=False, indent=1)}\n\n# What to write now\n\n"
    half, many = (len(plan["tasks"]) + 1) // 2, len(plan["tasks"])
    for name, words, label in (
            ("words_1.md", f"The words for tasks 1 to {half}. {SHAPE}", f"tasks 1 to {half}"),
            ("words_2.md", f"The words for tasks {half + 1} to {many}. {SHAPE}\n\nAfter the last task add:\n\n### The end\nthree to five sentences",
             f"tasks {half + 1} to {many}"),
            ("extras.md", EXTRAS, "rumours and side quests")):
        if not job.text(name):
            phase("story_words")
            write(job, name, ask(job, settings, "quest_writer", told + words, label))
            if s["pause"] == "every_step":
                return
    write(job, "story.md", in_words(plan) + "\n---\n\n# What the player reads\n\n" + job.text("words_1.md") + "\n\n" + job.text("words_2.md")
          + "\n\n---\n\n# Extras\n\n" + job.text("extras.md"))
    phase("done")
    job.note("Done. Read the Story tab.")
