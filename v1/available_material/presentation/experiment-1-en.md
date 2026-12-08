# Experiment 1 · I expected depth to help; the data said no

> Chinese version: [experiment-1.md](experiment-1.md)

> Purpose: one slide-ready page. **A headline, three numbers, one explanation, one reflection.**
> Data: `available_material/experiments/match_depth2_vs_1s.json`

---

## Headline (under the title)

> **Going from 2 plies to 3 plies won 4 fewer games out of 20.**

---

## Setup (thirty seconds when presenting)

- Two versions: A at a fixed depth of 2, B with one second of iterative deepening (measured at depth 3)
- **Everything else identical**: same evaluation, same candidate generation, same endgame solver
- Ten fixed openings, each played **once with each colour** → 20 games

> Why both colours: the first-move advantage is large, and playing once would fold "who moved first" into "who is stronger".

---

## Result

```
A (depth 2)  12 wins
B (depth 3)   8 wins
```

**But this line is the one that matters:**

```
black won 18 of 20
```

**The first-move advantage dominates.** Split by colour:

| | A as black | A as white |
|---|---|---|
| A wins | **10 / 10** | 2 / 10 |
| B wins | 0 | **8 / 10** |

**In both colours, depth 2 is no worse than depth 3.**

---

## Why (this is the point of the slide)

> **When the evaluation is inaccurate, looking further means being wrong further ahead.**
>
> Depth multiplies the evaluation's error layer by layer:
> it believes it sees more clearly, while it is actually planning further in the wrong direction.

---

## One-line reflection (for the conclusion slide)

> **"Trying harder" is not the same as "being right".**
> **This experiment moved my optimisation from "search deeper" to "judge better".**

---

## Likely questions

| Question | Answer |
|---|---|
| Is 20 games enough? | Not for significance, so the claim is "no advantage under this setup", not "definitely worse" |
| Which depth do you ship? | 2 (a one-second budget reaches 3, and the data says it costs nothing, so it stays) |
| What next? | Replace the evaluation with a pattern table rather than adding depth |
