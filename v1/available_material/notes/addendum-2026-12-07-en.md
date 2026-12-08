# Addendum · changes that were not explained in detail (2026-12-07, night)

> A **standalone log** for work that was done but not walked through.
> For details see `开发日志-en.md`; for each item the files are listed.

---

## 1. Earlier changes

| Change | One line | Files |
|---|---|---|
| **Side choice** | the front end lets you pick black or white; as white the computer opens; clicks outside your turn are rejected | `web/index.html`, `web/board.js`, `server.py` |
| **Server-side turn check** | `POST /moves` carries `player` and answers `not_your_turn` on a mismatch | `server.py` |
| **No-cache front end** | a server that sends `no-store`, so edits show up on the next refresh | `scripts/serve_web.py`, `launch.cmd` |
| **Launchers** | `launch.cmd` for Windows (kills stale ports), `launch.sh` for macOS/Linux | repository root |
| **English filenames** | every `-en.html` renamed to an English filename, links updated | `available_material/html/` |
| **V1 tag** | `v1.0` marks the snapshot on GitHub | git tag |
| **Batch health check** | 40 games with automatic anomaly detection | `scripts/sanity.py` |

---

## 2. The two core pieces from tonight

### (1) Fixed "a live four is invisible"

**Symptom**: the opponent holds an open three and the bot plays elsewhere.

**Cause**: the leaf score summed both sides' threats **without knowing whose turn it is**; with two live fours it compared window counts and believed it was fine.

**Fix**: `evaluate_with_fours` counts each side's four-windows in one pass.

```python
if my_fours >= 1:   return WIN_SCORE     # I make five next
if opp_fours >= 2:  return -WIN_SCORE    # their live four cannot be blocked
```

### (2) Forced-win recognition (rolled back)

**Why**: depth 2 sees two plies, while a double three only pays off on the third.

**How**: count threats instead of searching. For each candidate, assume the stone is placed, then count:

```
W = winning points now        (one move makes five)
L = live-four makers now      (one move creates two winning points)

W >= 2            -> double four / live four
W >= 1 and L >= 1 -> four-three
L >= 2, different directions -> double three
```

**Trap**: the first version counted the two ends of a single open three as two threats. Fixed by recording the **direction** of each live four and requiring two distinct directions.

**Cost**: about 1–3 ms, computed once at the root.

**Why it was rolled back**: it ran before the check for an immediate five, so with the opponent holding a rush four the bot started its own open four and lost on the spot. A guard was added, but the episode shows how easily such a shortcut fights with the search's own priorities — it is reverted until it can be done properly.

**How to do it next time**: feed these threats into the search as candidate priorities, or build a proper threat search (VCF/VCT), instead of short-circuiting `choose`.

---

## 3. What to study tomorrow

1. **Why it was rolled back** — see `git show 6aab76f`; and where such logic belongs (candidate ordering, threat search, or evaluation) rather than as a shortcut in `choose`.
2. **Threat-space search (VCF / VCT)** — why chasing forcing moves beats a plain depth-4 search.
3. **Experiment design** — why both colours matter (first-move advantage is 18/20) and why 20 games cannot claim significance.
4. **Threading** — which line changes and why a lock is still needed.

Start with:

```powershell
git push
python -m pytest -q     # expect 84 passed
```
