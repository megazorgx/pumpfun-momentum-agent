import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bot

# Momentum-filtered sniper: unlike the equal-weight baseline, only buy
# coins whose real quote reserves have at least doubled since creation
# with several trades behind them (someone else is already buying),
# stake larger (0.1 SOL), and take profit at 2.5x / cut at 0.4x
# instead of holding every coin to zero like the baseline.

STAKE = makefun_bot.LAMPORTS_PER_SOL // 10
MIN_BUY = makefun_bot.LAMPORTS_PER_SOL // 200

first_reserves = {}
first_slot = {}
peak_ratio = {}
decided = set()


def on_batch(state, batch):
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    slots = caps["max_open_positions"] - state.committed_position_count()
    orders = []

    # exits first
    for mint, holding in list(state.positions.items()):
        curve = state.curves.get(mint)
        if curve is None or curve.complete or curve.virtual_token_reserves == 0:
            continue
        value = holding.token_amount * curve.virtual_quote_reserves // curve.virtual_token_reserves
        ratio = value / holding.cost_lamports if holding.cost_lamports else 0
        peak_ratio[mint] = max(peak_ratio.get(mint, 0), ratio)
        trailing = peak_ratio[mint] >= 2 and ratio <= peak_ratio[mint] * 0.6
        if trailing or ratio <= 0.5:
            if len(orders) < caps["max_orders_per_batch"]:
                orders.append({"side": "sell", "mint": mint, "token_amount": holding.token_amount, "max_slippage_bps": 10000})

    for e in batch["events"]:
        mint = e["mint"]
        curve = state.curves.get(mint)
        if curve is None:
            continue
        if mint not in first_reserves and curve.real_quote_reserves > 0:
            first_reserves[mint] = curve.real_quote_reserves
            first_slot[mint] = state.slot
        if mint in decided or mint in state.positions or curve.complete:
            continue
        base = first_reserves.get(mint, 0)
        age = state.slot - first_slot.get(mint, state.slot)
        velocity = (curve.real_quote_reserves - base) / max(age, 1)
        if base == 0 or curve.real_quote_reserves < base * 4 or curve.trades < 15 or velocity < base / 50:
            continue
        cap = state.max_buy_lamports(mint)
        if cap < MIN_BUY:
            continue
        decided.add(mint)
        amount = min(cap, STAKE)
        if len(orders) >= caps["max_orders_per_batch"] or slots <= 0 or free < amount + tx:
            continue
        orders.append({"side": "buy", "mint": mint, "quote_lamports": amount, "max_slippage_bps": 10000})
        free -= amount + tx
        slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
