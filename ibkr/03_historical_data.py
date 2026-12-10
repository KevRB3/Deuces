"""Step 3 - download historical bars to CSV with ib_async.

    python 03_historical_data.py AAPL --duration "1 Y" --bar "1 day"
    python 03_historical_data.py SPY --duration "5 D" --bar "5 mins"

Pacing (IBKR limits): no identical request within 15 s, no 6+ requests for the
same contract within 2 s, and ~60 requests per 10 min for small (<=30 s) bars.
Repeated violations can get the API session disconnected, so loops should
sleep between requests.
"""
import argparse
from pathlib import Path

from ib_async import IB, Stock, util

from settings import CLIENT_ID, HOST, MARKET_DATA_TYPE, PORT


def main():
    p = argparse.ArgumentParser()
    p.add_argument("symbol")
    p.add_argument("--exchange", default="SMART")
    p.add_argument("--currency", default="USD")
    p.add_argument("--duration", default="1 Y", help='e.g. "30 D", "6 M", "1 Y"')
    p.add_argument("--bar", default="1 day", help='e.g. "1 min", "5 mins", "1 hour", "1 day"')
    p.add_argument("--what", default="TRADES", help="TRADES, MIDPOINT, BID, ASK, ADJUSTED_LAST ...")
    p.add_argument("--all-hours", action="store_true", help="include pre/post-market bars")
    args = p.parse_args()

    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=True)
    ib.reqMarketDataType(MARKET_DATA_TYPE)

    contract = Stock(args.symbol, args.exchange, args.currency)
    if not ib.qualifyContracts(contract):
        raise SystemExit(f"Could not resolve contract for {args.symbol}")

    bars = ib.reqHistoricalData(
        contract,
        endDateTime="",               # "" = now
        durationStr=args.duration,
        barSizeSetting=args.bar,
        whatToShow=args.what,
        useRTH=not args.all_hours,
        formatDate=1,
    )
    ib.disconnect()

    df = util.df(bars)
    if df is None or df.empty:
        raise SystemExit("No data returned (check market-data permissions / error messages above).")

    out = Path("data") / f"{args.symbol}_{args.bar.replace(' ', '')}_{args.duration.replace(' ', '')}.csv"
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    print(df.tail())
    print(f"\nSaved {len(df)} bars to {out}")


if __name__ == "__main__":
    main()
