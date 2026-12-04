"""Deterministic, standard-library-only BTC ledger trading bot."""

import json
import math
import sys
from collections import deque
from dataclasses import dataclass, field


UNIT = 10**12
STEP = 900_000
ASSETS = ("ETH", "SOL", "RAY")
MAX_OPEN_POSITIONS = 2
ENTRY_EMA_GAP = 0.006
ENTRY_MOMENTUM_PER_MILLE = 3
TRAILING_STOP_PERCENT = 5
POST_SELL_COOLDOWN_STEPS = 32


@dataclass
class Market:
    closes: deque = field(default_factory=lambda: deque(maxlen=5))
    fast: float = 0.0
    slow: float = 0.0
    anchor: int = 0
    count: int = 0
    confirmed: int = 0
    last_t: int | None = None
    close: int = 0
    quantity: int = 0
    cost: int = 0
    position_peak: int = 0
    cooldown_until: int = 0
    # Pending orders freeze the engine's decision-time spend / quantity.
    pending: dict | None = None


class Bot:
    def __init__(self):
        self.markets = {asset: Market() for asset in ASSETS}
        self.cash = UNIT
        self.peak = UNIT
        self.brake_peak = UNIT
        self.braking = False
        self.brake_until = 0

    def equity(self):
        return self.cash + sum(
            m.quantity * m.close // UNIT for m in self.markets.values()
        )

    def reserved(self):
        return sum(
            m.pending["spend"]
            for m in self.markets.values()
            if m.pending and m.pending["side"] == "buy"
        )

    def settle(self, m, t, opening):
        order = m.pending
        if order is None or t < order["t"] + STEP:
            return
        m.pending = None
        if t != order["t"] + STEP:
            return  # The expected candle was missing: engine rejects the order.
        if order["side"] == "buy":
            spend = order["spend"]
            if spend > self.cash:
                return
            m.quantity = (spend * 9970 // 10000) * UNIT // opening
            self.cash -= spend
            m.cost = spend
            m.position_peak = opening if m.quantity else 0
        else:
            sold = min(m.quantity, order["quantity"])
            self.cash += (sold * opening // UNIT) * 9970 // 10000
            m.quantity -= sold
            if not m.quantity:
                m.cost = 0
                m.position_peak = 0
            m.cooldown_until = t + POST_SELL_COOLDOWN_STEPS * STEP

    def decide(self, line):
        # Validate before mutating state. Malformed input receives one hold.
        asset, t = line["asset"], line["t"]
        if asset not in self.markets or type(t) is not int:
            return {"action": "hold"}
        prices = []
        for key in ("open", "high", "low", "close"):
            value = line[key]
            if not isinstance(value, str) or not value.isascii() or not value.isdigit():
                return {"action": "hold"}
            price = int(value)
            if price <= 0:
                return {"action": "hold"}
            prices.append(price)
        opening, high, low, close = prices
        if low > min(opening, close) or high < max(opening, close) or low > high:
            return {"action": "hold"}
        m = self.markets[asset]
        if m.last_t is not None and t <= m.last_t:
            return {"action": "hold"}

        self.settle(m, t, opening)
        contiguous = m.last_t is None or t == m.last_t + STEP
        if not contiguous:
            # Missing observations cannot count as consecutive confirmations.
            m.closes.clear()
            m.confirmed = 0
            m.count = 0
            m.anchor = 0
        previous = m.closes[-1] if m.closes else close
        if not m.anchor:
            m.anchor = close
            m.fast = m.slow = 0.0
        log_price = math.log(close) - math.log(m.anchor)
        m.fast += (2.0 / 9.0) * (log_price - m.fast)
        m.slow += (2.0 / 33.0) * (log_price - m.slow)
        momentum_up = (len(m.closes) >= 4 and
                       close * 1000 > m.closes[-4] * (1000 + ENTRY_MOMENTUM_PER_MILLE))
        # An outsized upward candle resets confirmation instead of inviting entry.
        calm = close * 1000 <= previous * 1025
        trend = m.fast - m.slow > ENTRY_EMA_GAP and momentum_up and calm
        m.confirmed = m.confirmed + 1 if trend else 0
        m.closes.append(close)
        m.count += 1
        m.close = close
        m.last_t = t
        if m.quantity:
            m.position_peak = max(m.position_peak, close)

        equity = self.equity()
        self.peak = max(self.peak, equity)
        self.brake_peak = max(self.brake_peak, equity)
        if not self.braking and equity * 10000 < self.brake_peak * 9850:
            self.braking = True
            self.brake_until = t + 8 * STEP

        flat = not any(x.quantity or x.pending for x in self.markets.values())
        if self.braking and flat and t >= self.brake_until and m.confirmed >= 3:
            self.braking = False
            # A new risk episode starts only after liquidation and renewed trend.
            self.brake_peak = equity

        if m.pending:
            return {"action": "hold"}
        if m.quantity:
            stop = close * 100 <= m.position_peak * (100 - TRAILING_STOP_PERCENT)
            if self.braking or m.fast < m.slow or stop:
                # pct=100 refers to total equity, so it liquidates this position.
                m.pending = {"side": "sell", "t": t, "quantity": m.quantity}
                m.confirmed = 0
                return {"action": "sell", "pct": 100}
            return {"action": "hold"}

        if self.braking or t < m.cooldown_until or m.count < 8 or m.confirmed < 3:
            return {"action": "hold"}
        open_positions = sum(x.quantity > 0 or
                             (x.pending is not None and x.pending["side"] == "buy")
                             for x in self.markets.values())
        if open_positions >= MAX_OPEN_POSITIONS:
            return {"action": "hold"}
        # Avoid accumulating correlated exposure while another entry loses >1%.
        if any(x.quantity and (x.quantity * x.close // UNIT) * 100 < x.cost * 99
               for x in self.markets.values()):
            return {"action": "hold"}
        spend = equity * 30 // 100
        reserved = self.reserved()
        invested = equity - self.cash
        if (spend <= 0 or spend > self.cash - reserved
                or (invested + reserved + spend) * 100 > equity * 65):
            return {"action": "hold"}
        m.pending = {"side": "buy", "t": t, "spend": spend}
        return {"action": "buy", "pct": 30}


def main():
    bot = Bot()
    for raw in sys.stdin.buffer:
        decision = {"action": "hold"}
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                decision = bot.decide(parsed)
        except Exception:
            # Keep malformed input and arithmetic errors off stdout/stderr.
            pass
        print(json.dumps(decision, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
