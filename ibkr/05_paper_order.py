"""Step 5 - orders, safely.

By default this only runs a *what-if* check (margin/commission preview); no
order is transmitted. Pass --transmit to actually place the order, which is
refused unless you are connected to a paper-trading port.

    python 05_paper_order.py AAPL BUY 1 --limit 150          # preview only
    python 05_paper_order.py AAPL BUY 1 --limit 150 --transmit

Note: TWS's "Read-Only API" setting must be unchecked for orders to work.
"""
import argparse

from ib_async import IB, LimitOrder, MarketOrder, Stock

from settings import CLIENT_ID, HOST, PORT, is_paper_port


def main():
    p = argparse.ArgumentParser()
    p.add_argument("symbol")
    p.add_argument("action", choices=["BUY", "SELL"])
    p.add_argument("quantity", type=float)
    p.add_argument("--limit", type=float, help="limit price; omit for a market order")
    p.add_argument("--transmit", action="store_true", help="really place it (paper only)")
    args = p.parse_args()

    if args.transmit and not is_paper_port():
        raise SystemExit(f"Refusing to transmit: port {PORT} is not a paper-trading port.")

    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID)
    contract = Stock(args.symbol, "SMART", "USD")
    ib.qualifyContracts(contract)

    order = (LimitOrder(args.action, args.quantity, args.limit) if args.limit
             else MarketOrder(args.action, args.quantity))

    state = ib.whatIfOrder(contract, order)
    print(f"What-if: init margin change={state.initMarginChange} "
          f"commission={state.commissionAndFees} {state.commissionCurrency}")

    if args.transmit:
        trade = ib.placeOrder(contract, order)
        ib.sleep(2)
        print(f"Order {trade.order.orderId} status: {trade.orderStatus.status}")
        for entry in trade.log:
            print(f"  {entry.time:%H:%M:%S} {entry.status} {entry.message}")
    ib.disconnect()


if __name__ == "__main__":
    main()
