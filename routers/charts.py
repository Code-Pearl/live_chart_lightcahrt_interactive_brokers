import asyncio
import json
import math

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from ib_async import IB, RealTimeBar, Stock
from sse_starlette.sse import EventSourceResponse

from dependencies import get_ib

router = APIRouter()
templates = Jinja2Templates(directory="templates")


class ChartState:
    """Tracks the single active real-time subscription and its in-progress candle."""

    def __init__(self):
        self.current_ticker = None
        self.current_symbol: str | None = None
        self.current_minute: int | None = None
        self.current_ohlc: dict | None = None
        self.latest_tick: dict | None = None
        self.last_sent: dict | None = None


chart_state = ChartState()


@router.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/history")
async def get_history(symbol: str, ib: IB = Depends(get_ib)):
    """1 day of 1-minute historical bars for a symbol."""
    contract = Stock(symbol.upper(), "SMART", "USD")
    qualified = await ib.qualifyContractsAsync(contract)
    if not qualified:
        return {"status": "error", "message": f"Could not qualify symbol {symbol}"}

    bars = await ib.reqHistoricalDataAsync(
        qualified[0],
        endDateTime="",
        durationStr="1 D",
        barSizeSetting="1 min",
        whatToShow="TRADES",
        useRTH=True,
        formatDate=2,  # UTC datetime objects
    )

    return [
        {
            "time": int(bar.date.timestamp()),
            "open": bar.open,
            "high": bar.high,
            "low": bar.low,
            "close": bar.close,
        }
        for bar in bars
    ]


@router.post("/subscribe")
async def subscribe(request: Request, ib: IB = Depends(get_ib)):
    """Start streaming real-time 5s bars for a symbol, aggregated into 1-minute candles."""
    global chart_state

    data = await request.json()
    symbol = data.get("symbol", "").upper()
    if not symbol:
        return {"status": "error", "message": "No symbol provided"}

    contract = Stock(symbol, "SMART", "USD")
    qualified = await ib.qualifyContractsAsync(contract)
    if not qualified:
        return {"status": "error", "message": f"Could not qualify {symbol}"}

    # Cancel any existing subscription before starting a new one
    if chart_state.current_ticker is not None:
        try:
            ib.cancelRealTimeBars(chart_state.current_ticker)
        except Exception:
            pass

    chart_state.current_symbol = symbol
    chart_state.current_minute = None
    chart_state.current_ohlc = None
    chart_state.latest_tick = None
    chart_state.last_sent = None

    chart_state.current_ticker = ib.reqRealTimeBars(
        qualified[0],
        barSize=5,
        whatToShow="TRADES",
        useRTH=True,
    )

    def on_bar(bars: list[RealTimeBar], hasNewBar: bool):
        if not bars:
            return
        bar = bars[-1]
        timestamp = int(bar.time.timestamp())
        minute_bucket = math.floor(timestamp / 60) * 60

        if chart_state.current_minute is None or minute_bucket != chart_state.current_minute:
            # New minute candle begins (finalizing the previous one implicitly)
            chart_state.current_minute = minute_bucket
            chart_state.current_ohlc = {
                "time": minute_bucket,
                "open": bar.open_,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
            }
        else:
            chart_state.current_ohlc["high"] = max(chart_state.current_ohlc["high"], bar.high)
            chart_state.current_ohlc["low"] = min(chart_state.current_ohlc["low"], bar.low)
            chart_state.current_ohlc["close"] = bar.close

        chart_state.latest_tick = chart_state.current_ohlc.copy()

    chart_state.current_ticker.updateEvent += on_bar

    return {"status": "ok", "symbol": symbol}


@router.get("/stream")
async def stream(request: Request):
    """SSE stream: pushes the in-progress candle to the browser whenever it changes."""

    async def event_generator():
        while True:
            if await request.is_disconnected():
                break

            tick = chart_state.latest_tick
            if tick is not None and tick != chart_state.last_sent:
                chart_state.last_sent = tick.copy()
                yield {"event": "candle", "data": json.dumps(tick)}

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
