# Pump.fun Momentum Agent

Selective momentum sniper for Pump.fun bonding curves, built for a 6-hour
paper-trading sprint ranked by net PnL against a house baseline.

## Strategy

Beating an equal-weight baseline is mostly about avoiding failures, so the
filter is strict and the exit lets winners run:

- **Entry:** real quote reserves ≥ 4× first observed, ≥ 15 trades, and reserve
  velocity above threshold (volume alone is not price movement on a convex
  bonding curve)
- **Stake:** 0.1 SOL per position
- **Exit:** trailing — sell if value falls to 60% of peak after peaking ≥ 2×,
  or cut at 0.5× cost; no fixed take-profit

Written against the replay protocol v2 (newline JSON batches over stdin/stdout).
