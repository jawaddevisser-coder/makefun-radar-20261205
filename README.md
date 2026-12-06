# Undervisited Radar — Drift-Gated Generative Forecaster

[![Competition](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/jawaddevisser-coder/makefun-radar-20261205/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/jawaddevisser-coder/makefun-radar-20261205/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the [Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
competition ($500): a program that reads one snapshot of Roblox game records
and ranks the under-25,000-visit games most likely to pass 100,000 visits
within the next 30 days.

## How it works

A generative projector, not a fitted classifier — see [ANALYSIS.md](ANALYSIS.md)
for the competitor analysis and LOSO validation.

1. **Spike-winsorize** each game's 14 daily counts at 2× the median nonzero day
   (kills one-day-spike traps).
2. **Robust growth slope**: Theil–Sen on log daily counts, shrunk by how many
   nonzero days support it; launch slopes (≤4 days of history) are capped at
   0.10/day, because a 4-point slope is mostly noise.
3. **30-day projection**: recent level (median of last 5 days) grown at the
   shrunk slope for D = 12 + 12·(staying power) days, then a 0.95/day tail
   decay. Staying power comes from favorites share and session length.
   Score = log(projected 30-day visits / visits still needed to reach 100k).
4. **Week-regime gate**: the platform drift (median last-7/first-7 ratio of
   the established, ineligible games) classifies the week — none, quiet,
   normal, or viral — and sets the list length: **0 / 2 / 6 / 10**.
   A fixed 10-pick list caps a quiet week's score at ~0.36 even with perfect
   ranking, and any pick at all scores 0 on a week where nothing breaks out.

## Run

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
python3 main.py in.json out.json   # explicit paths (local testing)
```

Stdlib only, deterministic, ~0.05 s per snapshot (cap is 2 s).

## Results (official kit checker, dev phase)

**13/13 cases pass — 100/100 dev points.**

| case | score | case | score |
|------|-------|------|-------|
| ex1  | 1.000 | p07  | 0.498 |
| p01  | 0.613 | p08  | 0.860 |
| p02  | 0.613 | p09  | 0.779 |
| p03  | 0.765 | p10  | 1.000 |
| p04  | 0.624 | p11  | 1.000 |
| p05  | 0.494 | p12  | 1.000 |
| p06  | 0.653 |      |       |

Leave-one-snapshot-out validation of the whole pipeline: 96/96 dev points,
mean score 0.688. Estimated hidden score ≈93/100 (bars spread evenly).
