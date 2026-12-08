# Development log

> 中文版：[开发日志.md](开发日志.md)

> Purpose: what each step did, which traps we hit, which numbers came out.
> This is raw material for the talk (the slides are built in stage 8).
>
> **Rule: every conversation round updates this file** — explanation-only rounds too.
> At most five lines per entry, newest at the top.

---

### Discussion · Where else incremental (Zobrist) hashing is used

- **Essence**: an **incrementally maintainable fingerprint of a set** — a small change updates it in O(1), and it can be undone.
- **Same technique**: transposition tables and repetition detection in chess engines (threefold repetition, superko in Go), rollback netcode state checks (desync detection).
- **Similar ideas**: checksums for "are these two datasets identical", anti-entropy with Merkle trees for locating differences, build systems hashing an input tree into an action key.
- **One trap**: XOR cancels duplicates (two identical pieces XOR to zero) and ignores order — it fits sets and multisets, not sequences.

### Step 41 · Turning the experiment into presentation material

- **Output**: `available_material/presentation/experiment-1.md` (plus `-en`). One finished page: the headline "I expected depth to help; the data said no", three numbers, one explanation, one reflection.
- **Structure**: headline → thirty-second setup → result table split by colour → why (depth amplifies evaluation error) → reflection ("trying harder" is not "being right") → three likely questions.
- **Index**: the material README now lists both `experiments/` and `presentation/`.

### Step 40 · Win-rate experiment (depth 2 versus depth 3)

- **Method**: `scripts/match.py`. Ten fixed openings played with each colour = 20 games; A = fixed depth 2, B = one second of iterative deepening (reaching depth 3); both share the evaluation, candidate generation and endgame solver.
- **Result**: A **12 wins**, B **8 wins**, 0 draws, 67.9 seconds in total, 19.3 plies per game.
- **Key finding**: **black won 18 of 20** — the first-move advantage dominates. Splitting by colour: A as black 10-0, B as black 8-2; A as white 2 wins, B as white none. **In both colours depth 2 is no worse than depth 3.**
- **Explanation**: with a weak evaluation, extra depth amplifies its errors — the classic "deep search plus weak evaluation yields negative value".
- **Data**: `available_material/experiments/match_depth2_vs_1s.json`, analysis in the neighbouring README (both languages).
- **Limits**: 20 games, 10 openings, no significance test; the honest claim is "no advantage under this setup".

### Step 39 · One second of thinking time for the AI

- **Change**: `server.py` now calls `Searcher(time_limit_ms=1000)` instead of a fixed depth of 2.
- **Measured**: 428 ms after 6 moves, 493 ms after 20, 433 ms after 40 — all reaching **depth 3** at about 1000 nodes.
- **Why it does not use the full second**: depth 4 would take roughly four seconds, the predictor rejects it, so the search stops at depth 3 and the remaining budget goes unused.
- **Side effect**: the API tests got slower (77 tests from 1.2 s to 3.1 s), since every ai-move really searches now.
- **Next options**: accept it (stable and fast), add a hard deadline so the search can be interrupted, or run the win-rate experiment first to see whether depth 3 is worth anything.

### Step 38 · Iterative deepening with a time budget (stage 6, item 2)

- **Built**: `Searcher(time_limit_ms=200)`. It deepens one ply at a time, timing each layer; before starting a new layer it predicts (previous layer x 4) and stops when that will not fit, keeping the last completed answer. Without a budget the old fixed-depth behaviour is unchanged.
- **Measured (20-move position)**: fixed depth 2 takes 53 ms; a 200 ms budget gives 62 ms at depth 2; 400 ms gives **489 ms at depth 3**; 800 ms still 482 ms at depth 3 (depth 4 would need ~4 s, so the predictor blocks it).
- **Cost**: the extra shallow pass makes a 200 ms search ~9 ms slower than a fixed depth-2 search.
- **Known flaw**: the factor of 4 is optimistic — a 400 ms budget actually spent 489 ms, a **22% overshoot**. A hard guarantee needs a deadline check inside the search.
- **Tests**: +3 (budget under 300 ms, more time reaches deeper, no budget keeps the fixed depth) — **77 passing**.

### Step 37 · Page 07 section 1 becomes a tree (and a UI rule is recorded)

- **Request**: never use bar charts for game/search content again — draw a tree whenever it can be a tree.
- **Change**: the A/B/C/D bars became a search tree — root plus four candidates, tried ones green, pruned ones grey and dashed with ✂ labelled “not tried”, and D's 900 in red to show “known but never computed”.
- **Lesson**: a bar chart only shows magnitude; **it cannot show which branch was cut**, and that is exactly where pruning lives.
- **Rule**: game and search material uses trees from now on; bar charts only for plain numeric comparisons such as timing tables.

### Step 36 · Page 07 gains a fifth section: what a wrong copy costs (eight-step story)

- **Request**: an animation of the failure case.
- **Content**: the root has M1 and M2; “≥800” is wrongly stored → the comparison sees M1=800 < M2=850 → M2 is played; but P is truly 900, so **M1 was right**. The last step replays it without the copy: recompute → 900 → M1 ✅.
- **Presentation**: tree on the left, dictionary and a decision panel on the right, one sentence per step; the wrong path is outlined in red and turns green at step 8.
- **Verify**: `node scripts/check_demos.mjs` passes 14 pages; the dictionary contents and decision text of all eight steps were checked by script.

### Step 35 · Alpha-beta section 3 rebuilt with a real board and an alpha/beta panel

- **Request**: “make the alpha-beta demo board-based too, with alpha/beta changes on the right”.
- **Change**: three columns — **7x7 board | search tree (each node carrying its own α/β) | α/β panel plus a change log**.
- **Key point**: leaf scores are **really computed** with the same window evaluation on 7x7 (60 windows). Measured: A1=3, A2=21, B1=21, B2=3, C1=−7, so α=3 and both B and C are pruned after five leaves.
- **Two display bugs fixed**: β was not carried through (always showed +∞), and −10⁹ was displayed as −1000000000 instead of −∞.
- **Verify**: `node scripts/check_demos.mjs` passes 14 pages; both languages run 17 steps ending at α=3, β=+∞.

### Step 34 · New page: bounds and hashing (07)

- **Context**: the user still did not see why pruning gives a wrong number, asked for a dedicated section, plus “how did we fix it” and “how is the hash implemented”.
- **Page**: `07-哈希与下界.html` and `-en`. Four sections: walking the mistake, why the number is only a bound (number line), the `and not cut` fix, and the hash (clickable board with a live 64-bit fingerprint).
- **Interactive**: click to place stones and watch the fingerprint XOR along; undo XORs the same value back; one button demonstrates two routes over the same stones (black(1,1) → white(3,3) → black(1,3) and the reverse order) both yielding `1ba35cb6de3431d8`.
- **Another error fixed**: the first draft claimed “play (1,1) then (1,3), reverse it and the fingerprint matches” — **the colours swap, so the position differs**, the same class of mistake as step 29. Replaced by a “same stones, different order” button.
- **Verify**: `node scripts/check_demos.mjs` passes 14 pages; the two-route equality was checked by script.

### Step 33 · Section 5 now shows real boards

- **Feedback**: section 5 only had abstract nodes (root/A/B/P) and no board, so “the same position” was invisible.
- **Change**: three columns — **board | tree | cache**. Stage 2 now plays nine real plies: black (1,1), white (3,3), black (1,3) reaching P; back at the root, route B plays black (1,3), white (3,3), black (1,1) and lands on **exactly the same board**, where the second visit hits.
- **Correctness**: a script asserts the two route endpoints are the same set of stones, so the merge is not a drawing trick.
- **Stage 3**: the same two routes, but P was evaluated under a cutoff, so the cache says “≥800”; the hit copies 800 while the truth is 900.
- **Verify**: `node scripts/check_demos.mjs` passes 12 pages; every stage stepped through by script in both languages.

### Step 32 · Section 5 added: three stages from shallow to deep (tree left, cache right)

- **Request**: a more intuitive and complete animation — tree on the left, cache on the right, shallow to deep — following the pacing used when teaching the evaluation (several scenarios, each one deeper).
- **Three stages**: ① first visit → empty cache → compute → store; ② two routes A and B converge on the same P → the second one hits and an entire subtree is saved; ③ the first visit happened under a cutoff → what is stored is “≥800” → the second visit copies it as exact and the conclusion turns wrong.
- **Presentation**: an SVG tree on the left (node colour encodes query / compute / store / hit), a cache panel on the right (exact versus bound in different colours), and counters “computed N / copied N”.
- **Verify**: `node scripts/check_demos.mjs` passes 12 pages; every stage was stepped through by script in both languages.

### Step 31 · Section 2 rebuilt as board plus memo

- **Feedback**: section 2 (the memo) was equally unreadable — only two buttons and microsecond figures, **no position and no visible memo**.
- **Change**: the board holds the position section 1 converged on; the right-hand panel is the memo (fingerprint → score). “First visit” **runs a counter from 0 to 572 windows** and writes an entry; the second visit scans nothing.
- **Side effect**: it introduces the idea of a position **fingerprint**, which is exactly what the hash provides later.
- **Verify**: `node scripts/check_demos.mjs` passes 12 pages; the memo-hit path was checked by script (text and panel contents).

### Step 30 · Section 3 rebuilt as board plus search tree

- **Feedback**: bar charts do not show a *tree*; the user asked for a tree diagram with a board.
- **Change**: a 5×5 board on the left (four candidates A–D) and the search tree on the right (root → four branches). Each “Next step” advances one line; on a prune the **three right-hand branches turn grey and dashed with a ✂**, and the board stays on the current branch.
- **Adjustable**: the threshold β runs 0–1000. At β=600 the search prunes after A and would store 800 (wrong; truth 900); at β=950 all four expand and it stores 900 (right).
- **Verify**: `node scripts/check_demos.mjs` passes 12 pages; both languages checked by script at β=600 and 950.

### Step 29 · A page on transpositions (both languages)

- **Content**: `06-置换表.html` plus `-en`, four sections. The point is section 3 — **a pruned score is a bound, not the answer**.
- **Interactive**: drag β to 600 or 800 and the search prunes after A, so storing 800 is wrong (truth is 900); from 850 upward it stores correctly.
- **A mistake fixed while writing section 1**: my first example was “black A white B” versus “black B white A”, which **swaps the colours — not the same position at all**. The user caught it immediately. A valid example needs three plies: the same player's two moves swapped.
- **The data agrees**: depth 2 hits nothing precisely because there is only one move each, matching “three plies are needed to converge”.

### Step 28 · Transposition table (result: nearly useless under the default settings)

- **Built**: `Game.hash` as an incremental Zobrist hash (one XOR on play, one on undo); `Searcher.tt` keyed by (hash, remaining depth), storing only **unpruned, exact** values.
- **Two traps**: ① the anchor for the "store" step was wrong, so the code was never inserted and hits stayed at zero; ② only nodes with depth ≥ 1 were consulted, while **nearly all duplicates sit at leaves** — adding the leaf lookup produced the first hits.
- **Measured (depth 3, pruning on)**: 9 hits out of 886 nodes, 407 → **410 ms (slightly slower)**.
- **Measured (pruning off)**: 3447 hits, 5538 → **4136 ms (−25%)**.
- **Conclusion**: **the transposition table and alpha-beta save the same duplicated work**, so the second one has almost no marginal value. Disabled by default; revisit in step ② where iterative deepening searches deeper.
- **Tests**: 74 passing (+3: the hash restores after undo, `rebuild_hash` agrees with the incremental one, enabling the table does not change the answer).

### Step 27 · First real game: the human lost to the AI

- **Fact**: the user's first live game ended in a loss to their own program (depth 2 plus the exact endgame solver).
- **Meaning**: stages 1–5 together already beat a human who knows the game — more convincing than any unit test.
- **Why it is recorded**: the presentation needs one line saying "it beats humans", ideally with a screenshot.
- **Next**: stage 6 (speed); the plan is recorded and awaits confirmation.

### Plan · Stage 6 (speed) · awaiting confirmation

- **Goal**: see deeper in the same amount of time without giving up correctness.
- **Three items**: ① transposition table (never solve the same position twice); ② iterative deepening with a time budget (depth adapts); ③ a win-rate experiment (same openings, depth 2 versus depth 3).
- **Acceptance**: each item reports nodes, time and win rate — "it feels faster" is not evidence.
- **Out of scope**: no change to the evaluation or the candidate radius (both sit lower in the tech-debt list).
- **Starts once the user confirms.**

### Step 26 · Rechecking "does the demo position already contain a five?"

- **The user suspected** a five was already on the board. Recheck: **there is none**.
- **The easy misread**: column 4 holds **five black stones but not consecutively** (a white stone sits between them) — that is a four. Row 2 holds **four whites**.
- **My first checking script had a bug**: it lacked `if board[r][c] != p: continue`, so it counted any run of equal colours and **reported two phantom fives**.
- **Lesson**: **verification code can be wrong too.** That is why every claim here is cross-checked by a second, independently written implementation.

### Step 25 · Fixed "a five on the board, a detour in the code"

- **The user spotted it**: the first animation step tries cell 1 while an immediate five sits on the board.
- **Root cause**: `EndgameSolver.solve` returned the first move in iteration order that yields a win — **even when another move wins at once**. Result: a three-ply win instead of a one-ply win.
- **Fix**: scan the root for "placing here makes five" and play it directly (new test `test_prefers_an_immediate_five`).
- **The demo position changed too**: the old one had two one-move wins (cells 4 and 5), so no recursion to show. The new one has **no immediate five for either side**, black wins in **16 positions with 4 memo hits** over 52 steps — finally something to watch in the memo section.
- **Tests**: 71 passing.

### Step 24 · The endgame page rebuilt (no masks)

- **Feedback**: "I understand DP, but I cannot follow that animation", then "rebuild it all".
- **Diagnosis**: the page expressed state as a **mask + recursion stack + memo** — a representation written for people reading code, not for people watching a game.
- **Fix**: state became a **move strip** (`B2 → W5 → …`) so the current line is instantly visible, plus one-line verdicts in large type; steps dropped from **117 to 66**.
- **Unchanged**: the algorithm, the position and the answer (black wins, 23 positions, only cell 2 works); both languages rebuilt.
- **Lesson**: **a machine-facing representation (a bitmask) is not a human-facing one.** A teaching UI must speak the language of the game.
- **Second fix (user's catch)**: the page claimed "only five empty cells" while most of the board was blank; greying the rest then erased **colour**, which is exactly what decides whether a move makes five. Final version is a **genuinely packed 7×7** (44 real stones + 5 holes), verified independently: black wins, 19 positions, 64 steps.

### Step 23 · Exact endgame solver (endgame.py)

- **Added**: `src/gomoku_dp/endgame.py` — `EndgameSolver`, exhaustive search with memoisation, returning (verdict, best move, states visited).
- **State key**: the values on the empty cells plus whose turn. **Not "which cells are empty"** — the same set of cells can carry different colours (the trap from step 22).
- **Wired into search**: at leaves with ≤ 10 empty cells the exact value is used (±WIN_SCORE or 0); when the current position has ≤ 10 empty cells the solver's move is returned directly with `depth` = 0.
- **API**: `ai-move` now returns `ai.verdict` (1 win / 0 draw / −1 loss), null when the solver did not run.
- **Measured**: worst 12-empty case **2180 states / 18 ms**; a 20-move position takes 61 ms with or without the endgame solver (no overhead).
- **Tests**: +6, including **60 random positions cross-checked against brute force** — **70 passing**.

### Step 22 · Endgame DP page (Chinese and English)

- **Built**: `05-残局DP.html` plus `-en`, five sections, an interactive 117-step solve with the mask, the recursion stack and the memo shown side by side.
- **Position**: 7×7 with five empty cells; black wins, the only winning move is cell 3, and the proof visits **23 positions** with 3 memo hits.
- **Trap (important)**: the state key was first "which cells are empty" — **wrong**. With the same two cells filled, filling A then B versus B then A gives different colours and a different board. **The key must be the whole board.** After the fix it agrees with an independent Python solver.
- **Second trap**: a search script reported "black wins" while brute-force enumeration of all 120 orders drew every time — that script had the same key bug.
- **Verify**: `node scripts/check_demos.mjs` passes 10 pages; the page result matches the Python cross-check.

### Status · Where we stand after step 21

- **Done**: stages 1–4 (skeleton, rules, search, frontend-backend integration) plus candidate quality (fatal points always kept, ordering by killing points created, cap shrinking as the board fills).
- **Numbers**: `pytest` **64 passed**; a midgame move takes ~50 ms over ~100 nodes; pruning cut 601 nodes to 72.
- **Material**: one card, four topic pages (both languages), a bilingual log.
- **Not done**: the exact endgame DP (stage 5), transposition table and time control (stage 6), win-rate experiments (stage 7), the presentation (stage 8).
- **Next**: stage 5 — with ≤ 12 empty cells, a memoised DP returns win/draw/loss, cross-checked against brute force.

### Step 42 · Batch health check (40 games, hunting for oddities)

- **Tooling**: `scripts/sanity.py` checks, before every move, whether a winning point was skipped and whether the opponent can still make a live four afterwards, and validates on the spot whether that outcome was avoidable; `scripts/analyze_sanity.py` summarises it.
- **Result**: all 40 games finished normally (no draws, no illegal moves, no stalls), 54.7 plies on average; the opponent was allowed to make a live four **100 times**, of which **20 were avoidable at that instant** and 80 were already forced.
- **Pattern**: the first such moment lands at ply 34 on the median and only **4 plies** remain, so that is where the game is decided.
- **Conclusion**: depth 2 is systematically weak at stopping open threes, but most losses were sealed much earlier; the bottleneck is judgement, not depth.
- **Output**: `available_material/experiments/sanity-2026-12-07.md` and `sanity_depth2.json`.

### Step 44 · Rolled back the forced-win detection

- **Reason**: the new shortcut ran ahead of the "block an immediate five" check. With the opponent holding a rush four and the bot holding its own three, it played its own attack and lost on the spot.
- **Action**: `git revert` of `6aab76f` (the feature) and `b8d6d30` (the guard), returning to the stable 81-test version; `threats.py` is gone.
- **Addendum kept**: `notes/补记-2026-12-07.md` was restored and rewritten as "rolled back", explaining how to do it properly next time (candidate ordering or threat search, not a shortcut in `choose`).
- **Lesson**: a shortcut must yield to the most urgent obligation, and **a new feature must be removable**, not only fixable forward.

### Step 45 · Diagnosed the "diagonal jump three is invisible" report

- **Report** (from the Mac playtest): diagonal jump threes and open threes are ignored.
- **Reproduced**: with a diagonal `●●○●`, `●●●` or `●●○○●` whose left end is blocked, the depth-3 engine plays elsewhere (e.g. (11,11)).
- **Cause**: extending a closed three only creates a **rush four** with a single winning point, which can be blocked, so the "am I about to lose" test never fires. **The engine has no notion of tempo or forcing moves.**
- **What is really missing**: threat-space search (VCF: continuous fours; VCT: fours and open threes). Its branching is tiny, so it can go very deep, which is exactly what these jump threats need.
- **Recorded** as item 6 in `docs/tech-debt.md`, right after the threaded server.
- **No code tonight**: the previous shortcut caused a regression; tomorrow it gets a proper VCF.

### Step 47 · Depth 4 versus depth 5, on the board

- **Question**: the server was moved from 4 plies to 5 (about ten seconds a move); did that make it stronger?
- **Method**: `scripts/match.py --openings 3 --depth-a 4 --depth-b 5 --time-b 0`. Three fixed openings played with each colour, six games; both sides at a fixed depth, sharing the same evaluation, candidates and endgame solver.
- **Result**: **A (depth 4) 3 wins, B (depth 5) 3 wins, no draws**. 31.3 plies and 212 seconds in total.
- **By colour**: A as black 2-1; A as white 1-2. **Black won 4 of 6**, so the first-move advantage is still there.
- **Per-move cost**: at ten stones, depth 4 takes 2.3 s and depth 5 takes 10.0 s; at twenty stones 1.1 s versus 10.3 s; at thirty stones 0.3 s versus 0.4 s, because the endgame solver takes over.
- **Conclusion**: **six games is far too small**; the honest reading is "no advantage visible for depth 5", consistent with the earlier 12:8 result. Fifty games would be needed to claim anything.
- **Data**: `available_material/experiments/match_depth4_vs_5.json`.
- **Cost warning**: depth 5 is four to ten times slower per move, and no strength gain has been demonstrated.

### Step 48 · v1 fixed at four plies, plus the course paper

- **v1 depth settled**: `AI_TIME_MS = 5000`, `AI_MAX_DEPTH = 4`. Two match experiments (12:8 at depths 2 vs 3, 3:3 at 4 vs 5) found no gain from depth, while depth 5 costs about ten seconds a move.
- **Paper**: `docs/paper/main.tex` (Chinese, ctexart with xelatex, 11 pages) and the compiled `main.pdf`.
  - Sections: introduction, related work, system design, experiments, discussion, limitations and future work, conclusion, appendix
  - **Four figures**: layered architecture, a sampled position, per-move cost on a log axis, and a three-branch evidence tree
  - **Seven tables**: window weights, shape scores, fuse rules, transposition table, depth 2 vs 3, depth 4 vs 5, and the 40-game audit
  - Every number comes from this repository's own runs.
- **Figure sources**: `fig/board.pdf` from matplotlib; the rest drawn with TikZ/pgfplots.

## 2026-12-07 · V1 complete

### Milestone · V1 wrap-up

- **Playable**: choose your side (black or white), the AI answers in about 0.45 s, the endgame is exact at ≤ 10 cells, **79 tests pass**.
- **Engineering**: separate front and back ends, an explicit API contract, a no-cache front-end server, and `launch.cmd` that clears the ports and starts everything.
- **Material**: seven interactive topic pages (both languages), a twenty-game experiment with raw data, one slide-ready page, five technical-debt entries.
- **Known gaps**: candidates look only one cell around stones, the time limit is soft (400 ms can become 489 ms), and the evaluation barely separates an open three from a closed one.
- **V2 backlog**: pattern-table A/B, a threaded server for the live presentation, and the presentation script plus Q&A.

## 2026-12-07 · Material library and teaching

### Step 21 · Candidate ordering by counting killing points

- **Problem**: ordering was "nearest the centre", so a corner blocking point could be cut by the quota; ordering by pattern names (open three, four-three, double three) falls into symbolism — the difference between four-three and double-three is *tempo*, which no static table can express.
- **Fix**: new `created_wins(board,row,col,player)` — no pattern names, just "how many winning points does this move create": five → 2; four with both ends open → 2; four with one end → 1.
- **Ordering key is now a triple**: `(killing points created, threat score, distance to the last move)`. The first two are more fundamental than pattern names; the third replaces "nearest the centre".
- **Tests**: +4 (open four scores 2, rush four 1, five 2, engine prefers making an open four) — **64 passed**.
- **Effect**: a 20-move position 113 nodes / 52 ms; the top candidates now show the killing-point tier.
- **Still open**: `find_fatal` scans the whole board (0.36 ms per call); locality ("a fatal point is within 4 cells of the last move") would cut it to ~32 cells, a 7× win.
- **Follow-up**: `created_wins` was full of magic numbers (5/4/2); replaced with `WIN_LEN`, `RUN_NEEDING_ONE`, `UNBLOCKABLE` and split out `_is_empty` / `_open_ends`. A test now pins "open four = 2, rush four = 1".

### Discussion · candidate = a·f(step) + b·g(numb) + c ? (raised by the user)

- **Idea**: write the cap as the sum of a move-count term and a position-character term.
- **Problems**: ① **double counting** — the threat-line count itself grows with the stone count (17 lines by move 60), so it correlates strongly with moves and the two terms measure the same thing twice; ② a linear sum has **no natural bounds**, so it needs an extra clamp; ③ three coupled constants triple the cost of tuning.
- **Suggested form — multiplicative**: `candidate = clamp(round(base(step) × k(character)), 6, 40)`, with `base = 24 − 0.1×moves` and `k` = 1.6 (quiet) / 1.0 (normal) / 0.7 (sharp).
- **Why**: a product is self-bounding, each factor keeps a clear meaning, and only one `k` needs tuning; "widen when quiet, narrow when sharp (spend the budget on depth instead)" is also the right chess sense.
- **How to ship it**: three **discrete** levels of k rather than a continuous function; measure `numb` as the threat-line count with thresholds 0–1 quiet, 2–5 normal, ≥6 sharp.

### Discussion · Tuning the search budget by "staleness"? (raised by the user)

- **Idea**: define `numb = (my threat + opponent threat) / moves / constant`, and raise depth and candidate count when staleness is high.
- **Measurement says the direction is inverted**: `threat sum / moves` is high in **sharp** positions (406 after 60 random moves) and low in **quiet** ones (11.5 after 4 moves). It measures sharpness, not staleness.
- **Second problem**: dividing by the move count blows up early (meaningless at move 1) and mixes units — a score over a count.
- **What the game actually calls for**: sharp → deeper search (see the forcing sequence through); stalemate → **wider radius** (the decisive move is often a distant one that opens a new front), not deeper.
- **Cheaper metric**: `threat lines = the number of three-stone and four-stone windows for both sides` (one pass over the 572 windows, ~1 ms), far more stable than a score ratio.
- **Pending**: whether to implement "sharp → depth 3 / quiet → radius 2 + cap 32". Depth 3 measured at ~500 ms, so a time budget is mandatory.

### Step 20 · Candidate cap tightens as the board fills (option A)

- **What was built**: `candidate_limit(board)`, a **deterministic** cap from empty-cell count: 225 empty → 24 candidates, falling linearly to 60 empty → 8.
- **Why not random**: a random cap makes the same position yield different moves, killing both the differential test and bug reproduction, and it jitters the response time.
- **Measured before changing**: over 8 random games the candidate count goes **29 (opening) → 145 (midgame)** — it *grows* with the move count, so tightening discards a larger share late.
- **Effect**: a 40-move position, flat 24 → schedule 20, nodes **492 → 127**, time **178 → 44 ms** (4×); the chosen move changed (5,5 → 7,5).
- **Risk**: less precision late. Stage 6 must check win rate; if it drops, raise the floor from 8 to 12–16.
- **Notation note**: the user first wrote `depth = w(A − B·step)`; what was meant is the **candidate cap** shrinking with move count — i.e. `cap = w(24 − 0.1×moves)`, `w` = round and clamp to [8, 24]. Move 0 → 24, move 80 → 16, move 165 → 8.

### Discussion · Should the candidate parameters be randomised? (raised by the user)

- **Idea**: let `CANDIDATE_RADIUS` / `MAX_CANDIDATES` take random values in a range, tightening as the move count grows.
- **Assessment**: the *adaptive* instinct is right; *random* is the wrong mechanism.
- **Randomising breaks three things**: ① the differential test — pruned and unpruned search must agree, which is impossible with different candidate sets; ② reproducibility — the same position gives a different move on a second click, so bugs cannot be reproduced; ③ latency jitter — 20 ms one move, 400 ms the next.
- **Three better substitutes**: ① a **deterministic schedule** (cap tightens with move count, still reproducible); ② **random tie-breaking** (pick randomly among equal-scoring moves — variety without losing strength); ③ **difficulty levels** (depth 1/2/3 with cap 12/24/40).
- **Pending**: implement whichever the user picks.

### Discussion · What "heuristic" actually means

- **Definition**: a **cheap but imperfect proxy** standing in for an **expensive but true answer**. No optimality guarantee — only "something good enough, fast enough".
- **Heuristics in this project**: ① the evaluation function (window score instead of win rate); ② candidate pruning (one cell around stones — **it can miss moves**); ③ move ordering (nearest the centre first, affects speed only).
- **Exact parts**: alpha-beta (**provably** equivalent to plain minimax), the endgame DP (exhaustive to true values), the rule checks.
- **Quick test**: can you run a differential test? If there is a unique right answer to compare against, it is exact; if you can only say "this looks better", it is a heuristic.
- **Link to OR**: the same split as exact algorithms (simplex, branch and bound) versus heuristics (greedy, local search, simulated annealing).
- **The project's story**: heuristics on the full board for playability, exact DP in the endgame for correctness, **and experiments to measure the gap**.

### Step 19 · Fixing a blank page, adding a smoke check

- **Symptom**: the new pruning page opened with **the left half completely blank**; the narration and α/β on the right worked.
- **Cause**: while removing duplicated code I deleted `render(st)` from `show()` along with it — nothing threw, the tree was simply never drawn.
- **Fix**: restored the call in both language versions.
- **New guard**: `scripts/check_demos.mjs` runs every demo's script under a stub DOM and prints how many elements each page builds. All 8 pages pass; page 04 builds 25 elements (12 edges + 13 nodes) plus ✂ marks when pruning.
- **Lesson**: **no test framework watches these pages, and "no exception" is not "something was drawn"**. Only running the script and counting elements catches this class of silent failure.

### Step 18 · A dedicated alpha-beta page (zh + en)

- **Request**: "write an html that explains pruning in detail", with an `-en` edition.
- **Content**: eight sections — job analogy, formalism of α/β, an interactive 16-step demo, the **ordering experiment**, the three lines of code, measured numbers, three misconceptions, two questions.
- **Key number**: same tree, **good order evaluates 5 of 9 leaves, bad order 7, both answer 4** — pruning effectiveness depends entirely on which branch you try first.
- **Output**: `html/04-α-β剪枝.html` plus `-en`, linked both ways; code comments stay Chinese.
- **Trap**: leaf values were appended a second time outside `render()`, drawing them twice; fixed by drawing everything inside `render()`.

### Step 17 · Demo 02 fixed: generated candidates, new scoring

- **Problem**: black's replies in demo 02 were **hard-coded** and contained no blocking point, so the demo could not block even when it should; the scoring was still the old weights. The demo and the real code disagreed.
- **Fix**: ① switch to `THREAT_SCORE` (0/1/10/200/20000/1e6); ② add `nearby()` generating four candidates one cell around existing stones, nearest the centre first — the same rule as `candidates()` in `search.py`; ③ tree coordinates computed from indices instead of a static table.
- **Result**: 21 events, **3 prunes**, final pick (7,7) worth **165**; against a non-blocking white move black's first reply is (7,7) making five, pruned at once.
- **Traps**: ① batch edits by line number shift when an earlier insert lands (one `WINDOW_SCORE` was missed); ② regenerating the English page copied the language link from the Chinese page, producing a link pointing at itself.
- **Synced**: the README numbers 248 / 299 / 200 became **599 / 165 / 532 / 596**.

### Discussion · Position decides how many windows a stone joins

- **The user's correction**: "a stone joins 20 windows" is sloppy — that only holds well away from the edges.
- **Measured**: centre (7,7) 20; (4,4) 20; (3,3) 15; (1,1) 6; edge midpoint (0,7) 8; **corner (0,0) only 3**.
- **Why**: diagonals are cut off by the corner, and **a direction whose line is shorter than 5 does not participate at all** — at the corner the other diagonal is one cell long and contributes nothing.
- **Formula**: on a line of length n, cell i belongs to `min(i, n−5) − max(0, i−4) + 1` windows.
- **Correction**: an earlier offhand claim of "4 windows at the corner" was wrong; it is 3.
- **Teaching point**: playing the centre is not mystique, it is arithmetic — **20 versus 3**.

### Step 16 · English editions across the repo

- **What was built**: `-en` editions of the README, the material index, the principle card, this log, and all three HTML demos. Code comments stay Chinese, as agreed.
- **Method**: the HTML pages were not rewritten; only the visible strings were replaced, so the two versions stay diffable and one edit cannot silently drift.
- **Verified**: `node --check` passes on all three English pages; `buildDemo()` in 02 still returns 20 events, picks (7,7), score 200; a scan for leftover Chinese reports **0 lines** outside comments.
- **Trap**: replacements must match **whole strings**. Short words like `分` or `暂停` would corrupt unrelated sentences if replaced alone.

### Step 15 · Rebuilding the evaluation page as a lesson

- **Feedback**: the previous version was a tool, not a lesson — no easy-to-hard path, no exercise.
- **Change**: rules and the scoring table at the top; body ordered empty board → one stone → two stones → open three → closed three → jump four; a final "L-shaped three" exercise.
- **Numbers (identical to Python)**: empty 0; one stone 20 (20 windows); two stones 72; open three 667 (3×200+2×10+47×1); closed three 256 (1×200+…); jump four 20 683.
- **Exercise design**: L-shaped three at (7,7)(7,8)(8,7) = **156**, because it has **zero three-stone windows** (12 two-stone, 36 one-stone). Same three stones, four times less than an open three.
- **Teaching point**: the score depends on "can these stones line up", not on "how many stones".

### Step 14 · Evaluation walkthrough page

- **Context**: the user said the confusing part is the evaluation, not the search.
- **What was built**: `html/03-估值算法.html`, ten preset positions stepping through "enumerate 572 → look up → accumulate", with a per-count breakdown and a comparison table.
- **Conclusion**: splitting one number into "how much each of the 84 windows contributes" removes the mystery.
- **Numbers** (page verified against Python): one stone 20 windows / 20 points; open three 52 / 667; closed three 48 / 256; jump three 478; jump four 20 683; open four 40 482; five 1 040 497.
- **Teaching point**: **same shape, one end blocked → effective windows 52 → 48, score 667 → 256**. The difference is not "value per stone" but "how many windows can still grow".

### Step 13 · Evaluation rework: threat weights

- **Trigger**: the user pointed out that `●●○●` (broken three), `●●●○●` and `●●○●●` (broken fours) are all deadly, and "contiguous runs" scoring cannot see any of them.
- **Tried a pattern table** (`011110` style strings): semantically right but **slow** (743 µs) and the same stones matched several patterns, falsely triggering the "four-three combo" bonus (a jump four scored 61 000).
- **Settled on**: back to 5-cell windows, but with threat weights — `0 / 1 / 10 / 200 / 20000 / 1000000`. **A four-stone window is worth 20 000**, so jump threes and jump fours are covered naturally.
- **Numbers**: evaluation **366 µs**; depth-2 search 16 ms / 55 nodes; open three 667, closed three 256, jump four 20k, open four 40k, five 1.04M.
- **Behaviour verified**: open three → black blocks; jump three `●●○●` → black blocks (7,7). Both have tests.
- **Still open** (stage 6): open vs closed three only 2.6×; **double three, four-three, double four** not weighted as combinations; overlines not judged separately.

#### Appendix: deadly patterns (proposed by the user, extended here)

| Shape | Name | Threat |
|---|---|---|
| `●●●●●` | five | already won |
| `○●●●●○` | open four | both ends make five; cannot be blocked |
| `×●●●●○` | rush four | five in one move; must block that end |
| `●●●○●` / `●●○●●` | jump four | same, with one gap |
| `○●●●○` | open three | if ignored, becomes an open four |
| `●●○●` / `●○●●` | broken three | if ignored, becomes a four |
| two open threes | double three | only one can be blocked → usually lost |
| open three + rush four | four-three | two threats, cannot answer both |
| two rush fours | double four | same |

### Step 12 · Pattern evaluation (version B)

- **Trigger**: watching the demo, the user said "an open three that is not blocked is death — nobody plays like that"; window scoring really cannot tell an open three from a closed one.
- **What was built**: `pattern_score_for()` walked contiguous runs in four directions and scored by length plus open ends: open four 100 000 / rush four 10 000 / open three 1 000 / closed three 100 / open two 100. Search switched to it.
- **Conclusion**: **same length, "both ends open" is worth ten times "one end open"** — that single rule buys the "answer the threat" behaviour.
- **Numbers**: evaluation 349 µs → 61 µs (**5.7× faster and stronger**); depth-2 search 231 ms → **7 ms / 106 nodes**; against an open three the engine now blocks (7,8).
- **Trap (still open)**: in `02-棋盘搜索演示.html` black's candidate list was hard-coded and **did not include the blocking points**, so it could not block even if it wanted to — a demo-script problem, not an evaluation problem.

### Discussion · "Why is (7,7) the best move? Show me the arithmetic" (asked by the user)

- **Question**: four candidates and one number on screen, with no way to see where the number came from.
- **Answer in three layers**:
  ① **Leaf**: after white blocks (7,7), white scores 366 = three "3-stone windows" × 200 + 66 of small stuff; black drops from **1161 to 50** (the 4-stone window `(7,3)(7,4)(7,5)(7,6)(7,7)` is void the moment a white stone enters it).
  ② **Opponent layer**: black's three replies leave white 248 / 299 / **200**; black takes the minimum → the move is worth 200.
  ③ **Our layer**: of white's four candidates, the other three lose to black's (7,7) making five → **−1 000 000**. Take the maximum → play (7,7).
- **The most valuable line**: search earns its keep almost entirely by **avoiding −∞**; 200 vs 248 is meaningless, the evaluation cannot tell them apart.
- **Note to future self**: in the talk, **work one number out live**, otherwise the audience stalls on "why is that the best".

### Step 11 · Search demo on a real board

- **What was built**: `html/02-棋盘搜索演示.html` — board / search tree / evaluation detail / narration on one screen, 20 steps for one depth-2 search.
- **Conclusion**: an abstract tree cannot explain "where the score comes from"; **the board, the stone, and the window highlight must be side by side** before an audience believes the number.
- **Numbers**: a rush-four position (left end blocked) with four white candidates; only **6 leaves** evaluated and **3 prunes**; blocking scores 200, not blocking −∞.
- **Traps**: ① when counting "remaining candidates" during a prune, exclude **occupied points**, otherwise the count is one too high; ② the prune narration must use the `minVal` of that moment, otherwise the page prints `undefined`.

### Step 10 · Material library + alpha-beta animation

- **What was built**: `available_material/{html,cards,notes}`; a single-file HTML animating alpha-beta in 12 steps; moved the card and this log into the library.
- **Conclusion**: **teaching material must be ready to walk on stage** — a number, a comparison, or a figure; if it has none, it does not go in.
- **Numbers**: 8 leaves, only 5 evaluated; autoplay 1.5 s per step ≈ 18 s, one demo slot.
- **TODO**: the plan mentions `docs/learning/` and `docs/presentation/`, but material now lives in `available_material/` — **paths out of sync, to be reconciled**.

### Discussion · "An unblocked open four is already a loss" (raised by the user)

- **The user's point**: when the bot decides, black has already moved; an open four that is not blocked is as dead as five in a row.
- **Conclusion**: correct. An open four is a double threat; white can block only one end. **The exception is white having a move that makes five first.**
- **Output**: this, together with double three, four-three, broken three, and open/closed confusion, went into the README section on the evaluation's blind spots.

### Discussion · Is backtracking the skeleton of the search

- **Conclusion**: yes, but only the skeleton. Three layers stack:
  **backtracking** (try → recurse → undo) + **negamax** (the opponent optimises too, so negate) + **alpha-beta** (branch-and-bound style pruning).
- **Stage line**: backtracking guarantees "no misses", alpha-beta guarantees "not slow", negamax guarantees "correct".
- **Extension**: the stage-5 endgame DP is the same skeleton plus memoisation. **Backtracking → search → DP are one line.**

### Discussion · Alpha-beta did not land → change the analogy

- **Problem**: the first explanation mixed recursion and pruning; the listener fell behind.
- **Fix**: teach recursion alone first (with a printed call trace), then explain alpha-beta with a job-hunting analogy — a standing offer of 8000 (alpha), a company that says "we cap at 5000" (beta), **so you stop interviewing**.
- **Output**: `html/01-搜索树动画.html`, 12 visible steps.

---

## 2026-12-07 · Coding (steps 1–9)

### Step 9 · Search: negamax + alpha-beta　`81f52ce`

- **What was built**: candidates (one cell around existing stones, at most 24) → negamax recursion → alpha-beta pruning; the AI endpoint switched from random to search.
- **Conclusion**: search = **backtracking (skeleton) + negamax (scoring) + branch and bound (pruning)**, three layers.
- **Numbers**: depth 2, unpruned 601 nodes / 231 ms; pruned 72 nodes / 20 ms. **Identical score (1073).**
- **Trap**: search must be able to undo, so `Game.undo()` came first; history has to carry `previous_status`, otherwise undoing a winning move leaves the game stuck as finished.

### Step 8 · Evaluation: 5-cell windows　`c08bd9b`

- **What was built**: split the board into **572 windows of length 5**, score each by how many of my stones it holds.
- **Conclusion**: the weights `0/1/10/100/1000/100000` are **hand-set feel**; a four is worth ten times a three because it is one move from winning.
- **Numbers**: one evaluation **375 µs** (two passes, 1144 windows); one stone 20 (it sits in 20 windows); three in a row 367; open four 2282; five 102 297.
- **Trap**: this evaluation **cannot tell an open three from a closed one** and does not know whose turn it is — recorded as a README TODO.

### Step 7 · Win detection: naive first, fast second　`9334838` → `30c9a1d`

- **What was built**: the naive full-board scan first (4 directions × 225 cells), then the local check around the placed stone, with the naive version as the oracle.
- **Conclusion**: **a new five must pass through the stone just played**, so checking locally is enough (a mathematical argument, not laziness).
- **Numbers**: naive **23.5 µs**, fast **1.1 µs**, measured **20.8×**; comparison counts suggest 140×.
- **Trap**: theory says 140×, measurement says 21× — the scan skips empty cells with one comparison, and the constant factor shrinks the gap. **Measure.**

### Step 6 · The computer replies, and a refresh no longer loses stones　`12b44e7`

- **What was built**: `GET /games/{id}` so the page fetches state on load; `POST /ai-move` so the engine plays. Back then the AI was **a random empty cell**.
- **Conclusion**: **state exists once, on the server**. The lost stones after refresh happened because the frontend believed it owned the game.
- **Trap**: the frontend's `await` order was wrong and the engine could move before the player's move finished.

### Step 5 · First real integration　`e989158` → `8f65eda`

- **What was built**: the backend validates moves (out of range / occupied / wrong type); the frontend sends a real `fetch` and redraws whatever board the backend returns.
- **Conclusion**: **the frontend no longer keeps a game state**, it only renders.
- **Trap**: CORS. 5173 and 8000 are different origins, and a JSON POST triggers an `OPTIONS` preflight; without an answer the browser cuts it off.

### Step 4 · Mapping a click to coordinates　`b942747`

- **What was built**: pixels → row/col in `geom.js` (a pure function, 7 JS tests), a preview stone on click, and the first API contract.
- **Conclusion**: **two coordinate systems** (screen pixels vs board coordinates) may convert in exactly one place, and tests must pin it down.
- **Trap**: the canvas can be scaled by CSS, so the event coordinates must be multiplied by `canvas.width / rect.width`.

### Step 3 · Empty board　`6036269`

- **What was built**: `index.html` / `style.css` / `board.js`, a 15×15 empty board on port 5173.
- **Conclusion**: structure / style / behaviour in three files; the canvas size is computed from constants, never written twice.
- **Trap**: the browser cached the old JS and kept showing white. Added `?v=N` and an on-page error reporter.

### Steps 1–2 · Backend heartbeat + test skeleton　`406e7df`

- **What was built**: a 55-line stdlib backend answering `/health`, plus `pyproject.toml` configured for pytest.
- **Conclusion**: **separate what can be computed from what needs a network** (`route()` is pure), so tests finish in 0.02 s.
- **Trap**: `python src/gomoku_dp/server.py` and `python -m ...` resolve imports differently; added a compatibility shim.

---

## 2026-12-06 · Planning

### Plan v0.3 signed off　`af485f5` → `3704ff5`

- **What was built**: read v0.2 (a six-week team plan), rewrote it as a one-person plan, in Chinese and English, then rebalanced towards algorithms.
- **Conclusion**: the frontend dropped from "a full application" to "**just enough of a visual layer**"; the three saved days went to experiments (stage 7).
- **Numbers**: algorithms and experiments 80% / frontend and integration 20%; 9.5 weeks; 8 stages.
- **Quotable** (from the plan): **cutting a feature costs you a piece; cutting validation costs you the knowledge of whether the rest is crooked.**

### Six rounds of reading the plan

- Round 1: what is delivered, why the engine splits in two regimes
- Round 2: frontend/backend split, ports, contract
- Round 3: why the eight stages are ordered that way (dependencies)
- Round 4: the L1–L5 separation skills
- Round 5: the six-field task card, and the working rhythm
- Round 6: what to cut, the default assumptions, the glossary

---

## Material pool (ready for slides or Q&A)

### 1. Numbers you can quote

| Number | Where it goes |
|---|---|
| 3²²⁵ ≈ 10¹⁰⁷ positions; the observable universe has ~10⁸⁰ atoms | why full-board DP is infeasible (opening) |
| 572 windows | how evaluation works |
| 23.5 µs → 1.1 µs (20.8×) | optimisation needs measurement |
| 601 nodes / 231 ms → 72 nodes / 20 ms | the value of alpha-beta |
| 46 tests | how correctness is guaranteed |

### 2. Lines worth quoting

- Cutting a feature costs you a piece; **cutting validation costs you the knowledge of whether the rest is crooked**.
- **The evaluation function is intuition; search exists to correct it.**
- **Get it right first, then get it fast** — optimisation without tests is gambling.
- **The dumb version is not a failure; it is the best testing tool you have.**
- Every optimisation needs **accounting**: pruning 90% of the candidates means admitting you might miss a move.

### 3. Traps we actually hit (ready answers for "what was hard?")

1. Windows PowerShell execution policy blocked an unsigned script → switched to `.cmd`
2. An old process held the port, so the new code never ran (returned 501) → `netstat` to find the PID, then kill it
3. The browser's CORS preflight went unanswered → backend learned `OPTIONS`
4. The server root was already `web/`, so `/web/index.html` 404'd
5. Refreshing lost stones → state was not on the server
6. The browser cached old JS → `?v=N`

### 4. Before/after tables

| Comparison | Data |
|---|---|
| full scan vs local check | 4500 comparisons → 32; measured 20.8× |
| unpruned vs alpha-beta | 601 nodes → 72; 231 ms → 20 ms; identical answer |
| approximate search vs exact endgame | to be produced in stage 5 |

### 5. Predicted questions (audience and examiner)

| Question | 30-second answer |
|---|---|
| **Why is this move the best? How is the score computed?** | Three layers: leaves score by 5-cell windows → opponent layer takes the minimum → our layer takes the maximum. Working through the 1161→50 step live is the most convincing. |
| The evaluation is crude — does it work? | No, which is why there is search, and why the endgame is solved exactly. Evaluation is intuition; search corrects it. |
| Can pruning cut away the right answer? | No. `alpha ≥ beta` is a **provable** condition, and a differential test requires the pruned and unpruned versions to agree. |
| Why not solve the whole board? | 3²²⁵ ≈ 10¹⁰⁷ positions; the universe has 10⁸⁰ atoms. It cannot be done, hence the two regimes. |
| Why no Renju, no AlphaZero? | The scope is written into the plan: first prove that "exact endgame + approximate search + experiments" holds together. |
