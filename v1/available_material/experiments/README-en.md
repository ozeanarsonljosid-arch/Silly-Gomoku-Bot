# Experiment · depth 2 versus depth 3 (one second of iterative deepening)

> Chinese version: [README.md](README.md)

> Script: `scripts/match.py`　Raw data: `match_depth2_vs_1s.json`
> Date: 2026-12-07

---

## 1. Setup

| Item | Setting |
|---|---|
| Side A | fixed depth 2 (about 50 ms per move) |
| Side B | one second of iterative deepening (measured at depth 3, about 450 ms per move) |
| Openings | 10 fixed openings (the first 1–3 moves are scripted) |
| Games | each opening played twice, **once with each colour** → 20 games |
| Draw rule | more than 120 plies counts as a draw |
| Held constant | same evaluation, candidate generation and endgame solver on both sides — only the depth differs |

**Why both colours**: the first-move advantage is large; playing once would fold it into the comparison.

---

## 2. Result

```
A (depth 2)   12 wins
B (depth 3)    8 wins
draws          0
```

**67.9 seconds in total, 19.3 plies per game on average.**

### Split by colour

| | A as black (10 games) | A as white (10 games) |
|---|---|---|
| A wins | **10** | 2 |
| B wins | 0 | **8** |

**Black won 18 of the 20 games.**

---

## 3. Two conclusions

### (1) The first-move advantage dominates everything

```
black 18 wins, white 2
```

Whoever moves first wins — **that is freestyle Gomoku's first-move advantage, not engine strength**.

So the head line 12:8 **cannot be read directly as "who is stronger"**; the colours must be separated.

### (2) Per colour, depth 3 is **not stronger — it is weaker**

| As black | win rate |
|---|---|
| A (depth 2) | **10 / 10** |
| B (depth 3) | 8 / 10 |

| As white | win rate |
|---|---|
| A (depth 2) | **2 / 10** |
| B (depth 3) | 0 / 10 |

**In both colours, depth 2 is no worse than depth 3.**

---

## 4. Why deeper can be worse

The most likely explanation: **the evaluation has clear flaws, and depth amplifies them.**

```
the evaluation says "this position is good" — but it is wrong
the deeper the search, the more wrong judgements are accumulated
and the move chosen is the one planned furthest in the wrong direction
```

**This is the classic "deep search plus weak evaluation yields negative value".**

---

## 5. What this experiment does not prove

| Limitation | Note |
|---|---|
| Small sample | 20 games over 10 openings; 12:8 could fluctuate |
| Few openings | the first three plies are scripted, so variety is limited |
| No significance test | nothing here claims a statistically significant difference |
| One variable only | depth; evaluation and candidate generation were untouched |

**So the claim is: "under this setup, depth 3 showed no advantage".**
**Not: "depth 3 is definitely worse".**

---

## 6. Where to go next

| Direction | Reason |
|---|---|
| **Improve the evaluation (pattern table)** | the experiment says the bottleneck is judgement, not look-ahead |
| Widen candidates (radius 2) | same reason: let it see distant moves |
| Larger sample | at least 50 games before quoting numbers in the presentation |

**Conclusion: stop adding depth and start making the evaluation accurate.**
