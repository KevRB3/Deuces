# Interactive Brokers Python API: getting started

Research notes and a small starter kit for automating Interactive Brokers (IBKR) with Python.
Versions and facts were checked on 2026-12-10. IBKR changes things often, so re-check the links at the bottom before you rely on a detail.

---

## 1. How the pieces fit

```
your Python script  ──TCP socket──▶  TWS or IB Gateway (running, logged in)  ──▶  IBKR servers
   (ibapi / ib_async)                 localhost:7497 (paper) etc.
```

* The **TWS API** doesn't talk to IBKR's servers directly. Your script connects to a copy of **Trader Workstation (TWS)** or **IB Gateway** that is running and logged in on your machine, and that program relays your requests.
* **TWS** is the full trading GUI. Use it while learning, because you can see every order and quote your script produces.
* **IB Gateway** is a lightweight program with no charts. It's better for unattended bots. Moving to it later means changing only the port number.
* Both log you out once a day (you can set it to an automatic restart). Long-running bots have to handle disconnecting and reconnecting.

### Default ports (you can change them in the settings)

| App        | Live | Paper |
|------------|------|-------|
| TWS        | 7496 | 7497  |
| IB Gateway | 4001 | 4002  |

The scripts here default to **7497 (TWS paper)**. Don't rely on the port alone to know you're on paper. Check that the TWS window shows the red "Simulated Trading" banner and that the account ID starts with `DU`.

---

## 2. Choosing a library

| Option | Who maintains it | Status (Dec 2026) | When to use it |
|---|---|---|---|
| **`ibapi`**, the native TWS API | IBKR | Current 10.x. The official download is a zip from IBKR. `ibapi-latest` on PyPI (10.53.1) is a **community** repackaging of the same code | When you want the official, supported path and want to learn the raw request/callback model |
| **`ib_async`** | ib-api-reloaded (community) | 3.1.0, active, needs Python ≥ 3.10 | **Recommended for day-to-day work.** It turns callbacks into plain function calls, returns pandas DataFrames, and supports asyncio |
| `ib_insync` | Original author (deceased) | Frozen at 0.9.86. IBKR itself points users to `ib_async` | Don't start new code on it. `ib_async` is a drop-in successor |
| IBridgePy | IBridgePy (community) | Free and paid editions, Quantopian-style syntax, includes a backtester | If you want a framework rather than a library |
| IbPy | Community | Abandoned (it wraps the old Java API) | Avoid |
| **Client Portal / Web API** | IBKR | REST + WebSocket. Individuals authenticate via the Client Portal Gateway. OAuth is for institutions | When you need HTTP/REST rather than a socket, for example from a cloud function |

> ⚠️ The plain **`ibapi`** package on PyPI is stuck at **9.81 (2019)** and is too old for current TWS builds. Install IBKR's zip or `ibapi-latest` instead.

The blog post you shared describes the native API as having "no errors." In practice it's official and supported, which is different from bug-free. You'll still handle error callbacks, pacing limits and disconnects yourself.

---

## 3. Setup checklist

1. **Open an IBKR account and turn on paper trading.** In Client Portal, go to *Settings → Paper Trading Account*. The paper account gets its own username.
2. **Install TWS** (the "Latest" or "Stable" build) or **IB Gateway** from interactivebrokers.com, and log in with the *paper* username.
3. **Turn on the API in TWS:** *Edit / File → Global Configuration → API → Settings*
   * ☑ **Enable ActiveX and Socket Clients**
   * **Socket port**: 7497 for paper
   * ☑ **Allow connections from localhost only**. Keep this on.
   * ☑ **Read-Only API**. Leave it checked while you learn. Uncheck it only when you want to send paper orders.
   * You have to set these separately for the paper login and the live login.
4. **Python environment** (3.10 or newer):
   ```bash
   cd ibkr
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   To use IBKR's official `ibapi` zip instead of `ibapi-latest`: download the zip, unzip it, `cd IBJts/source/pythonclient`, run `pip install .`, then check with `python -m pip show ibapi`.
5. **Market data.** Paper accounts can share the market data subscriptions of the live account they're linked to. Turn on the sharing option in Client Portal's Paper Trading Account settings. With no subscriptions you can still use **delayed data** (15–20 minutes old) through `reqMarketDataType(3)`. The scripts do this by default (`IB_MKT_DATA_TYPE` in `settings.py`). Historical bars also need data permissions for that instrument.

---

## 4. Starter scripts

Run them in order. Each one is short and commented.

| Script | What it shows | Sends orders? |
|---|---|---|
| `01_connect_native.py` | Raw `EClient`/`EWrapper` pattern: connect, `nextValidId`, server time, accounts | No |
| `02_account_snapshot.py` | `ib_async` read-only connection: net liquidation, cash, P&L, positions | No (`readonly=True`) |
| `03_historical_data.py` | Download bars and save them to `data/*.csv` | No |
| `04_custom_indicator_alert.py` | Custom z-score and RSI computed in pandas, plus a live-quote alert TWS doesn't offer | No |
| `05_paper_order.py` | `whatIfOrder` margin and commission preview. `--transmit` places it, **paper ports only** | Only with `--transmit` on 7497 or 4002 |

```bash
python 01_connect_native.py
python 02_account_snapshot.py
python 03_historical_data.py AAPL --duration "1 Y" --bar "1 day"
python 04_custom_indicator_alert.py AAPL --z 2 --minutes 5
python 05_paper_order.py AAPL BUY 1 --limit 150             # preview only
```

To use different connection settings, set environment variables: `IB_HOST`, `IB_PORT`, `IB_CLIENT_ID`, `IB_MKT_DATA_TYPE`.
Each script running at the same time needs its own `IB_CLIENT_ID`.

---

## 5. Rules and limits to know early

* **Historical-data pacing:** no identical request within 15 s. No 6 or more requests for the same contract, exchange and tick type within 2 s. About 60 requests per 10 min (strictly enforced for bars of 30 s or less). `BID_ASK` requests count double. If you keep breaking these, the API session gets disconnected. Put `sleep` calls in download loops.
* **Message rate:** the API accepts about 50 messages per second by default. Bursts above that get throttled or disconnected.
* **Market data lines:** the number of live tickers you can stream at once is capped, starting at 100 and growing with commissions and equity. Cancel subscriptions you no longer need.
* **Informational "errors":** codes 2104, 2106 and 2158 ("market data farm connection is OK") show up on every connect. They're harmless.
* **The `error()` callback signature changed** in ibapi 10.3x (it gained `errorTime`). Tutorials written for 9.x will break. `01_connect_native.py` uses the current signature.
* **Licensing:** IBKR's API source is covered by the *TWS API Non-Commercial License*. Talk to IBKR before building a commercial product on it.

---

## 6. Suggested learning path

1. Get `01` and `02` connecting to a paper TWS. Most early problems are settings: the API checkbox, the port, or the client ID.
2. Build a dataset with `03` and do your research and backtests offline in pandas or R. This repo's R and Rmd workflow works on the CSVs too.
3. Prototype signals and alerts with `04`. Change `alert()` to send email, Slack or a phone push.
4. Paper-trade with `05` and log every fill. Run it for weeks before you think about a live port.
5. Harden for production: switch to IB Gateway, add reconnect logic (`ib_async` has `IBC`/`Watchdog` helpers), structured logging, and position and loss limits.

---

## 7. Related: IBKR connector in Claude

This workspace also has an **Interactive Brokers MCP connector** set up. Through it, Claude can read balances, positions and quotes, run screeners, and manage watchlists and alerts on your account without any local TWS. It's useful for ad-hoc questions. The socket API above is what you'd use for your own automated code.

---

## Sources

* IBKR TWS API docs: https://www.interactivebrokers.com/docs/tws-api/ (legacy: https://interactivebrokers.github.io/tws-api/)
* Installing the Python client and checking the install: https://www.interactivebrokers.com/docs/tws-api/doc/download-the-tws-api/unique-configurations/updating-the-python-interpreter
* TWS API settings and ports: https://www.interactivebrokers.com/campus/trading-lessons/installing-configuring-tws-for-the-api/ · https://interactivebrokers.github.io/tws-api/initial_setup.html
* Historical data limits: https://interactivebrokers.github.io/tws-api/historical_limitations.html · https://www.interactivebrokers.com/docs/tws-api/doc/pacing-limitations
* IBKR on ib_insync → ib_async: https://www.interactivebrokers.com/docs/tws-api/doc/third-party-api-platforms/non-standard-tws-api-languages-and-packages/ib-insync-and-ib-async
* ib_async: https://github.com/ib-api-reloaded/ib_async · https://pypi.org/project/ib_async/
* ibapi-latest (community repackaging): https://pypi.org/project/ibapi-latest/
* Web API / OAuth: https://www.interactivebrokers.com/docs/web-api/introduction
* IBridgePy features: https://ibridgepy-portal.herokuapp.com/features-of-ibridgepy/
