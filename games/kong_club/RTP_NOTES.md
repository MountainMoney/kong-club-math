# Kong Club math — 96.3% lock (pay table + Feature Spin)

Target RTP is **96.3%** on every mode. Each mode has **500 books** until ship. Max win stays 25,000x.

> **Superseded Nov 8, 2026 (Ryan: "there are no tile multipliers").** Code now pays the plain locked face; `GameConfig.cluster_pay_uses_tile_multipliers = True` restores the formula below. The published books and RTP table here are still from the old formula until an approved rerun is fitted to 96.3%.

Cluster pay = locked face × the sum of lit tile multipliers (bronze 2× / silver 5× / gold 10×). Faces are multiples of total bet. Size is uncapped; **13+ shares one face**.

| Symbols | 5 | 6 | 7 | 8 | 9–10 | 11–12 | 13+ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 / J / Q / K / A | 0.1 | 0.2 | 0.3 | 0.5 | 1.5 | 5 | 15 |
| Lemon, Coconut | 0.3 | 0.4 | 0.5 | 0.7 | 2.5 | 7.5 | 25 |
| Orange, Grape | 0.5 | 0.7 | 1 | 1.5 | 5 | 15 | 50 |
| Banana | 1 | 1.5 | 2 | 3 | 10 | 30 | 100 |

Base and the ante tiers pay the plain face on the first connection, then face × the lit sum after tiles rank up. Feature Spin and bonuses light the tiles first, then pay face × the new sum.

## Coin game reruns (spec l.20 update, 2026-11-09)

Ryan, via Dale: "after all the multis are done, if there is a pot it is re-rolled and if not it is just dead like the rest of the coins." With a pot on the board, collected tiles and used clovers flip again as before. With no pot, the coin game ends once the clovers have fired: used clovers stay dead and nothing reruns (`resolve_coin_game`; tests `test_no_pot_coin_game_never_reruns`, `test_pot_game_still_reruns_spent_clovers_and_collected_cells`). Books and prices are re-solved separately.

## Feature Spin

Every Feature Spin opens with the coin bar full (`progressFill` value = threshold = 10 before the reveal). The spin always lands at least one cluster (short low clusters are common; wild chains and a size-14 cluster show up in this library). When the tumble chain goes idle, the coin game runs on every lit tile. Feature Spin and Trifecta Spin do not open a bonus.

This 500-book file:

- 500/500 have a cluster, a tumble, and a `boardActivation` coin game with at least one flipped tile
- 0/500 open a bonus
- 0 coin-game rerun caps
- unweighted mean win **77.01x** (min 6x, max 3,025x)
- published price **75x** (top of the 50–75x band). Lookup weights pull the weighted mean to 72.225x so RTP is 96.3%

Trifecta is described in "Trifecta (Nov 11 2026)" below.

## Tiered ante, Hunt and Extra Chance removed, Trifecta locked (Nov 11, 2026)

Ryan, Nov 11 2026 (via Dale): Hunt Spins and Extra Chance are gone; ONE tiered ante replaces them (a toggle plus a level picker), Risky Mystery is gone from the web, and the Trifecta lock is coded. Books for every mode regenerated at 500 and refitted to 96.3% (`scripts/fit_rebalance.py --write`).

| Mode | Cost | RTP | Books |
| --- | --- | --- | --- |
| base | 1 | 96.300% | 500 |
| ante_2 | 2 | 96.300% | 500 |
| ante_3 | 3 | 96.300% | 500 |
| ante_5 | 5 | 96.300% | 500 |
| ante_10 | 10 | 96.300% | 500 |
| feature_spin | 60 | 96.300% | 500 |
| peak_spin | 1,000 | 96.300% | 500 |
| bonus_see | 150 | 96.300% | 500 |
| bonus_hear | 250 | 96.300% | 500 |
| bonus_mystery | 500 | 96.300% | 500 |

### Tiered ante (`game_criteria.ANTE_TIERS`)

Round prices 2x / 3x / 5x / 10x (Ryan's direct words win over the relayed 2x/5x/10x/50x odds). Each tier is its own bet mode (`ante_2`, `ante_3`, `ante_5`, `ante_10`) and multiplies the trigger odds of every bonus (See, Hear and Speak) by one flat number. RTP is linear in that number, so the fitter solves the exact multiplier at the base game's bar-fill pace; the table holds it to one decimal and each tier's own bar-fill pace closes the last hundredths. The tier table (price, odds) is the single data structure to swap, then refit.

Base trigger odds are fixed design numbers: See 1 in 400, Hear 1 in 98,000, Speak 1 in 2,000,000 (the old values were solved against the retired Hunt grid). Base bar fill is solved.

### Trifecta (`peak_spin`, Nov 11 2026)

Exactly 1,000x at 96.3%. 50% of buys are dead boards that pay the 500x floor as a plain win (no connection, no coin game, no bonus). Live boards play one coin game on a partial board: 16-20 of the 30 tiles lit gold (the all-gold board is retired; unlit tiles are plain and never flip). Summit is the top tier at 1 in 140 PER BUY (out of all Trifecta buys, dead ones included): the same coin game on a rich prize table (faces 25..1,000, 3x/5x/10x/20x clovers), paid as one total (board + coin game), at least 5,000x and capped at 25,000x. Lit-count weights (16..20) share the live half and are tilted by one parameter solved so the mode lands on 96.3%. Book sampling is 150 dead / 300 live / 50 Summit; the lookup weights set the real odds.

### 20x clover

The 20x clover face has a small weight (0.25 against 58/28/10/3/1 for 2x/3x/4x/5x/10x) so it rolls rarely (locked spec decision 10).

`reports/locked_spec_963.json` and `reports/lock_rtp.json` are the machine-readable copies. `mode_prices.json` is what `GameConfig` loads.

## Regenerate

From the repo root. `MM_SIMS` defaults to 500. Leave it there until ship.

```bash
python3 games/kong_club/run.py
python3 games/kong_club/scripts/fit_rebalance.py --write
python3 games/kong_club/scripts/mode_report.py
```

`run.py` writes `library/publish_files/books_<mode>.jsonl.zst` and the raw lookup tables. `scripts/fit_rebalance.py --write` (the design-odds solver, the authority) reweights those tables onto 96.3%, writes `mode_prices.json`, and copies costs into `index.json`. Prices are fixed (Feature 60, Trifecta 1,000, See 150, Hear 250, Mystery 500; ante tiers from `ANTE_TIERS`). The older `fit_published_rtp.py` is kept in step with the mode list but is not the shipping fitter.

One mode only:

```bash
MM_MODES=feature_spin python3 games/kong_club/run.py
python3 games/kong_club/scripts/fit_published_rtp.py
```

The fitter reads every mode, so the other book files must already be present.

## Verify

```bash
python3 games/kong_club/scripts/test_scratch_rebuild.py
python3 games/kong_club/scripts/test_game_loop_smoke.py
python3 games/kong_club/scripts/mode_report.py
```

The pay-table test checks every locked face, including 9 = 10, 11 = 12, and 13 = 30. The Feature Spin tests require a full opening bar, a winning cluster, a coin-game `boardActivation` with flipped tiles, and no bonus. Smoke does the same for Trifecta (no bonus, dead spins do not run the coin game).

`mode_report.py` must print 96.300% and 500 books on every mode, and `coin_cap_hits` must stay 0.

### Risky Mystery removed (Nov 9, 2026)

`bonus_risky` (50% dead / 40% Hear / 10% Speak) is gone: bet mode, books, LUTs, index entry, buy card and every script/test reference. The web side was removed Nov 11 2026. 10 published modes remain (base, ante_2/3/5/10, feature_spin, peak_spin, bonus_see/hear/mystery).
