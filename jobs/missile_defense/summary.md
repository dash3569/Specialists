# missile_defense

- Result: **finished**
- Program: `/home/al/Projects/Specialists/jobs/missile_defense/game.py`
- Model time: 62 min 39 s over 9 steps, 6 test runs
- Problems found and fixed along the way: 1

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Planner | plan | 5 min 56 s | 1,702 |
| 2 | Builder | stage 1 | 4 min 30 s | 1,397 |
| 3 | Builder | stage 2 | 6 min 3 s | 2,688 |
| 4 | Builder | stage 3 | 9 min 21 s | 4,139 |
| 5 | Builder | stage 4 | 12 min 9 s | 5,259 |
| 6 | Fixer | fix, stage 4 | 4 min 46 s | 179 |
| 7 | Builder | stage 5 | 12 min 45 s | 5,400 |
| 8 | Reviewer | review 1 | 5 min 45 s | 582 |
| 9 | Lesson writer | lessons | 1 min 24 s | 99 |

## Problems

- Stage 4 (test): The program crashed before its window started. `SyntaxError: name 'high_score' is used prior to global declaration`

## Proposed lessons

1. **Declare `global` before any use.** In every function that modifies a module-level variable, place the `global` statement as the very first line of the function body, before any read or write of that name. Python raises a `SyntaxError` if the name appears in an expression earlier in the same function, even if the `global` line is syntactically present. (from: `SyntaxError: name 'high_score' is used prior to global declaration`)

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons missile_defense`
