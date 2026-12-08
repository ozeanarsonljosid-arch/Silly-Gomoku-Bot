# Gomoku DP · v1

> Chinese version: [README.md](README.md)

> **Version: v1.0 (frozen, no further edits)**
> This folder is the complete v1 snapshot: engine, tests, material, experiment data and the paper.
> v2 lives beside it; see [../README-en.md](../README-en.md).

> A Gomoku AI written from scratch: **alpha-beta search plus an exact endgame dynamic program**.
> Front end and back end are separate, it plays a full game, and **it has beaten the person who wrote it**.

---

## What it does today

- Play in the browser and **choose black or white** (as white, the computer opens)
- The computer answers in about **0.45 s** (inside a one-second budget)
- It blocks open threes and rush fours, and with **<= 10 empty cells it computes the truth** (win / loss / draw)
- **79 automated tests** covering rules, search, the API and the endgame

---

## Quick start

**Windows**: double-click `launch.cmd` (it clears stale processes on the ports first), then press **Ctrl + F5** in the browser.

**macOS / Linux** (Python 3.10 or newer required):

```bash
chmod +x launch.sh
./launch.sh
```

Press `Ctrl + C` to stop.

By hand:

    python src\gomoku_dp\server.py
    python -m http.server 5173 --directory web --bind 127.0.0.1

---

## Layout

    gomoku-dp/
    ├─ src/gomoku_dp/      engine (game / evaluate / search / endgame / server)
    ├─ tests/              79 tests
    ├─ web/                front end (canvas board; it judges nothing)
    ├─ scripts/            experiments and benchmarks
    ├─ docs/               plan and technical debt
    ├─ available_material/ teaching and presentation material
    ├─ launch.cmd           Windows one-click start
    └─ launch.sh            macOS / Linux one-click start

---

## The algorithm at a glance

| Component | Approach | Key numbers |
|---|---|---|
| **Evaluation** | 572 five-cell windows, weights (0,1,10,200,20000,1000000) | about 366 us per call |
| **Search** | negamax plus alpha-beta pruning | pruning takes 601 nodes down to 72 |
| **Depth** | 2 by default; iterative deepening when a time budget is given | a one-second budget spends about 0.45 s and reaches depth 3 |
| **Candidates** | one cell around stones, fatal points always included, then ordering and a quota | pool of 100+, 8-24 actually searched |
| **Endgame** | exhaustive with memoisation when <= 10 cells remain | worst case 2180 positions in 18 ms |
| **Transposition table** | Zobrist hashing, exact values only | off by default (measured no gain) |

---

## Verification

    python -m pytest -q                      # 79 passed
    node scripts/check_demos.mjs             # 14 demo pages do not go blank
    python scripts/match.py --openings 10    # a twenty-game match

**One experiment result** (details in `available_material/experiments/`):

> Depth 2 versus depth 3 over twenty games: **12 : 8** - **more depth was not stronger**.
> And black won 18 of 20: the first-move advantage dominates, so the colours must be split before reading anything into it.

---

## Material

`available_material/` holds everything prepared for the presentation:

| Folder | Content |
|---|---|
| `html/` | seven interactive topic pages (Chinese and English): search tree, board walkthrough, evaluation, alpha-beta, endgame DP, transposition table, bounds and hashing |
| `cards/` | principle cards |
| `experiments/` | raw experiment data and analysis |
| `presentation/` | slide-ready text |
| `notes/` | development log (54 entries, both languages) |

---

## Known weaknesses

Recorded in [docs/tech-debt.md](docs/tech-debt.md), five entries, for example:

- candidates only look one cell around stones, so distant moves are invisible
- the time limit is soft (a 400 ms budget can take 489 ms)
- the evaluation barely separates an open three from a closed one (only 2.6x)

---

## Roadmap

- [ ] A/B the pattern table (change the evaluation rather than the depth)
- [ ] Threaded server (several people playing during the presentation)
- [ ] Presentation script and Q&A
