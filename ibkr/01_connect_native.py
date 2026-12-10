"""Step 1 - prove the connection works using IB's *native* API (ibapi).

This shows the raw request/callback pattern every other library wraps:
  * EClient sends requests to TWS/Gateway over a TCP socket.
  * EWrapper receives answers as callbacks on a background reader thread.

Run with TWS or IB Gateway open and logged in (paper account recommended):
    python 01_connect_native.py
"""
import threading
import time

from ibapi.client import EClient
from ibapi.wrapper import EWrapper

from settings import CLIENT_ID, HOST, PORT

# Informational codes TWS sends on every connect (market-data farm status etc.).
INFO_CODES = {2104, 2106, 2107, 2108, 2158}


class App(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.ready = threading.Event()

    # Called once after connect: TWS hands over the next usable order id.
    def nextValidId(self, orderId: int):
        print(f"Connected. Next valid order id: {orderId}")
        self.reqCurrentTime()
        self.reqManagedAccts()

    def managedAccounts(self, accountsList: str):
        print(f"Accounts on this login: {accountsList}")

    def currentTime(self, time_: int):
        print(f"TWS server time (epoch): {time_}")
        self.ready.set()

    # Signature for ibapi 10.3x+ (errorTime was added). Older 9.x/10.1x
    # versions omit errorTime - one reason to keep ibapi and TWS current.
    def error(self, reqId, errorTime, errorCode, errorString, advancedOrderRejectJson=""):
        level = "info" if errorCode in INFO_CODES else "error"
        print(f"[{level}] reqId={reqId} code={errorCode}: {errorString}")


def main():
    app = App()
    app.connect(HOST, PORT, CLIENT_ID)
    if not app.isConnected():
        raise SystemExit(
            f"Could not connect to {HOST}:{PORT}. Is TWS/Gateway running with "
            "'Enable ActiveX and Socket Clients' checked and the port matching?"
        )
    # The message loop must run on its own thread.
    threading.Thread(target=app.run, daemon=True).start()
    if not app.ready.wait(timeout=10):
        print("Timed out waiting for a response from TWS.")
    time.sleep(0.5)
    app.disconnect()


if __name__ == "__main__":
    main()
