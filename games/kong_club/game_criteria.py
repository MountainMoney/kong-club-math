"""Stake criteria for the 2026-11-04 locked spec.

Ante is a tiered toggle (ante_2 / ante_3 / ante_5 / ante_10, see ANTE_TIERS).
Feature Spin is feature_spin. Trifecta is peak_spin. Direct buys are
bonus_see / bonus_hear. Mystery is bonus_mystery (47/43/10 See/Hear/Speak).
Speak No Evil is the variant name `speak` (formerly Madness).
"""

from __future__ import annotations

# Feature Spin: every spin connects. No dead bucket. Price is re-solved.
FEATURE_DEAD_QUOTA = 0.0
FEATURE_RUN_QUOTA = 1.0

# Forced max-win books are omitted at 500 sims. A 1-in-a-million cap quota
# still reserves a book under the sim splitter and would dominate RTP.
BASE_CAP_QUOTA = 0.0
ANTE_CAP_QUOTA = 0.0
FEATURE_CAP_QUOTA = 0.0
SEE_CAP_QUOTA = 0.0
HEAR_CAP_QUOTA = 0.0
GAMBLE_CAP_QUOTA = 0.0

TARGET_RTP = 0.963
SPEAK_DIRECT_MIN_WIN = 1000.0

# Mystery Bonus: guaranteed 47% See / 43% Hear / 10% Speak (Ryan 2026-11-09, item 8:
# Speak about twice as often so Mystery lands on 96.3% at 500x; was 50/45/5).
MYSTERY_SEE_QUOTA = 0.47
MYSTERY_HEAR_QUOTA = 0.43
MYSTERY_SPEAK_QUOTA = 0.10

# Tiered ante (Ryan, Nov 11 2026): ONE ante toggle with a level picker. It replaces Extra Chance
# (base_ante, 1.4x) and The Hunt (hunt_2..hunt_6), both removed. Each tier is its own bet mode.
# `cost` is the ROUND price in bets per spin. `odds` is the flat multiplier on the trigger
# odds of EVERY bonus (See, Hear and Speak alike), solved so the tier holds 96.3% at the
# base game's bar-fill pace (RTP is linear in this multiplier). The fitter reports the exact
# value; this table holds it to one decimal and the bar-fill pace closes the last hundredths
# (scripts/fit_rebalance.py). This table is the only place the tiers live: swap prices or
# multipliers here and refit.
ANTE_TIERS = {
    "ante_2": {"cost": 2.0, "odds": 2.9},
    "ante_3": {"cost": 3.0, "odds": 4.8},
    "ante_5": {"cost": 5.0, "odds": 8.7},
    "ante_10": {"cost": 10.0, "odds": 18.2},
}
ANTE_COSTS = {name: tier["cost"] for name, tier in ANTE_TIERS.items()}
SCATTER_COUNT_VARIANT = {3: "see", 4: "hear", 5: "speak"}

# Trifecta (peak_spin), locked 2026-11-09 and priced 1,000x by Ryan 2026-11-11.
# 50% of buys are dead boards; a dead board pays the 500x floor (no coin game spins).
# The live half plays one coin game on a partial board of 16-20 lit tiles. "Summit" is
# the top tier: 1 in 140 PER BUY (out of all Trifecta buys, dead ones included), a coin
# game on a rich prize table, paid as one total (board + coin game) capped at 25,000x.
PEAK_COST = 1000.0
PEAK_DEAD_SHARE = 0.50
PEAK_FLOOR_X = 500.0
PEAK_SUMMIT_ONE_IN = 140
PEAK_LIT_MIN = 16
PEAK_LIT_MAX = 20
# Book SAMPLING shares only (the lookup weights set the real odds above): 500 books split
# 150 dead / 300 live / 50 Summit, so each of the five lit counts is sampled evenly.
PEAK_BOOK_QUOTAS = {"dead_juicy": 0.30, "live": 0.60, "summit": 0.10}
# Summit books are rejected below this total, so Summit always reads as a top tier.
PEAK_SUMMIT_MIN_WIN = 5000.0


LEGACY_FEATURE = "feature_spin"
LEGACY_PEAK = "peak_spin"


def normalize_bucket(betmode: str, criteria: str) -> str:
    """Map leftover single-mode criteria onto the default live bucket."""
    if betmode == "feature_spin" and criteria in (LEGACY_FEATURE, "", None):
        return "run"
    if betmode == "peak_spin" and criteria in (LEGACY_PEAK, "", None):
        return "nibble"
    return criteria or ""


def payout_in_range(pay: float, lo: float, hi: float) -> bool:
    return lo - 1e-6 <= pay <= hi + 1e-6


def feature_bucket_ok(bucket: str, pay: float, tumbles: int) -> bool:
    if bucket == "dead_juicy":
        return pay <= 1e-9 and tumbles <= 0
    if bucket == "cap":
        return True
    if bucket in ("nibble", "run"):
        return tumbles >= 1 and pay > 0
    return True


def peak_bucket_ok(bucket: str, pay: float, tumbles: int, wincap: float) -> bool:
    if bucket == "dead_juicy":
        # Dead board: no connection, no coin game; it pays exactly the 500x floor.
        return abs(pay - PEAK_FLOOR_X) < 1e-6 and tumbles <= 0
    if bucket == "summit":
        return pay + 1e-9 >= PEAK_SUMMIT_MIN_WIN
    if bucket == "live":
        return pay > 0 and tumbles >= 1
    if bucket in ("nibble", "run", "clip", "tease"):
        return pay > 0
    if bucket == "cap":
        return abs(pay - wincap) < 1e-6
    return True
