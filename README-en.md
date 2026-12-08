# Gomoku DP · two stages of one Gomoku AI

> Chinese version: [README.md](README.md)

This repository holds two stages:

| Folder | What it is | Status |
|---|---|---|
| **[`v1/`](v1/)** | a Gomoku AI: alpha-beta search, an exact endgame DP and a browser front end | ✅ **v1.0 complete and frozen** |
| `v2/` | planned: pull the bot out into a plugin interface, then self-play and reinforcement learning | ⏳ not started |

---

## What v1 is

An AI that plays a full game against you:

- play in the browser, **choosing black or white**
- about **1–2 seconds a move** (four plies inside a five-second budget)
- blocks open threes and rush fours; with **ten or fewer cells left it solves the endgame exactly** (win / loss / draw)
- **86 automated tests** across rules, search, API and endgame
- ships an **11-page course paper**, seven interactive topic pages (Chinese and English), three match experiments with raw data

**It has beaten the person who wrote it** — which is the best test this project ever had.

---

## Running v1

```powershell
cd v1
.\launch.cmd          # Windows: clears the ports, starts both servers, opens the browser
```

macOS / Linux:

```bash
cd v1
chmod +x launch.sh && ./launch.sh
```

Python 3.10 or newer. Details in [v1/README-en.md](v1/README-en.md).

---

## v1 in one sentence

> Three match experiments agree: **adding depth did not make it stronger**
> (12:8 at depths 2 vs 3, 3:3 at depths 4 vs 5), while a 40-game audit showed the game
> is usually decided around **ply 34**. The bottleneck is judgement, not horizon.
> **v1 therefore ships four plies and turns to threat search (VCF/VCT).**

Paper: [`v1/docs/paper/main.pdf`](v1/docs/paper/main.pdf)

---

## What v2 is meant to be (under discussion)

1. **Decouple the bot**: one interface, `choose(board) -> move`, so the rules never depend on a particular AI
2. **Self-play**: any two bots against each other, with automatic scoring
3. **Learning**: imitation from the v1 engine first, then self-play reinforcement learning

**Why discuss first**: most of the pain in RL is plumbing — data, evaluation, reproducibility — not compute.
Build the measurable foundation before training anything.
