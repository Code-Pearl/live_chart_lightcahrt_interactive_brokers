from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from ib_async import IB

import dependencies
from routers import charts, scanner

# ---------------------------------------------------------------------------
# Connection settings for TWS Paper Trading
# TWS Paper Trading default API port is 7497 (Gateway paper = 4002).
# Change these if your setup differs (File > Global Configuration > API > Settings
# in TWS - make sure "Enable ActiveX and Socket Clients" is checked).
# ---------------------------------------------------------------------------
IB_HOST = "127.0.0.1"
IB_PORT = 7497
IB_CLIENT_ID = 1

ib = IB()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await ib.connectAsync(IB_HOST, IB_PORT, clientId=IB_CLIENT_ID)
        print(f"Connected to IBKR at {IB_HOST}:{IB_PORT}")
        dependencies.set_ib_instance(ib)
        yield
    finally:
        print("Disconnecting from IBKR")
        ib.disconnect()


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(charts.router)
app.include_router(scanner.router)
