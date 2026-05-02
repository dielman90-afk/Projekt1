from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    live_trading: bool = False
    confirm_pin: str = "1234"

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    alpaca_api_key: str = ""
    alpaca_api_secret: str = ""
    alpaca_paper: bool = True

    ccxt_exchange: str = "binance"
    ccxt_api_key: str = ""
    ccxt_api_secret: str = ""
    ccxt_sandbox: bool = True

    metals_api_key: str = ""
    metals_provider: str = "metals_dev"

    tv_webhook_secret: str = "change-me"

    max_order_pct_nav: float = 2.0
    max_orders_per_day: int = 10

    database_url: str = "sqlite:///./projekt1.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
