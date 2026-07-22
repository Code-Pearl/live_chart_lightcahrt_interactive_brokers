"""
Shared dependency injection for FastAPI routers.
Holds the single, app-wide connection to TWS / IB Gateway.
"""

from typing import Optional
from ib_async import IB

_ib_instance: Optional[IB] = None


def get_ib() -> IB:
    """FastAPI dependency: returns the shared IB connection."""
    if _ib_instance is None or not _ib_instance.isConnected():
        raise RuntimeError(
            "IB is not connected. Make sure TWS or IB Gateway is running, "
            "the API is enabled, and the app has finished starting up."
        )
    return _ib_instance


def set_ib_instance(ib: IB) -> None:
    global _ib_instance
    _ib_instance = ib
