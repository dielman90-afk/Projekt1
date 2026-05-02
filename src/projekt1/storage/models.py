from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, create_engine, Session

from projekt1.config import get_settings


class Signal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    signal_key: str = Field(index=True, unique=True)  # hash(symbol+tf+bar+strategy)
    symbol: str
    asset_class: str  # stock | crypto | metal
    timeframe: str
    strategy: str
    side: str  # long_entry | long_exit
    bar_time: datetime
    price: float
    stop: Optional[float] = None
    take: Optional[float] = None
    size_pct_nav: float = 1.0
    status: str = "new"  # new | notified | confirmed | rejected | executed | failed
    payload_json: str = "{}"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    signal_id: int = Field(foreign_key="signal.id", index=True)
    venue: str  # alpaca | ccxt:<exchange>
    client_order_id: str = Field(index=True, unique=True)
    symbol: str
    side: str  # buy | sell
    qty: float
    type: str = "market"
    status: str = "submitted"  # submitted | filled | rejected | cancelled
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
    raw_response: str = "{}"


class Fill(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="order.id", index=True)
    qty: float
    price: float
    fee: float = 0.0
    filled_at: datetime = Field(default_factory=datetime.utcnow)


class Position(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True)
    asset_class: str
    qty: float = 0.0
    avg_price: float = 0.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)


_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = create_engine(get_settings().database_url, echo=False)
    return _engine


def init_db() -> None:
    SQLModel.metadata.create_all(engine())


def get_session() -> Session:
    return Session(engine())
