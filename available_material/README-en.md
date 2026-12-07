# Material library `available_material`

> 中文版：[README.md](README.md)

Everything the talk needs lives here. **This is not the final slide deck**; it is material that can be dropped straight into slides, a script, or a live demo.

| Directory | Contents | Shape |
|---|---|---|
| `html/` | Visualisations you can run live | single file, double-click, no network |
| `cards/` | Principle cards: intuition → formalisation → pseudocode → code mapping → complexity | one algorithm per card |
| `notes/` | Development log: what each step did, the key numbers, the traps | newest first |

---

## What is here

> **About the translations**: every topic has an `-en.html` edition with an English filename
> (for example `04-alpha-beta-en.html`); it is a faithful translation of the Chinese original,
> with code and comments left untouched.

> Every file comes in a Chinese original and an -en English edition (html/, cards/, 
otes/ alike).

### `html/07-哈希与下界.html`

**Two easy things to get wrong, explained on their own.** Four sections:

- 1. Walk the “pruned to 800 while the truth is 900” mistake step by step (A gives 800 ≥ β=600, prune, three branches never tried)
- 2. Why that number is wrong: 800 means “at least 800”, and the truth may lie further right
- 3. **The fix**: `and not cut` — nothing unfinished is copied; fewer hits, never wrong
- 4. **How hashing works**: a random table, XOR in, XOR again to undo — with a clickable board showing the 64-bit fingerprint live, plus a one-click demo of two routes producing the same fingerprint
- **5. What a wrong copy costs**: an eight-step story — “≥800” stored as the answer, M2 chosen, while M1 (truly 900) was right; then the same choice made correctly without the copy

### `html/06-置换表.html`

**Should a solved position be copied?** Four sections: two routes reaching one position → the memo → **a pruned score is not the answer** → the numbers.

- Section 1 walks `B-A → W-X → B-C` and `B-C → W-X → B-A` until the two boards coincide
- Section 2: a board on the left, the memo on the right. “First visit” scans all 572 windows (the counter moves) and writes an entry; the second visit scans nothing
- **Section 3 (the point)**: a small board on the left and the search tree on the right. Step through it: after A the search prunes, three branches grey out (D among them) and 800 would be stored while the truth is 900. At a threshold of 950 all four branches expand
- Section 4: our real numbers (depth 2 zero hits, depth 3 nine hits, pruning off 3447 hits and −25%)
- **Section 5**: three stages from shallow to deep — compute and store, a hit from a second route, then a bound stored and misused as exact (tree left, cache right)

### `html/05-残局DP.html`

**How the endgame is solved.** Four sections: the question → an interactive 66-step walk → the three rules → why it takes milliseconds.

- **No masks**: only "who played which cell" and "the verdict at this level"
- A **genuinely packed 7×7** (44 real stones + 5 empty cells) with no immediate five for either side; black wins after 16 positions with 4 memo hits
- The move strip reads like `B2 → W5 → …`, so the current line is obvious

### `html/04-α-β剪枝.html`

**The whole pruning story.** Eight sections: a job-hunting analogy → definitions of α and β → a **17-step demo on a real board** (board left, search tree middle, α/β panel right) → the ordering experiment → the three lines of code → the numbers → three misconceptions → two questions.

- α and β are shown live at every step, so you can see when and why they move
- An "order" button: **good order evaluates 5 leaves, bad order 7, and both answer 4**
- The last sections dismantle the usual worries: "pruning throws away good moves", "best_score is wrong after a cut"

### `html/03-估值算法.html`

**From 0 points to 40 000.** The page is a path from easy to hard:

1. **Rules + scoring table** (0/1/10/200/20000/1000000) at the top
2. **Scenario 1** empty board → 0
3. **Scenario 2** one stone at the centre → 20 (it sits in 20 windows)
4. **Scenario 3** two stones in a row → 72
5. **Scenario 4** open three → 667 (**with a per-window walkthrough**)
6. **Scenario 5** closed three (left end blocked) → 256, for comparison
7. **Scenario 6** jump four → 20 683
8. **Exercise**: what is an L-shaped three worth? (answer 156, expandable working)

**One sentence carries the talk**: the score is not "how many stones", it is "how many windows can still grow".

### `html/02-棋盘搜索演示.html`

**Search on a real board.** Position: black has (7,3)–(7,6) four in a row, the left end is blocked by white, so (7,7) is the only saving point.

The reply candidates are **generated**, not hard-coded: one cell around existing stones, sorted by distance to the centre — the same rule as `candidates()` in `search.py`. That is why it actually blocks.

Four things on one screen:

1. **Board**: the stone being tried, the stone just played (red ring), and which 5-cell windows produced the score (gold highlight)
2. **Search tree**: root → four white candidates → black's replies (pruned branches drawn dashed with ✂)
3. **Narration**: why each step happens, when alpha updates, why pruning is safe
4. **Numbers**: leaf scores, the conclusion per candidate, the alpha floor

**Three beats for the talk:**

> Beat 1 (board): white is facing a rush four; only (7,7) saves it.
> Beat 2 (arithmetic): after white blocks, black's four replies leave white 599 / 165 / 532 / 596 — black takes the smallest, 165, so the move is worth 165.
> Beat 3 (pruning): if white plays elsewhere, black's first reply makes five, −∞. **Worse than the 165 floor, so the remaining replies are skipped.** Four candidates, seven leaves evaluated.

### `html/01-搜索树动画.html`

**Alpha-beta in miniature.** An abstract 8-leaf tree in 12 steps, used to **explain the idea first** (no board involved).

- Arrow keys step through
- "Autoplay" runs at 1.5 s per step

**Suggested order**: 01 (concept), then 02 (real board). Together about three minutes — one demo slot.

### `cards/01-胜负判定-en.md`

The win-detection card: why four directions suffice, why "check only the placed stone" is correct, and the complexity of the naive and fast versions.

### `notes/开发日志-en.md`

Timeline from the planning stage to step 15, plus the material pool (numbers to quote, quotable lines, a trap list, comparison tables).

---

## How to add material

- A new visualisation → `html/`, named `NN-topic.html`
- A new algorithm explanation → `cards/`, one per algorithm, keep it short
- A new trap or a new number → append to the matching section of `notes/开发日志-en.md`

**Rule: material must be ready to walk on stage** — a number, a comparison, or a figure. If it has none of the three, it belongs in `notes`, not `html`.
