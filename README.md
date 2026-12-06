# Drift-Gated Generative Forecaster — Undervisited Radar

[![Competition](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/jawaddevisser-coder/makefun-radar-20261205/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/jawaddevisser-coder/makefun-radar-20261205/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An entry for the [Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
competition ($500). Given one snapshot of Roblox game records, it ranks the
games under 25,000 visits most likely to cross 100,000 visits inside the next
30 days.

## The idea in one paragraph

Most entrants fit a classifier on raw features. This entry instead *projects*:
for every eligible game it estimates how many visits the next 30 days will
actually bring — level times a growth curve that fades after a staying-power
horizon — and ranks by the projected total against the visits still needed to
reach 100k. A second, separate read of the week decides how long the list may
be: the platform-wide drift of the established games tells whether the week is
a none, quiet, normal, or viral week, and the list is sized 0 / 2 / 6 / 10 to
match. A fixed-length list is a silent score-killer — on a quiet week ten
picks cap even a perfect ranking near 0.36, and a single pick on a week with
no breakout at all scores zero. The full competitor analysis and the
leave-one-snapshot-out validation live in [ANALYSIS.md](ANALYSIS.md).

## Pipeline

1. **De-spike.** Each game's 14 daily counts are capped at 2× the median
   nonzero day, so a single viral day cannot masquerade as a high level.
2. **Robust slope.** Theil–Sen slope on log daily counts, clipped to
   [-0.3, 0.6] and shrunk by `nnz / (nnz + 6)` — a slope backed by few
   nonzero days counts for less. Games with four or fewer nonzero days
   (launches) get their slope capped at 0.10/day; a four-point slope is
   mostly noise.
3. **Project 30 days.** Level is the median of the last five days. It grows
   at the shrunk slope for `D = 12 + 12 · staying-power` days, then decays
   0.95/day. Staying power blends the favorites share and the average
   session length. Score = `log(projected 30-day visits / visits still
   needed to reach 100k)`.
4. **Gate the list.** Platform drift — the median last-7/first-7 ratio of
   the established, ineligible games — classifies the week and sets the
   list length: none → empty, quiet → 2, normal → 6, viral → 10.

## Running it

```sh
python3 main.py                       # grader mode: /input/<id>.in -> /output/<id>.out
python3 main.py in.json out.json      # explicit paths, for local testing
```

Python 3.13, standard library only, fully deterministic, about 0.05 s per
snapshot against a 2 s cap.

## Verification (official kit checker, dev phase)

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

Leave-one-snapshot-out validation of the complete pipeline: 96/96 dev
points, mean score 0.688. Estimated hidden score ≈ 93/100 (score bars spread
evenly across week kinds).
