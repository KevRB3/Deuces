"""Step 2 - read-only account snapshot with ib_async.

Connects with readonly=True so no order can be sent from this script, then
prints key account values and open positions.

    python 02_account_snapshot.py
"""
from ib_async import IB, util

from settings import CLIENT_ID, HOST, PORT, is_paper_port

KEYS = {"NetLiquidation", "TotalCashValue", "BuyingPower", "AvailableFunds",
        "UnrealizedPnL", "RealizedPnL"}


def main():
    ib = IB()
    ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=True)
    print(f"Connected to {'PAPER' if is_paper_port() else 'LIVE?'} port {PORT}; "
          f"accounts: {ib.managedAccounts()}")

    summary = [v for v in ib.accountSummary() if v.tag in KEYS]
    for v in summary:
        print(f"{v.account:>10}  {v.tag:<16} {v.value:>16} {v.currency}")

    positions = ib.positions()
    if positions:
        print(util.df(positions)[["account", "contract", "position", "avgCost"]])
    else:
        print("No open positions.")
    ib.disconnect()


if __name__ == "__main__":
    main()
