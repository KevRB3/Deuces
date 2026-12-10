"""Shared connection settings for the starter scripts.

Override any value with an environment variable, e.g.
    IB_PORT=4002 python 02_account_snapshot.py
"""
import os

# Default socket ports (all configurable inside TWS / Gateway):
#   TWS live 7496 | TWS paper 7497 | Gateway live 4001 | Gateway paper 4002
PAPER_PORTS = {7497, 4002}
LIVE_PORTS = {7496, 4001}

HOST = os.getenv("IB_HOST", "127.0.0.1")
PORT = int(os.getenv("IB_PORT", "7497"))          # paper TWS by default
CLIENT_ID = int(os.getenv("IB_CLIENT_ID", "1"))   # each concurrent script needs its own id

# Market data type: 1=live, 2=frozen, 3=delayed, 4=delayed-frozen.
# 3 works without paid subscriptions (15-20 min delayed) - good for learning.
MARKET_DATA_TYPE = int(os.getenv("IB_MKT_DATA_TYPE", "3"))


def is_paper_port(port: int = PORT) -> bool:
    return port in PAPER_PORTS
