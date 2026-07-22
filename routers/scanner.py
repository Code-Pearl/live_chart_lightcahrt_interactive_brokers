import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from ib_async import IB, ScannerSubscription

from dependencies import get_ib

router = APIRouter(prefix="/scanner", tags=["scanner"])
templates = Jinja2Templates(directory="templates")


@router.get("", response_class=HTMLResponse)
def scanner_page(request: Request):
    return templates.TemplateResponse("scanner.html", {"request": request})


@router.post("")
async def run_scanner(request: Request, ib: IB = Depends(get_ib)):
    try:
        data = await request.json()
        scan_type = data.get("scan_type") or "HOT_BY_VOLUME"
        min_price = data.get("min_price")
        min_volume = data.get("min_volume")
        min_market_cap = data.get("min_market_cap")

        subscription = ScannerSubscription()
        subscription.instrument = "STK"
        subscription.locationCode = "STK.US.MAJOR"
        subscription.stockTypeFilter = "ALL"
        subscription.scanCode = scan_type

        if min_price:
            subscription.abovePrice = float(min_price)
        if min_volume:
            subscription.aboveVolume = int(min_volume)
        if min_market_cap:
            subscription.marketCapAbove = float(min_market_cap)  # in millions

        try:
            scan_data = await asyncio.wait_for(
                ib.reqScannerDataAsync(subscription), timeout=30.0
            )
        except asyncio.TimeoutError:
            return {"status": "error", "message": "Scanner request timed out"}

        if not scan_data:
            return {"status": "ok", "results": []}

        results = []
        for item in scan_data:
            contract = None
            if getattr(item, "contractDetails", None):
                contract = item.contractDetails.contract
            elif getattr(item, "contract", None):
                contract = item.contract
            if contract is None:
                continue
            results.append(
                {
                    "symbol": contract.symbol,
                    "exchange": contract.primaryExchange or contract.exchange,
                    "currency": contract.currency,
                }
            )

        return {"status": "ok", "results": results}

    except Exception as e:
        return {"status": "error", "message": str(e)}
