import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base application configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'market_pulse.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # External API endpoints (no keys required for the endpoints we use)
    COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"

    # How long to cache external API responses, in seconds
    QUOTE_CACHE_TTL = 30
    CHART_CACHE_TTL = 300
    COIN_LIST_CACHE_TTL = 3600
