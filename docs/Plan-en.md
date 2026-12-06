# Gomoku DP Project — One-Person Execution Plan

> Version v0.3 · 2026-12-06 · This is the current plan; the Chinese edition is `Plan.md` / `Plan.tex` / `Plan.pdf`
> The old v0.2 set has been removed; history is preserved at `git tag v0.2-plan`

---

## Zero · If you only have three minutes

1. The deliverable is a **web-based Gomoku (five-in-a-row)**: you click in the browser, the computer thinks on the server.
2. The engine plays in two regimes: **four plies of lookahead** in the opening and middlegame (approximate); **full enumeration** once only a dozen empty cells remain (exact).
3. **The grade is mostly the algorithm** (this is an OR course presentation); frontend/backend separation is your personal gain and gets one slide. What you must be able to explain is **why it is designed this way**.
4. There are **eight stages**. Each one ends with something you can open and verify yourself.
5. Every small step runs the same loop: explain → you decide → I write the code → run the tests → commit. **One small piece at a time.**

---

## One · What this project looks like

Two programs run on your machine at the same time, in two terminal windows, on two ports:

```
   ┌──────────────────────────┐            ┌──────────────────────────┐
   │  FRONTEND (the browser)   │   HTTP     │  BACKEND (Python)         │
   │  port 5173                │ ────────►  │  port 8000                │
   │                          │   JSON     │                          │
   │  · draws the board        │ ◄────────  │  · validates a move       │
   │  · handles mouse clicks   │            │  · detects five-in-a-row  │
   │  · shows "thinking…"      │            │  · picks the AI move      │
   │  · owns no game rules     │            │  · solves endgames        │
   └──────────────────────────┘            └──────────────────────────┘
              ↑                                          ↑
              └───── they talk only through one frozen ──┘
                     agreement (the "API contract")
```

**Why must it be two programs?** Because that split *is* the skill you are here to learn. The frontend does not need to know how the backend is written; the backend does not need to know what the page looks like. Neither blocks the other: the frontend is built against fake data (mocks) and swaps in the real backend later.

**Why can't we just solve the whole board up front?** A 15×15 board with three states per cell gives about 3²²⁵ ≈ 10¹⁰⁷ positions. The observable universe holds roughly 10⁸⁰ atoms. Exhaustive search over the full board is therefore impossible; the only option is to divide the work between "look a few plies ahead" and "finish the endgame exactly".

---

## Two · The eight stages at a glance

| # | Stage | Goal in one sentence | The one-line pass condition |
|---|---|---|---|
| 1 | Setup | Both programs start, and the browser shows an empty board | Kill the backend; the page does not go blank |
| 2 | Rules engine | The backend alone decides legality, five-in-a-row, full board | 1000 random games, zero illegal moves |
| 3 | Lookahead | The engine picks a move and beats a random player | 100 out of 100 games won |
| 4 | Integration | A full game is played in the browser against the AI | Backend down → clear error; backend up → full game |
| 5 | Exact endgame | With a dozen cells left, the engine proves win / loss / draw | Matches brute force on 200 six-cell positions |
| 6 | Make it faster | Deeper within the same time, and stops when time is up | Never hangs; ≥70% wins against the stage-3 engine |
| 7 | Evidence | Numbers and charts instead of "it feels strong" | Four figures regenerate with one command |
| 8 | Present it | Twelve minutes, and the audience follows | Two timed rehearsals at 12 min ±30 s |

Total: about **9.5 weeks** at 10–12 hours per week. If you only have 6 weeks, cut in the order given in section six.

**Weighting: about 80% algorithms and experiments, 20% frontend and integration.** The frontend stops at “play a move, see the result, see it thinking”.

**Every stage trains two tracks at once:**

- **Track A — frontend/backend separation**: L1 contract → L2 independent run → L3 mock-first integration → L4 contract evolution → L5 two-sided verification
- **Track B — backend algorithms**: rules → search → endgame → evaluation

---

## Three · Stage by stage

### Stage 1 · Setup (0.8 week)

- **Goal**: no algorithms yet. Get "two ports + one mock + an empty board" running.
- **What you'll see**: `localhost:5173` shows an empty 15×15 board. Close the backend window and the page says "backend not running" instead of going blank.
- **What you do**: (1) choose three of the API fields from my candidates (2) start each program yourself in its own terminal (3) call the endpoint once with `curl` and read the raw reply.
- **What I do**: directory skeleton, draft `openapi.yaml`, three mock payloads, a 50-line fake service, the empty-board page, two launch scripts, README.
- **Pass**: (1) both terminals start (2) the board renders 15×15 (3) no blank page when the backend is down (4) a clean run following the README alone.
- **Data structures**: none in this stage — only JSON files and paths.
- **Separation**: L1 contract awareness; first half of L2.

### Stage 2 · Rules engine (1.5 weeks)

- **Goal**: the backend decides on its own whether a move is legal, whether someone has five in a row, and whether the board is full — with no browser involved.
- **What you'll see**: five moves in a row from the terminal, each returning 200 and a new board; the sixth move onto an occupied cell returns 400 and an error code.
- **What you do**: (1) choose how the board is stored (2-D list vs. flat list — I give you a comparison) (2) hand-write `undo`, or the win check for one direction (3) invent five test cases; you set the exam, I sit it.
- **What I do**: skeleton, 30 tests, a 1000-game random self-play script.
- **Pass**: (1) 30 tests green (2) 1000 random games with zero illegal moves (3) board identical cell-by-cell after undo (4) **the frontend was not touched in this stage** — that is the proof the split is real.
- **Data structures**: E1 board representation and undo; E2 coordinates as dictionary keys.
- **Separation**: L2 complete — the backend can play a game on its own.

### Stage 3 · Lookahead (1.5 weeks)

- **Goal**: the engine picks a move, and is clearly better than playing at random.
- **What you'll see**: one command plays 100 games against a random opponent and prints 100:0.
- **What you do**: (1) fill in an evaluation weight table (how much is an open four worth, an open three — I hand you an empty table) (2) work out one two-ply tree by hand and check that the program's number matches.
- **What I do**: negamax + α-β, the equivalence test, the match script.
- **Pass**: (1) on 50 positions the pruned and plain versions return the same score and the same move (2) 100/100 wins against random (3) ≤500 ms per move (target, not a hard gate — if missed, document why).
- **Data structures**: E3 one scanning routine reused across four directions; E4 recursion vs. an explicit stack.
- **Separation**: first half of L3 — the frontend keeps building against mocks.

### Stage 4 · Integration (0.7 week) — **the most critical stage**

- **Goal**: flip the mock switch off and let the browser play a complete game against the engine.
- **What you'll see**: click a cell → stone appears → "thinking…" → reply move → the five winning stones highlighted.
- **What you do**: (1) flip the switch yourself, from mock to real backend (2) record **five real failures** in the form symptom / cause / fix.
- **What I do**: four real endpoints, error codes, the frontend wiring, contract tests.
- **Pass**: (1) a full game is playable (2) a clear message when the backend is down (3) four contract tests green (4) at least five logged failures.
- **Data structures**: JSON ↔ objects; a record as a dictionary.
- **Separation**: L3 complete; L4 if time allows (not graded).

### Stage 5 · Exact endgame (1.5 weeks) — **the academically most important stage**

- **Goal**: with a dozen empty cells left, the engine stops guessing and proves "I win / I lose / draw".
- **What you'll see**: set up an endgame → press "solve exactly" → verdict, how many positions were visited, how long it took.
- **What you do**: (1) write the pseudocode for this recurrence (2) solve a four-cell endgame by hand and check it against the program (3) decide whether the cap is 10 or 12 cells.
- **What I do**: state encoding, memoisation, an iterative version that cannot blow the stack, counters.
- **Pass**: (1) 200 random six-cell endgames match brute force 100% (2) twelve cells in ≤5 s (target) (3) the contract is bumped to v1.1 and logged.
- **Data structures**: E5 memoising a function; E6 turning a position into a hashable key.
- **Separation**: L4 (optional) — how a contract is versioned and both sides follow it.

### Stage 6 · Make it faster (1 week)

- **Goal**: look deeper in the same time, and stop the moment time is up.
- **What you'll see**: the thinking panel walks depth 1 → 2 → 3 → 4 and keeps the best completed one.
- **What you do**: (1) pick the candidate radius (only empty cells near existing stones) (2) read the profile table and decide what to optimise first.
- **What I do**: iterative deepening, time cap, candidate generation, pattern scoring, optional transposition table.
- **Pass**: (1) a timeout guard that always holds (2) a depth / nodes / time table (3) ≥70% wins against the stage-3 engine.
- **Data structures**: bit operations (optional) — how one integer can stand for a whole line.
- **Separation**: add a panel without touching the contract — itself an exercise that proves the contract is sufficient.

### Stage 7 · Evidence (1.5 weeks)

- **Goal**: let the numbers speak.
- **What you'll see**: four figures — depth vs. strength, exact vs. approximate disagreements, time vs. nodes, compute comparison.
- **What you do**: (1) fix the experiment protocol (seeds, machine) (2) pick three cases where thinking deeper plays worse.
- **What I do**: experiment scripts, figures, tables.
- **Pass**: (1) figures regenerate with one command (2) ≥20 exact-vs-approximate disagreements analysed (3) every claim carries data.
- **Separation**: L5 (optional) — one fixture file feeds both test suites; break one field name and both must go red.

### Stage 8 · Present it (1 week)

- **Goal**: twelve minutes, and the audience can repeat your core claim afterwards. Split: about 10 minutes algorithms, 1.5 minutes demo, one line on separation.
- **What you'll see**: slides, per-slide points, a spoken script in your own register, twelve likely questions.
- **What you do**: (1) rewrite the script in your own voice (2) two timed rehearsals (3) decide what stays on each slide and what gets cut.
- **What I do**: outline, per-slide points, first draft of the script, Q&A predictions.
- **Pass**: (1) 12:00 ±30 s (2) for every slide you can answer "what question does this slide answer" (3) ten likely questions answered in 30 seconds each.

---

## Four · The shape of every small step

I no longer paste a wall of code. Every task arrives as one card:

```
1. What this step does (one sentence)
2. Data structures involved: must-write = …, only-recognise = …
3. A 20-minute exercise with an answer you can check yourself
4. Code map: which file, which function, why that one
5. Your call: a fork in the road, option A vs. B, with the cost of each
6. Pass command: one runnable test plus the expected output
```

---

## Five · How we work together

| Round | Who | What happens |
|---|---|---|
| 1 | me | The task card (items 2–6 filled in) |
| 2 | you | Read, ask, decide (item 5: A or B) |
| 3 | me | Write the **smallest** version that works, plus its tests |
| 4 | you | Run the pass command yourself and paste the output; iterate if red |
| 5 | me | Explain why it is written this way, and give the commit message |
| 6 | you | Say "done", or ask for a change |

One file or one small feature per round. Changes stay under about 200 lines.

---

## Six · Schedule and what to cut

At 10–12 hours per week:

| Week | Content |
|---|---|
| 1 | Stage 1 — Setup |
| 2–3 | Stage 2 — Rules engine |
| 3–4 | Stage 3 — Lookahead |
| 5 | Stage 4 — Integration (0.7 wk) |
| 6–7 | Stage 5 — Exact endgame |
| 7–8 | Stage 6 — Make it faster |
| 8–9 | Stage 7 — Evidence (1.5 wk) |
| 9 | Stage 8 — Present it |
| buffer | 0.5 week |

**With only 6 weeks, cut from the bottom up:** drop the buffer → keep only the time cap in stage 6 → simplify the stage-4 error message → lower the endgame cap from 12 to 8–10 cells.

**Never cut:** the stage-1 contract, the stage-2 tests, the one real integration in stage 4, and the brute-force cross-check in stage 5.

---

## Seven · Defaults I have assumed

| # | Assumption | To change it |
|---|---|---|
| A1 | Stack: Python backend + plain web frontend, **no Node** | Say "I want React" — add 2–3 weeks |
| A2 | Runs on your own Windows machine only, no public deployment | Say "the teacher will click it live" — add deployment |
| A3 | Chinese UI and comments, English technical terms | Say "all English" |
| A4 | 15×15 freestyle Gomoku, **no Renju restrictions** | Say "with Renju" — add about a week |
| A5 | Performance is a target, not a gate (endgame correctness is the exception) | If the rubric demands it, the gates come back |
| A6 | Local git first; push to GitHub only at the end | Say "push now" |
| A7 | Presentation: 12 minutes, Chinese, with a live demo prepared | Tell me the real requirement |
| A8 | Graded on algorithms and experiments; engineering is one line | If the rubric scores engineering, restore L4/L5 |

---

## Eight · Glossary

| Term | In one plain sentence |
|---|---|
| frontend | The part you see in the browser; it draws and receives clicks |
| backend | The Python program running in the background; it computes and judges |
| port | A door number on one machine; frontend 5173, backend 8000 |
| HTTP / request | The frontend "shouts" a message; the backend "shouts" one back |
| JSON | The text format they speak, e.g. `{"row": 7, "col": 8}` |
| API contract | A frozen agreement: what is asked, what comes back, what an error looks like |
| mock | A hard-coded fake reply so the frontend can work before the backend exists |
| integration | The first time both sides are really connected — and the bug hunt that follows |
| git / commit | A snapshot of the code; a commit is one snapshot with a message |
| test | Code that automatically checks whether the program did the right thing |
| algorithm | A procedure for solving a problem |
| depth | How many plies ahead. Depth 4 = me, you, me, you |
| pruning | Throwing away branches that provably cannot change the answer |
| endgame | The phase where the board is nearly full and only a dozen cells remain |
| WDL | Win / Draw / Loss |
| memoisation | Remember positions already solved and look them up instead of recomputing |
| data structure | How data is arranged (list, dict, set, bits); the wrong choice is slow or unwritable |

---

## Nine · Change log

| Version | Date | Change |
|---|---|---|
| v0.2 | 2026-12-01 | Team version, six weeks (removed; see `git tag v0.2-plan`) |
| v0.3 | 2026-12-06 | Rewritten for one person; two tracks (frontend/backend separation + algorithms); eight stages; per-stage data-structure support and pass criteria |
