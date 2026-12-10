"""Step 4 - a custom indicator + alert TWS doesn't offer out of the box.

Pulls daily bars, computes a 20-day z-score of the close and RSI(14) with
pandas, then streams quotes and prints an alert when the live price is more
than N standard deviations from the 20-day mean. Swap `alert()` for email,
Slack, a phone push, etc.

    python 04_custom_indicator_alert.py AAPL --z 2.0
"""
import argparse

import pandas as pd
from ib_async import IB, Stock, util

from settings import CLIENT_ID, HOST, MARKET_DATA_TYPE, PORT


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def alert(msg: str):
    print(f"*** ALERT: {msg}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("symbol")
    p.add_argument("--z", type=float, default=2.0)
    p.add_argument("--minutes", type=float, default=5, help="how long to watch")
    args = p.parse_args()

    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=True)
    ib.reqMarketDataType(MARKET_DATA_TYPE)
    contract = Stock(args.symbol, "SMART", "USD")
    ib.qualifyContracts(contract)

    df = util.df(ib.reqHistoricalData(contract, "", "6 M", "1 day", "TRADES", True))
    mean20 = df["close"].rolling(20).mean().iloc[-1]
    std20 = df["close"].rolling(20).std().iloc[-1]
    print(f"{args.symbol}: 20d mean={mean20:.2f} std={std20:.2f} RSI14={rsi(df['close']).iloc[-1]:.1f}")

    ticker = ib.reqMktData(contract)
    last_state = None

    def on_update(t):
        price = t.marketPrice()
        if price != price:  # NaN until first tick arrives
            return
        z = (price - mean20) / std20
        state = "high" if z > args.z else "low" if z < -args.z else None
        nonlocal last_state
        if state and state != last_state:
            alert(f"{args.symbol} {price:.2f} is {z:+.2f} sd from its 20d mean")
        last_state = state

    ticker.updateEvent += on_update
    ib.sleep(args.minutes * 60)   # ib.sleep keeps the event loop running
    ib.cancelMktData(contract)
    ib.disconnect()


if __name__ == "__main__":
    main()
