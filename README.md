# IBKR Live Chart + Scanner 
## based on the articles of Part Time Larry - https://hackingthemarkets.com/ -  https://www.youtube.com/@parttimelarry  

A self-contained FastAPI app that connects to your **TWS Paper Trading** session and shows:

1. A real-time candlestick chart (TradingView Lightweight Charts) — historical bars + live 1-minute candles streamed via Server-Sent Events (SSE)
2. A market scanner (unusual volume, most active, top gainers/losers, with price/volume/market-cap filters) — click any result to load it into the chart

No TradingView subscription, webhooks, or public tunnel (ngrok) required — everything runs locally against your TWS API.

## 1. One-time TWS setup

1. Open **TWS**, log into your **paper trading** account.
2. Go to `File > Global Configuration > API > Settings`.
3. Check **"Enable ActiveX and Socket Clients"**.
4. Uncheck **"Read-Only API"** if you ever want to place orders later (not needed for charts/scanner).
5. Confirm the **Socket port** is `7497` (TWS paper default). If yours differs, edit `IB_PORT` in `main.py`.
6. Add `127.0.0.1` to **Trusted IPs** if prompted.
7. Leave TWS running and logged in — the app connects to it, it doesn't replace it.

## 2. Install & run

```bash
cd ibkr-live-chart
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload --port 8000
```

Then open **http://localhost:8000** in your browser.

- The chart page defaults to `SPY`. Type any symbol and click **Load Chart**.
- The scanner page is at **http://localhost:8000/scanner** — runs "Unusual Volume" automatically on load. Click any result card to jump straight to its live chart.

## Notes / limitations

- Only one live chart subscription is active at a time (matches the single-user local-app design of the tutorials this is based on). Loading a new symbol cancels the old real-time subscription.
- Market data requires an active IBKR market data subscription for the relevant exchange (paper accounts typically get delayed or the same entitlements as your live account, depending on your IBKR market data subscriptions).
- Scanner requires `STK.US.MAJOR` scan permissions, which are included with a standard IBKR account.
- If you see "IB is not connected" errors, make sure TWS is running, logged in, and the API is enabled *before* starting `uvicorn` (the app connects once on startup).

## Extending this later (all optional, all free)

- **Multiple simultaneous chart subscriptions** (one client per symbol instead of one global stream) — useful if you want several charts open in tabs at once.
- **Order entry** directly from the chart using `ib.placeOrder()` — no webhook needed since you're driving it yourself instead of TradingView.
- **Finviz thumbnail images** on scanner cards (the original tutorial series uses these) — skipped here to keep the app dependency-free of external image scraping, but easy to add back with an `<img>` tag pointing at Finviz's public chart endpoint.
- **A trade log page** — only useful once you add your own order-entry endpoint (the original tutorial's version was purely to log trades coming from TradingView webhooks, which you don't need).
