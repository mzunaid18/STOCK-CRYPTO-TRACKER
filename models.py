from datetime import datetime

from extensions import db


class WatchlistItem(db.Model):
    """A single stock or crypto asset a user is tracking."""

    __tablename__ = "watchlist_items"

    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(32), nullable=False)          # e.g. "RELIANCE.NS", "AAPL" or "bitcoin"
    display_symbol = db.Column(db.String(32), nullable=False)  # e.g. "RELIANCE", "AAPL" or "BTC"
    name = db.Column(db.String(128), nullable=False)           # e.g. "Reliance Industries" or "Bitcoin"
    asset_type = db.Column(db.String(16), nullable=False)      # "stock" | "crypto"
    market = db.Column(db.String(8), nullable=False, default="US")  # "IN" | "US" | "CRYPTO"
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("symbol", "asset_type", name="uq_symbol_asset_type"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "symbol": self.symbol,
            "display_symbol": self.display_symbol,
            "name": self.name,
            "asset_type": self.asset_type,
            "market": self.market,
            "added_at": self.added_at.isoformat() if self.added_at else None,
        }

    def __repr__(self):
        return f"<WatchlistItem {self.display_symbol} ({self.asset_type})>"
