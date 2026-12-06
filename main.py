"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from /input/<id>.in
and writes {"ranked": [...]} (at most 10 eligible game ids, likeliest first)
to /output/<id>.out. Stdlib only, deterministic, no network.

Method (see ANALYSIS.md for the full reasoning and LOSO validation):
  1. Spike-winsorize each game's 14 daily counts at 2x the median nonzero day.
  2. Robust growth slope: Theil-Sen on log daily counts, shrunk by how many
     nonzero days support it; launch slopes (<=4 nonzero days) are capped,
     because a 4-point slope is mostly noise.
  3. Project the next 30 days: recent level (median of last 5 days) grown at
     the shrunk slope for D days, where D = 12 + 12 * staying-power, then a
     0.95/day tail decay. Staying power comes from favorites share and
     session length. Score = log(projected 30-day visits / visits still
     needed to reach 100k). Rank by that score.
  4. Read the week's regime off the platform drift: the median last-7 /
     first-7 daily-visits ratio of the established (ineligible) games, a
     control group untouched by the candidates. Drift picks the list length:
     none-week -> empty list, quiet -> 2, normal -> 6, viral -> 10.
     (A fixed 10-pick list caps a quiet week's score at ~0.36 even when the
     ranking is perfect, and any pick at all scores 0 on a none-week.)
"""

import json
import math
import os
import sys

# Tuned constants (grid-searched + LOSO-validated on the kit's 12 practice
# snapshots; see ANALYSIS.md).
WINSOR_CAP = 2.0       # spike winsorize: cap a day at this x median nonzero day
SHRINK_K = 6.0         # slope reliability shrink: nnz / (nnz + SHRINK_K)
SLOPE_MIN = -0.3       # clip for the log-growth slope
SLOPE_MAX = 0.6
LAUNCH_CAP = 0.10      # max trusted slope when <= 4 nonzero days observed
LAUNCH_NNZ = 4
LEVEL_WIN = 5          # recent level = median of the last LEVEL_WIN days
D_BASE = 12.0          # growth-horizon days, before staying-power bonus
D_PER_Q = 12.0         # extra horizon days per unit of staying power
TAIL = 0.95            # daily decay factor after the growth horizon
TARGET = 100000        # breakout threshold on total visits
ELIGIBLE_MAX = 25000   # a game is eligible when visits < this
DRIFT_NONE = 0.89      # platform-drift thresholds between week kinds
DRIFT_QUIET = 0.985
DRIFT_NORMAL = 1.11
PICKS_QUIET = 2
PICKS_NORMAL = 6
PICKS_VIRAL = 10


def median(values):
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return float(vals[mid])
    return (vals[mid - 1] + vals[mid]) / 2.0


def theil_sen(xs, ys):
    """Median pairwise slope of log daily visits vs day index."""
    slopes = []
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            slopes.append((ys[j] - ys[i]) / (xs[j] - xs[i]))
    if not slopes:
        return 0.0
    return median(slopes)


def platform_drift(games):
    """Median last7/first7 ratio over established games (the control group).

    Falls back to all games, then to 1.0 (neutral), when too few games have
    a full 14-day history (e.g. the brief's 7-day example).
    """
    for pool in ([g for g in games if g.get("visits", 0) >= ELIGIBLE_MAX], games):
        ratios = []
        for g in pool:
            d = g.get("daily_visits") or []
            if len(d) < 14:
                continue
            first = sum(d[:7])
            last = sum(d[7:])
            if first > 0:
                ratios.append(last / first)
        if len(ratios) >= 5:
            return median(ratios)
    return 1.0


def game_score(game):
    """log(projected 30-day visits / visits still needed to reach 100k)."""
    raw = game.get("daily_visits") or []
    daily = [v for v in raw if isinstance(v, (int, float)) and v >= 0][:14]
    if not daily:
        return -30.0
    nonzero = [(i, v) for i, v in enumerate(daily) if v > 0]
    if not nonzero:
        return -30.0
    med = median([v for _, v in nonzero])
    cap = WINSOR_CAP * max(1.0, med)
    clean = [min(v, cap) for v in daily]
    pts = [(i, v) for i, v in enumerate(clean) if v > 0]
    xs = [i for i, _ in pts]
    ys = [math.log(v) for _, v in pts]
    slope = theil_sen(xs, ys)
    slope = max(SLOPE_MIN, min(SLOPE_MAX, slope))
    nnz = len(nonzero)
    slope *= nnz / (nnz + SHRINK_K)
    if nnz <= LAUNCH_NNZ:
        slope = min(slope, LAUNCH_CAP)
    level = median(clean[-LEVEL_WIN:])
    if level <= 0:
        return -30.0
    visits = game["visits"]
    # Quality fields are optional: a snapshot missing them still ranks on
    # level + slope alone instead of failing the whole game.
    favr = (game.get("favorites") or 0) / max(1, visits)
    sess = game.get("avg_session_min") or 0.0
    quality = 0.5 * min(1.5, favr / 0.08) + 0.5 * min(1.5, sess / 15.0)
    horizon = D_BASE + D_PER_Q * quality
    projected = 0.0
    for t in range(1, 31):
        if t <= horizon:
            mult = math.exp(slope * t)
        else:
            mult = math.exp(slope * horizon) * (TAIL ** (t - horizon))
        projected += level * mult
    need = TARGET - visits
    if need <= 0:
        return -30.0
    return math.log(max(1e-9, projected) / need)


def rank_snapshot(snapshot):
    games = snapshot.get("games") if isinstance(snapshot, dict) else None
    if not isinstance(games, list):
        return []
    drift = platform_drift(games)
    if drift < DRIFT_NONE:
        return []
    if drift < DRIFT_QUIET:
        limit = PICKS_QUIET
    elif drift < DRIFT_NORMAL:
        limit = PICKS_NORMAL
    else:
        limit = PICKS_VIRAL
    scored = []
    for g in games:
        # Skip a malformed row instead of letting one bad game zero the
        # whole snapshot (main() would catch the KeyError and return []).
        if not isinstance(g, dict) or "id" not in g or "visits" not in g:
            continue
        if g["visits"] >= ELIGIBLE_MAX:
            continue
        try:
            scored.append((game_score(g), g["id"]))
        except (KeyError, TypeError, ValueError):
            continue
    # Highest projected ratio first; id breaks ties deterministically.
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _, gid in scored[:limit]]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    jobs = []
    if len(sys.argv) >= 3:
        jobs.append((sys.argv[1], sys.argv[2]))
    else:
        try:
            names = sorted(os.listdir(in_dir))
        except OSError:
            names = []
        for name in names:
            if name.endswith(".in"):
                stem = name[:-3]
                jobs.append((os.path.join(in_dir, name),
                             os.path.join(out_dir, stem + ".out")))
    for in_path, out_path in jobs:
        ranked = []
        try:
            with open(in_path, "r", encoding="utf-8") as fh:
                snapshot = json.load(fh)
            ranked = rank_snapshot(snapshot)
        except Exception:
            ranked = []
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": ranked}) + "\n")


if __name__ == "__main__":
    main()
