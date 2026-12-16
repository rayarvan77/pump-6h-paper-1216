"""Pump.fun 6h paper sprint: strong-flow momentum + quota filler.

Kit dev data: most coins die and only a tail runs, so the core entry
is selective — young coin, >= 20 SOL real reserves, +30% over ~25
slots, >= 1 SOL net buy flow, not yet 8x launch — staked <= 0.2 SOL
(and under the 1% cap). Exits: +90% TP, -22% stop, 22% trailing
stop once up 20%, time stop. A small filler tier (<= 0.025 SOL,
faster exits) opens when behind the 20-round-trip guardrail pace.
Max 5 open, one entry per coin, deterministic, paper only.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bot  # noqa: E402

SOL = 1_000_000_000
INIT_PRICE = 30e9 / 1.073e15  # virtual quote / virtual token at launch
hist = collections.defaultdict(list)  # mint -> (slot, price, is_buy, sol)
created = {}
seen = set()        # mints already entered or decided against
meta = {}           # mint -> dict(entry_price, peak, slot, filler)
round_trips = 0
first_slot = None


def _price(curve):
    if curve.virtual_token_reserves <= 0:
        return 0.0
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def _exits(state, orders):
    for mint, held in list(state.positions.items()):
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        px = _price(curve)
        m = meta.setdefault(mint, {"entry": held.cost_lamports / max(held.token_amount, 1),
                                    "peak": px, "slot": state.slot, "filler": False})
        m["peak"] = max(m["peak"], px)
        ret = px / m["entry"] - 1 if m["entry"] > 0 else 0.0
        age = state.slot - m["slot"]
        tp, tstop = (0.35, 800) if m["filler"] else (0.90, 2000)
        if (ret >= tp or ret <= -0.22
                or (m["peak"] / m["entry"] - 1 > 0.20 and px / m["peak"] - 1 <= -0.22)
                or age > 6000 or (age > tstop and ret < 0.03)):
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": held.token_amount,
                           "max_slippage_bps": 3000})
            meta.pop(mint, None)
    return orders


def on_batch(state, batch):
    global round_trips, first_slot
    if first_slot is None:
        first_slot = state.slot
    for f in batch.get("fills", []):
        if f.get("side") == "sell" and f.get("status") == "filled":
            round_trips += 1
    for e in batch["events"]:
        mint = e["mint"]
        if e["event"] == "CreateEvent":
            created[mint] = e["slot"]
        elif e["event"] == "TradeEvent":
            curve = state.curves.get(mint)
            if curve is not None:
                h = hist[mint]
                h.append((e["slot"], _price(curve), bool(e.get("is_buy")),
                          int(e.get("sol_amount", 0)) / SOL))
                if len(h) > 300:
                    del h[:150]
    orders = _exits(state, [])
    open_n = state.committed_position_count()
    elapsed_h = (state.slot - first_slot) / 9000.0
    behind = round_trips + open_n < 22 and elapsed_h > 1.0
    desperate = round_trips + open_n < 20 and elapsed_h > 4.0
    free = state.free_cash_lamports()
    for e in batch["events"]:
        if len(orders) >= 16 or open_n >= 5:
            break
        if e["event"] != "TradeEvent":
            continue
        mint = e["mint"]
        if mint in seen or mint in state.positions or mint not in created:
            continue
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        real = curve.real_quote_reserves / SOL
        px = _price(curve)
        if state.slot - created[mint] > 2000 or real > 90 or px / INIT_PRICE > 8:
            continue
        h = hist[mint]
        past = [x for x in h if x[0] <= state.slot - 25]
        if not past or past[-1][1] <= 0:
            continue
        mom = px / past[-1][1] - 1
        flow = sum(x[3] if x[2] else -x[3] for x in h if x[0] > state.slot - 75)
        strong = real >= 20 and mom >= 0.30 and flow >= 1.0
        filler = (behind and real >= 1.5 and mom >= 0.02 and flow > 0) or \
                 (desperate and real >= 1.2 and mom >= -0.05)
        if not (strong or filler):
            continue
        cap = state.max_buy_lamports(mint)
        stake = int(min(0.20 * SOL if strong else 0.025 * SOL, cap))
        if stake < 10_000_000 or free < stake + 200_000:
            continue
        seen.add(mint)
        meta[mint] = {"entry": px, "peak": px, "slot": state.slot,
                      "filler": not strong}
        orders.append({"side": "buy", "mint": mint, "quote_lamports": stake,
                       "max_slippage_bps": 3000})
        free -= stake + 105_000
        open_n += 1
    return orders[:16]


if __name__ == "__main__":
    makefun_bot.run(on_batch)
