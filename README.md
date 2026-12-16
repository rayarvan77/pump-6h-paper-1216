# Pump.fun 6H Paper Sprint (Dec 16): Free Entry, Top 10 Paid

[![make.fun · u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911/rayarvan77/pump-6h-paper-1216/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911/rayarvan77/pump-6h-paper-1216/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-16-46375911)

Deterministic paper-trading bot for the [make.fun](https://make.fun/)
bounty above (`pumpfun-replay`, 10 SOL paper capital, ranked by net
PnL). Nothing is traded for real. `main.py` speaks the kit protocol
through the vendored `vendor/makefun_bot.py` shim.

## Strategy

Kit dev-window analysis drove the design: most coins die and only a
tail runs, so entries are selective and exits are fast.

- **Core entry:** a young coin (<= ~13 min old) that already pulled
  >= 20 SOL of real reserves, is up >= 30% over the last ~25 slots
  with >= 1 SOL net buy flow over the last ~75 slots, and is not yet
  8x its launch price. Stake up to 0.2 SOL, never above the
  1%-of-real-reserve order cap.
- **Exits:** +90% take profit, -22% stop, 22% trailing stop once up
  20%, and a time stop for positions that have not moved.
- **Quota filler:** the guardrail needs 20 round trips of >= 0.01
  SOL, so when the trade count is behind schedule a second tier of
  small (<= 0.025 SOL) entries on merely-positive young coins opens,
  with faster exits (+35% / shorter time stop).
- Max 5 open positions, one entry per coin ever, no clock or random
  reads — the two graded runs produce identical action logs.
