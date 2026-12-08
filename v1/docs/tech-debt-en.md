# Technical debt

> Chinese version: [tech-debt.md](tech-debt.md)

> Purpose: things we **know are imperfect but deliberately deferred**.
> Each entry says what it is, today's impact, when it will be repaid, and how to verify.
> When the presentation asks "what is weak in your system", open this page — **admitting a gap is more convincing than claiming perfection**.

---

## 1. `find_fatal` scans the whole board at every node

- **Now**: 225 cells per call, about 0.36 ms, once per internal search node.
- **Impact**: a midgame move takes ~50 ms and a sizeable share is this.
- **Why it can be faster**: if the board holds no pending four after each move, any new fatal point must pass through the last move and lies within 4 cells of it. The scan shrinks from 225 to ~32 cells — **7× faster**.
- **When**: before the stage-6 performance work.
- **Verify**: same positions before and after; `nodes` and the chosen move must be identical.

---

## 2. Candidate radius is fixed at 1

- **Now**: `CANDIDATE_RADIUS = 1`, one cell around every stone.
- **Impact**: in a quiet position the distant key move never enters the candidate set — the **only place where moves can be missed**.
- **Possible fix**: widen to radius 2 when quiet (threat lines ≤ 1), paired with a smaller quota.
- **When**: stage 6, together with the `k(T)` tiers.
- **Verify**: 50 fixed-opening games, win rate and per-move latency.

---

## 3. No dedicated double-threat detection (four-three, double three)

- **Now**: `find_fatal` catches one-move wins only; two-move threats are seen indirectly by the depth-2 search.
- **Impact**: threats further than three plies away are invisible — the usual cost of a fixed depth.
- **Why deferred**: hand-written pattern rankings slide into symbolism, and the difference between four-three and double-three is *tempo*, which no static table expresses.
- **When**: the stage-5 endgame DP gives exact values for the last 12 cells, which lets us measure how much the search misses.

---

## 4. The `k(T)` tiers are not enabled

- **Now**: `candidate_limit` scales with empty cells only; the character-dependent `k` is not wired in.
- **Impact**: none (default equals k = 1.0).
- **When**: stage 6, after the thresholds are calibrated by experiment.

---

## 5. The plan documents and the real paths disagree

- **Now**: `docs/Plan.md` mentions `docs/learning/` and `docs/presentation/`, while the material lives in `available_material/`.
- **Impact**: a reader following the plan looks in the wrong place.
- **When**: stage 8, while assembling the presentation.
