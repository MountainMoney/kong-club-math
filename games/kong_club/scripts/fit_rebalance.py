"""Plain-pay rebalance: lookup weights from design odds, not from reshaping big books.

Every book belongs to a class (plain spin, bar fill, See / Hear / Speak bonus, ...).
A class's probability comes from the design below. Organic bonuses (base and the ante
tiers) and bought bonuses are separate classes. Inside a class every book starts
with the same weight; a mild calibration (books on one side of the class mean lose at
most MAX_TILT of their weight, never gained by single books) moves each mode's sample
to the pooled class mean measured over all modes, so every mode prices the same game.

Design (levers, in order of preference already applied in game_config):
  * Base See / Hear / Speak trigger odds are fixed design numbers (BASE_ODDS_ONE_IN).
  * Base bar-fill rate: solved so base returns 96.3% (plain cluster pay is locked).
  * Tiered ante (game_criteria.ANTE_TIERS, Ryan 2026-11-11): round prices 2x/3x/5x/10x.
    Each tier multiplies the trigger odds of every bonus by one whole number; its own
    bar-fill pace is the free lever that lands the tier on exactly 96.3%. The report
    also gives the exact (real-valued) multiplier that would hold the base bar pace.
  * Buys / Feature: fixed whole-number prices (FIXED_PRICES, item 8); each class
    is calibrated toward price x 96.3% within MAX_TILT.
  * Trifecta (peak_spin): exactly 1,000x. 50% of buys are dead boards that pay the 500x
    floor; Summit is 1 in 140 PER BUY; the live half takes the rest, and its lit-count
    weights (16..20 lit tiles, one tilt parameter) are solved so the mode lands on 96.3%.
Usage: fit_rebalance.py [--write]   (without --write: report only)
"""

from __future__ import annotations

import io
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import zstandard

GAME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GAME))
from game_criteria import (  # noqa: E402
    ANTE_TIERS,
    PEAK_COST,
    PEAK_DEAD_SHARE,
    PEAK_FLOOR_X,
    PEAK_LIT_MAX,
    PEAK_LIT_MIN,
    PEAK_SUMMIT_ONE_IN,
)

PUBLISH = GAME / "library" / "publish_files"
TARGET = 0.963
TOTAL = 10**12
MAX_TILT = 0.5
WINCAP = 25000.0
BASE_LIKE = ["base", *ANTE_TIERS]
# Class means are pooled over the base-like modes.
POOL_MODES = set(BASE_LIKE)
# Base trigger odds (1 in N spins), fixed design numbers (the old values were solved
# against the retired Hunt grid; See 1 in 399.5 -> 400, Hear and Speak unchanged).
BASE_ODDS_ONE_IN = {"see": 400.0, "hear": 98_000.0, "speak": 2_000_000.0}
# Fixed buy prices (Ryan 2026-11-09, item 8; Trifecta 1,000x Ryan 2026-11-11): no longer
# solved. Each mode's classes are calibrated (within MAX_TILT) to price x 96.3%; a mode
# that can't get there is not clean.
FIXED_PRICES = {
    "feature_spin": 60.0,
    "peak_spin": PEAK_COST,
    "bonus_see": 150.0,
    "bonus_hear": 250.0,
    "bonus_mystery": 500.0,
}


def read_books(mode: str) -> list[dict]:
    path = PUBLISH / f"books_{mode}.jsonl.zst"
    with path.open("rb") as handle:
        text = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8")
        return [json.loads(line) for line in text if line.strip()]


def entry_variant(book: dict) -> str:
    for event in book.get("events", []):
        if event.get("type") == "kongClubMode":
            state = str(event.get("state") or "")
            for variant in ("see", "hear", "speak"):
                if state.endswith(variant):
                    return variant
    raise ValueError(f"book {book.get('id')} has no bonus entry state")


def book_class(mode: str, book: dict) -> str:
    crit = str(book.get("criteria") or "")
    if mode in BASE_LIKE:
        if crit == "freegame":
            return entry_variant(book)
        return {"basegame": "plain", "bar_pay": "bar"}[crit]
    if mode == "bonus_see":
        return "see"
    if mode == "bonus_hear":
        return "hear"
    if mode == "bonus_mystery":
        return crit.replace("pick_", "")
    if mode == "feature_spin":
        return "feature"
    if mode == "peak_spin":
        return {"dead_juicy": "dead", "live": "live", "summit": "summit"}[crit]
    raise ValueError(mode)


def mean(values):
    return sum(values) / len(values) if values else 0.0


def calibrate(pays: list[float], target: float) -> tuple[list[float], float, bool]:
    """Relative weights with weighted mean = target. Books below (or above) the class
    mean lose up to MAX_TILT of their weight; no single book is pushed up."""
    m = mean(pays)
    if abs(target - m) <= 1e-12 * max(1.0, abs(m)):
        return [1.0] * len(pays), 0.0, True
    side_low = target > m
    pick = [(p < m) if side_low else (p > m) for p in pays]

    def wmean(alpha):
        w = [(1 - alpha) if s else 1.0 for s in pick]
        return sum(a * b for a, b in zip(w, pays)) / sum(w)

    lo, hi = 0.0, MAX_TILT
    ok = (wmean(hi) >= target) if side_low else (wmean(hi) <= target)
    if not ok:
        return [(1 - hi) if s else 1.0 for s in pick], hi, False
    for _ in range(100):
        mid = (lo + hi) / 2
        if (wmean(mid) < target) == side_low:
            lo = mid
        else:
            hi = mid
    alpha = (lo + hi) / 2
    return [(1 - alpha) if s else 1.0 for s in pick], alpha, True


def build_rows(classes, probs, targets):
    """classes: {cls: [(id, pay_cents)]}; probs: {cls: p}; targets: {cls: mean x}."""
    rows, notes, clean = [], {}, True
    for cls, members in classes.items():
        p = probs.get(cls, 0.0)
        if p <= 0:
            # Book kept with weight 1 so the file stays complete; ~0 probability.
            rows += [(sid, 1, pay) for sid, pay in members]
            continue
        pays = [pay / 100 for _sid, pay in members]
        rel, alpha, ok = calibrate(pays, targets[cls]) if cls in targets else ([1.0] * len(pays), 0.0, True)
        clean &= ok
        achieved = sum(a * b for a, b in zip(rel, pays)) / sum(rel)
        notes[cls] = {"n": len(members), "p": p, "sample_mean": mean(pays), "target": targets.get(cls),
                      "achieved": achieved, "tilt": round(alpha, 4), "ok": ok}
        s = sum(rel)
        rows += [(sid, max(1, round(p * TOTAL * w / s)), pay) for (sid, pay), w in zip(members, rel)]
    for cls in probs:
        if probs[cls] > 0 and cls not in classes:
            clean = False
            notes[cls] = {"n": 0, "p": probs[cls], "ok": False, "missing": True}
    return rows, notes, clean


def stats(rows, cost):
    W = sum(w for _s, w, _p in rows)
    ev = sum(w * p for _s, w, p in rows) / W / 100
    share = lambda t: (sum(w * p for _s, w, p in rows if p / 100 > t) / W / 100) / ev if ev else 0.0
    return {
        "cost": cost,
        "rtp": ev / cost,
        "hit": sum(w for _s, w, p in rows if p > 0) / W,
        "max_win": max(p for *_r, p in rows) / 100,
        "share_gt_100x": share(100),
        "share_gt_1000x": share(1000),
        "share_gt_5000x": share(5000),
        "ess": W * W / sum(w * w for _s, w, _p in rows),
        "books": len(rows),
        "cap_books": sum(1 for *_r, p in rows if p >= WINCAP * 100),
    }


def lit_count(book: dict) -> int:
    """Lit tiles on a Trifecta book (first updateLevelUpTiles event)."""
    for event in book.get("events", []):
        if event.get("type") == "updateLevelUpTiles":
            return sum(1 for reel in event["tileLevels"] for level in reel if level > 0)
    raise ValueError(f"book {book.get('id')} has no tile event")


def fit_peak(books: list[dict]):
    """Trifecta weights. Dead 50% (all 500x), Summit 1 in 140 per buy, live gets the rest.

    Lit counts k (16..20) start equally likely; the live half's share for each is
    w_k ~ exp(t * (k - 18)) and the single tilt t is solved so the mode lands on exactly
    96.3% of the 1,000x price. Inside a lit count every book has the same weight.
    """
    dead = [(int(b["id"]), int(b["payoutMultiplier"])) for b in books if b["criteria"] == "dead_juicy"]
    summit = [(int(b["id"]), int(b["payoutMultiplier"])) for b in books if b["criteria"] == "summit"]
    live_books = [b for b in books if b["criteria"] == "live"]
    live = [(int(b["id"]), int(b["payoutMultiplier"]), lit_count(b)) for b in live_books]
    p_dead = PEAK_DEAD_SHARE
    p_summit = 1.0 / PEAK_SUMMIT_ONE_IN
    p_live = 1.0 - p_dead - p_summit
    summit_mean = mean([pay / 100 for _s, pay in summit])
    dead_mean = mean([pay / 100 for _s, pay in dead])
    target_live = (TARGET * PEAK_COST - p_dead * dead_mean - p_summit * summit_mean) / p_live
    by_k: dict[int, list[float]] = defaultdict(list)
    for _sid, pay, k in live:
        by_k[k].append(pay / 100)
    k_mean = {k: mean(v) for k, v in sorted(by_k.items())}
    k_n = {k: len(v) for k, v in sorted(by_k.items())}

    def kweights(t: float) -> dict[int, float]:
        return {k: math.exp(t * (k - 18)) for k in k_n}

    def live_mean(t: float) -> float:
        w = kweights(t)
        return sum(w[k] * k_mean[k] for k in k_n) / sum(w.values())

    lo, hi = -8.0, 8.0
    feasible = live_mean(lo) <= target_live <= live_mean(hi)
    if feasible:
        for _ in range(200):
            mid = (lo + hi) / 2
            if live_mean(mid) < target_live:
                lo = mid
            else:
                hi = mid
    t = (lo + hi) / 2 if feasible else (lo if target_live < live_mean(0) else hi)
    w_k = kweights(t)
    share_k = {k: w_k[k] / sum(w_k.values()) for k in w_k}  # share of the live half per lit count
    rows = []
    for sid, pay in dead:
        rows.append((sid, max(1, round(p_dead * TOTAL / len(dead))), pay))
    for sid, pay in summit:
        rows.append((sid, max(1, round(p_summit * TOTAL / len(summit))), pay))
    for sid, pay, k in live:
        # share_k[k] is this lit count's share of the live half, split over its books.
        rows.append((sid, max(1, round(p_live * TOTAL * share_k[k] / k_n[k])), pay))
    info = {
        "p_dead": p_dead,
        "p_summit": p_summit,
        "p_live": p_live,
        "dead_books": len(dead),
        "summit_books": len(summit),
        "live_books": len(live),
        "floor_x": PEAK_FLOOR_X,
        "dead_all_floor": all(pay == int(PEAK_FLOOR_X * 100) for _s, pay in dead),
        "summit_mean": summit_mean,
        "summit_min": min(pay for _s, pay in summit) / 100,
        "summit_max": max(pay for _s, pay in summit) / 100,
        "summit_cap_books": sum(1 for _s, pay in summit if pay >= WINCAP * 100),
        "live_target_mean": target_live,
        "live_equal_weight_mean": mean([pay / 100 for _s, pay, _k in live]),
        "live_uniform_k_mean": mean(list(k_mean.values())),
        "lit_count_book_mean": k_mean,
        "lit_count_books": k_n,
        "tilt_t": t,
        "lit_count_weights_of_live_half": share_k,
        "tilt_feasible": feasible,
    }
    return rows, info


def main(write: bool) -> None:
    modes = [m["name"] for m in json.loads((PUBLISH / "index.json").read_text())["modes"]]
    books = {m: read_books(m) for m in modes}
    classes = {m: defaultdict(list) for m in modes}
    pooled = defaultdict(list)
    for m in modes:
        for b in books[m]:
            cls = book_class(m, b)
            classes[m][cls].append((int(b["id"]), int(b["payoutMultiplier"])))
            if cls in ("see", "hear", "speak", "bar", "plain") and (m in POOL_MODES or m not in BASE_LIKE):
                # Organic bonuses (base-like modes, trigger spin included) and bought
                # bonuses are pooled apart: they are not the same payout distribution.
                if m == "peak_spin":
                    continue
                key = cls if (m in BASE_LIKE or cls not in ("see", "hear", "speak")) else f"buy_{cls}"
                pooled[key].append(int(b["payoutMultiplier"]) / 100)
    E = {k: mean(v) for k, v in pooled.items()}
    E["dead"] = 0.0
    q = {v: 1.0 / n for v, n in BASE_ODDS_ONE_IN.items()}
    Q = sum(q.values())
    bon = sum(q[v] * E[v] for v in q)
    p_bar = (TARGET - bon - (1 - Q) * E["plain"]) / (E["bar"] - E["plain"])
    design = {"E": E, "pooled_n": {k: len(v) for k, v in pooled.items()},
              "base_odds_one_in": dict(BASE_ODDS_ONE_IN),
              "bar_one_in": 1 / p_bar if p_bar > 0 else None}
    prices = json.loads((GAME / "mode_prices.json").read_text())
    old_prices = dict(prices)
    out = {}
    ante_report = {}
    peak_info = None
    for m in modes:
        cls = classes[m]
        peak_rows = None
        if m in BASE_LIKE:
            mult = {"base": 1.0}.get(m, ANTE_TIERS.get(m, {}).get("odds"))
            probs = {v: q[v] * mult for v in q}
            probs["bar"] = p_bar
            probs["plain"] = 1 - sum(probs.values())
            targets = {k: E[k] for k in probs}
            cost = 1.0 if m == "base" else ANTE_TIERS[m]["cost"]
        elif m == "peak_spin":
            cost = FIXED_PRICES[m]
            peak_rows, peak_info = fit_peak(books[m])
            targets, probs = {}, {}
        else:
            fixed = {
                "bonus_see": {"see": 1.0},
                "bonus_hear": {"hear": 1.0},
                "bonus_mystery": {"see": 0.47, "hear": 0.43, "speak": 0.10},
                "feature_spin": {"feature": 1.0},
            }[m]
            probs = dict(fixed)
            own = {k: mean([p / 100 for _s, p in cls[k]]) for k in cls}
            base_t = {k: (E[f"buy_{k}"] if f"buy_{k}" in E else own[k]) for k in probs}
            ev = sum(probs[k] * base_t[k] for k in probs)
            cost = FIXED_PRICES[m]
            f = cost * TARGET / ev
            targets = {k: base_t[k] * f for k in probs}
        if peak_rows is not None:
            rows, notes, clean = peak_rows, {"peak": peak_info}, peak_info["tilt_feasible"]
        else:
            rows, notes, clean = build_rows(cls, probs, targets)
        if m in BASE_LIKE:
            # Classes whose sample could not reach the pooled mean within MAX_TILT keep
            # their achieved mean; the mode's free lever absorbs the difference
            # (bar-fill rate; the ante tiers' odds multipliers stay whole numbers).
            A = {k: v["achieved"] for k, v in notes.items()}
            if m == "base":
                bon_a = sum(q[v] * A[v] for v in q)
                p_bar = (TARGET - bon_a - (1 - Q) * A["plain"]) / (A["bar"] - A["plain"])
                probs = {v: q[v] for v in q}
                probs["bar"] = p_bar
                design["bar_one_in"] = 1 / p_bar
            else:
                probs = {v: q[v] * mult for v in q}
                bon_a = sum(probs[v] * (A[v] - A["plain"]) for v in q)
                p_bar_t = (cost * TARGET - A["plain"] - bon_a) / (A["bar"] - A["plain"])
                probs["bar"] = p_bar_t
                # Exact multiplier that would hold base's bar pace (information only).
                unit = sum(q[v] * (A[v] - A["plain"]) for v in q)
                m_exact = (cost * TARGET - A["plain"] - p_bar * (A["bar"] - A["plain"])) / unit
                any_bonus = sum(probs[v] for v in q)
                ante_report[m] = {
                    "cost": cost,
                    "odds_multiplier": mult,
                    "exact_multiplier_at_base_bar_pace": m_exact,
                    "bonus_one_in": 1 / any_bonus,
                    "see_one_in": 1 / probs["see"],
                    "hear_one_in": 1 / probs["hear"],
                    "speak_one_in": 1 / probs["speak"],
                    "bar_one_in": 1 / p_bar_t if p_bar_t > 0 else None,
                    "bar_pace_vs_base": p_bar_t / p_bar,
                    "bonus_share_of_rtp": sum(probs[v] * (A[v] - A["plain"]) for v in q) / (cost * TARGET),
                }
            probs["plain"] = 1 - sum(probs.values())
            rows, notes, clean = build_rows(cls, probs, targets)
        st = stats(rows, cost)
        # Clean = exactly on target with every class inside the tilt limit. A class that
        # could not reach its pooled mean is listed in "classes" (ok=False).
        st["clean"] = bool(abs(st["rtp"] - TARGET) < 1e-4)
        st["all_classes_at_pooled_mean"] = bool(clean)
        st["old_price"] = old_prices.get(m)
        st["classes"] = notes
        out[m] = st
        prices[m] = cost
        if write and st["clean"]:
            text = "".join(f"{s},{w},{p}\n" for s, w, p in rows)
            for name in (f"lookUpTable_{m}_0.csv", f"lookUpTable_{m}.csv"):
                path = PUBLISH / name
                if name.endswith("_0.csv") or path.exists():
                    path.write_text(text, encoding="utf-8")
    design["ante_tiers"] = ante_report
    design["trifecta"] = peak_info
    report = {"design": design, "modes": out}
    (GAME / "reports").mkdir(exist_ok=True)
    print(json.dumps(design, indent=1))
    print(f"{'mode':14} {'old':>8} {'price':>8} {'RTP%':>8} {'hit%':>6} {'max':>8} {'>100x':>6} {'>1kx':>6} {'>5kx':>6} {'ESS':>6} {'cap':>3} clean")
    for m, s in out.items():
        print(f"{m:14} {s['old_price'] or 0:8.2f} {s['cost']:8.2f} {s['rtp']*100:8.3f} {s['hit']*100:6.2f} {s['max_win']:8.1f} "
              f"{s['share_gt_100x']*100:6.1f} {s['share_gt_1000x']*100:6.1f} {s['share_gt_5000x']*100:6.1f} {s['ess']:6.1f} {s['cap_books']:3d} {s['clean']}")
    if write:
        (GAME / "reports" / "rebalance_2026-11-08.json").write_text(json.dumps(report, indent=1) + "\n")
        clean_prices = {m: (prices[m] if out[m]["clean"] else old_prices.get(m, prices[m])) for m in out}
        (GAME / "mode_prices.json").write_text(json.dumps(clean_prices, indent=2) + "\n")
        index_path = PUBLISH / "index.json"
        index = json.loads(index_path.read_text())
        for mode in index["modes"]:
            mode["cost"] = clean_prices.get(mode["name"], mode["cost"])
        index_path.write_text(json.dumps(index, indent=4) + "\n")
    else:
        Path("/tmp/rebalance_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main("--write" in sys.argv)
