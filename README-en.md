# Gomoku DP

> 中文版：[README.md](README.md)

Course project: a Gomoku AI plus exact endgame dynamic programming.

## Goals

- **Full-board AI**: depth-limited minimax / alpha-beta, described precisely as finite-horizon approximate DP.
- **Exact endgame**: with few empty cells left, memoised backward induction returns win / loss / draw.
- **Comparative experiments**: quantify where approximate search and exact DP disagree, the horizon effect, and the depth / time / strength trade-off.

## Layout

```text
gomoku-dp/
├─ docs/              design, experiment records, report material
├─ src/               engine, search, evaluation, UI
├─ tests/             rules, search, JS geometry tests
├─ available_material/  teaching and presentation material
├─ web/               frontend (no build step)
├─ .editorconfig
├─ .gitattributes
├─ .gitignore
└─ README.md
```

## Technical route

1. 15×15 freestyle Gomoku, no Renju restrictions.
2. Negamax + alpha-beta; iterative deepening and a transposition table come later.
3. Candidate generation + pattern evaluation (five, open four, rush four, open three, closed three).
4. Switch to an exact WDL solver when at most 12 empty cells remain.
5. Fixed test set and benchmark positions; record nodes, time, win rate and disagreement cases.

## Evaluation function: current state

Search uses `evaluate_patterns()`: 5-cell windows with **threat weights** `0 / 1 / 10 / 200 / 20000 / 1000000`.
The key is that **a four-stone window is worth 20000** (one move from five), which makes jump threes and jump fours fall out naturally.

**Already handled:**

- Rush four / jump four (`●●●○●`, `●●○●●`) count as "five in one move" threats, scored around 20k
- Open four (both ends empty) is about 40k, twice a rush four
- **Verified behaviour**: against an open three or a jump three the engine blocks (two tests in `tests/test_search.py`)

**Still open:**

- **Open three vs closed three differ only 2.6×** (a real pattern table reaches 10×)
- **No combination weighting**: double three, four-three, double four are just two threats added together
- **Overlines** (six or more) are not judged separately

Stage 6 will build a real pattern table (`011110` string matching plus combinations) and will **prove it stronger with win rates**, not with "it looks smarter".

## Documents

The only current plan is **v0.3**, in Chinese and English, three formats each:

| | Markdown (edit this) | PDF (for humans) | LaTeX source |
|---|---|---|---|
| 中文 | [Plan.md](docs/Plan.md) | [Plan.pdf](docs/Plan.pdf) | [Plan.tex](docs/Plan.tex) |
| English | [Plan-en.md](docs/Plan-en.md) | [Plan-en.pdf](docs/Plan-en.pdf) | [Plan-en.tex](docs/Plan-en.tex) |

Rebuild the PDFs (two passes, otherwise cross-references stay stale):

```powershell
xelatex docs/Plan.tex;    xelatex docs/Plan.tex
xelatex docs/Plan-en.tex; xelatex docs/Plan-en.tex
```

The old v0.2 set was removed; the history is preserved at tag `v0.2-plan`.

Presentation material lives in its own library: [available_material/](available_material/README-en.md)

- [Development log](available_material/notes/开发日志-en.md) — one short entry per step, with numbers, traps and quotable lines
- [Alpha-beta animation](available_material/html/01-搜索树动画.html) — double-click, 12 steps
- [Principle cards](available_material/cards/01-胜负判定-en.md)

## Report format for every step

Each small step is reported in five parts:

1. **What was done** — one sentence
2. **What changed** — files and line counts, added / modified / deleted listed separately
3. **Where to look** — file and line numbers, plus the question to ask while reading
4. **What you learn** — three to five points you can repeat out loud
5. **Update the log** — append one entry to [available_material/notes/开发日志-en.md](available_material/notes/开发日志-en.md)

The acceptance criterion is always a command you can run, never an adjective.

## Running

**Easiest: double-click [`启动.cmd`](启动.cmd) in the project root.** It opens two windows (backend on 8000, frontend on 5173) and starts the browser. Closing those two windows stops everything.

To run manually, use two terminals and two ports. **The two sides are independent**; either one can run alone.

**Terminal 1 · frontend (5173)**

```powershell
python -m http.server 5173 --directory web --bind 127.0.0.1
```

Open <http://127.0.0.1:5173> → an empty 15×15 board.

**Terminal 2 · backend (8000)**

```powershell
python src\gomoku_dp\server.py
```

Open <http://127.0.0.1:8000/health> → `{"ok": true, ...}`.

**Tests**

```powershell
python -m pytest -q        # backend: rules and API
node --test tests/js       # frontend: pure functions such as coordinate mapping
node scripts/check_demos.mjs   # demos: run each page under a stub DOM, catch blank screens
```

API contract (single source of truth): [docs/api/openapi.yaml](docs/api/openapi.yaml)

## Development

Stack: Python backend + plain web frontend (no Node, no bundler).

## Git

- Main branch: `main`
- Commit messages follow Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`
- Every commit message carries one line with the verification command and its result

## Status

Stage 1 (scaffolding) in progress: backend health check ✅, empty board ✅. Next: API contract plus click-to-place.
