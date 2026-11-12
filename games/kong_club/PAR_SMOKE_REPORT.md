# Kong Club PAR Smoke Report

This is a pre-optimizer smoke report. Final PAR requires 100k+ simulations per mode after Python 3.12 dependency setup is complete.

Target RTP: 96.30%
Max win cap: 25000x
Payout units: book/LUT payouts are hundredths of stake, so 9600 means 96.00x.

## Mode Summary

### base
- Spins: 4
- Mean payout / EV: 0.0250x
- Hit rate: 25.00%
- Std dev: 0.0433
- Max observed: 0.10x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 0.10x / 0.10x
- CVaR95 / CVaR99: 0.10x / 0.10x

### ante_2
- Spins: 4
- Mean payout / EV: 0.1250x
- Hit rate: 50.00%
- Std dev: 0.1639
- Max observed: 0.40x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 0.40x / 0.40x
- CVaR95 / CVaR99: 0.40x / 0.40x

### ante_10
- Spins: 4
- Mean payout / EV: 0.0500x
- Hit rate: 25.00%
- Std dev: 0.0866
- Max observed: 0.20x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 0.20x / 0.20x
- CVaR95 / CVaR99: 0.20x / 0.20x

### feature_spin
- Spins: 4
- Mean payout / EV: 43.7000x
- Hit rate: 100.00%
- Std dev: 46.9635
- Max observed: 125.00x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 125.00x / 125.00x
- CVaR95 / CVaR99: 125.00x / 125.00x

### peak_spin
- Spins: 4
- Mean payout / EV: 1337.5000x
- Hit rate: 100.00%
- Std dev: 287.5000
- Max observed: 1800.00x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 1800.00x / 1800.00x
- CVaR95 / CVaR99: 1800.00x / 1800.00x

### bonus_see
- Spins: 4
- Mean payout / EV: 127.8000x
- Hit rate: 100.00%
- Std dev: 133.4757
- Max observed: 315.30x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 315.30x / 315.30x
- CVaR95 / CVaR99: 315.30x / 315.30x

### bonus_hear
- Spins: 4
- Mean payout / EV: 42.8750x
- Hit rate: 100.00%
- Std dev: 70.8655
- Max observed: 165.60x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 165.60x / 165.60x
- CVaR95 / CVaR99: 165.60x / 165.60x

### bonus_mystery
- Spins: 4
- Mean payout / EV: 127.8000x
- Hit rate: 100.00%
- Std dev: 133.4757
- Max observed: 315.30x
- Near max rate (>=90% cap): 0.00%
- P95 / P99: 315.30x / 315.30x
- CVaR95 / CVaR99: 315.30x / 315.30x

## Event Coverage

Missing required smoke events: none

Observed events:
- boardActivation: 13
- finalWin: 32
- freeSpinEnd: 12
- freeSpinRetrigger: 10
- kongClubMode: 16
- progressFill: 86
- reveal: 160
- setTotalWin: 160
- setWin: 50
- tumbleBoard: 54
- updateFreeSpin: 140
- updateLevelUpTiles: 74
- updateTumbleWin: 67
- winInfo: 54
