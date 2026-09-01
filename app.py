import logging

from flask import Flask, jsonify, redirect, render_template, request, url_for

from config import Config
from extensions import db
from models import WatchlistItem
from services import crypto, stocks

logging.basicConfig(level=logging.INFO)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    register_routes(app)
    register_error_handlers(app)
    register_template_helpers(app)
    return app


def register_template_helpers(app):
    @app.template_filter("money")
    def format_money(value, currency="USD"):
        if value is None or str(value) == "Undefined":
            return "—"
        try:
            value = float(value)
        except (ValueError, TypeError):
            return "—"
        symbol = "₹" if currency == "INR" else "$"
        if abs(value) >= 1:
            return f"{symbol}{value:,.2f}"
        return f"{symbol}{value:,.6f}"

    @app.template_filter("compact")
    def format_compact(value):
        """Format a large number compactly, e.g. 2_500_000_000 -> '2.50B'."""
        if value is None or str(value) == "Undefined":
            return "—"
        try:
            value = float(value)
        except (ValueError, TypeError):
            return "—"
        for divisor, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
            if abs(value) >= divisor:
                return f"{value / divisor:,.2f}{suffix}"
        return f"{value:,.0f}"

    @app.template_filter("compact_money")
    def format_compact_money(value, currency="USD"):
        if value is None:
            return "—"
        symbol = "₹" if currency == "INR" else "$"
        return f"{symbol}{format_compact(value)}"


def register_routes(app):

    @app.route("/")
    def dashboard():
        watchlist = WatchlistItem.query.order_by(WatchlistItem.added_at.desc()).all()

        stock_symbols = [w.symbol for w in watchlist if w.asset_type == "stock"]
        crypto_ids = [w.symbol for w in watchlist if w.asset_type == "crypto"]

        stock_quotes = {q["symbol"]: q for q in stocks.get_quotes(stock_symbols)}
        crypto_quotes = {q["id"]: q for q in crypto.get_quotes(crypto_ids)}

        rows_in, rows_us, rows_crypto = [], [], []
        for item in watchlist:
            quote = stock_quotes.get(item.symbol) if item.asset_type == "stock" else crypto_quotes.get(item.symbol)
            row = {"item": item, "quote": quote}
            if item.market == "IN":
                rows_in.append(row)
            elif item.market == "CRYPTO":
                rows_crypto.append(row)
            else:
                rows_us.append(row)

        trending_us = stocks.get_quotes([t["symbol"] for t in stocks.POPULAR_TICKERS[:5]])
        trending_in = stocks.get_quotes([t["symbol"] for t in stocks.POPULAR_INDIAN_TICKERS[:5]])
        trending_crypto = crypto.get_quotes([c["id"] for c in crypto.POPULAR_COINS])

        return render_template(
            "dashboard.html",
            rows_in=rows_in,
            rows_us=rows_us,
            rows_crypto=rows_crypto,
            trending_in=trending_in,
            trending_us=trending_us,
            trending_crypto=trending_crypto,
            has_watchlist=bool(rows_in or rows_us or rows_crypto),
        )

    @app.route("/search")
    def search():
        query = request.args.get("q", "").strip()
        # "market" is one of: in_stock, us_stock, crypto
        market = request.args.get("market", "us_stock")

        results = []
        if query:
            if market == "crypto":
                results = crypto.search_coins(query)
            elif market == "in_stock":
                results = stocks.search_symbols(query, market="IN")
            else:
                results = stocks.search_symbols(query, market="US")

        return jsonify({"results": results, "market": market})

    @app.route("/watchlist/add", methods=["POST"])
    def add_to_watchlist():
        market = request.form.get("market", "us_stock")
        symbol = request.form.get("symbol", "").strip()
        display_symbol = request.form.get("display_symbol", symbol).strip()
        name = request.form.get("name", symbol).strip()

        if not symbol:
            return redirect(url_for("dashboard"))

        asset_type = "crypto" if market == "crypto" else "stock"
        market_code = {"in_stock": "IN", "us_stock": "US", "crypto": "CRYPTO"}[market]
        lookup_symbol = symbol if asset_type == "crypto" else symbol.upper()

        existing = WatchlistItem.query.filter_by(symbol=lookup_symbol, asset_type=asset_type).first()
        if not existing:
            item = WatchlistItem(
                symbol=lookup_symbol,
                display_symbol=display_symbol.upper(),
                name=name,
                asset_type=asset_type,
                market=market_code,
            )
            db.session.add(item)
            db.session.commit()

        return redirect(url_for("dashboard"))

    @app.route("/watchlist/remove/<int:item_id>", methods=["POST"])
    def remove_from_watchlist(item_id):
        item = WatchlistItem.query.get_or_404(item_id)
        db.session.delete(item)
        db.session.commit()
        return redirect(url_for("dashboard"))

    @app.route("/asset/<asset_type>/<path:symbol>")
    def asset_detail(asset_type, symbol):
        if asset_type == "crypto":
            quote = crypto.get_quote(symbol)
            history = crypto.get_history(symbol, days=30)
        else:
            quote = stocks.get_quote(symbol)
            history = stocks.get_history(symbol, period="1mo")

        if quote is None:
            return render_template("not_found.html", symbol=symbol), 404

        is_watched = (
            WatchlistItem.query.filter_by(symbol=symbol if asset_type == "crypto" else symbol.upper(),
                                           asset_type=asset_type).first()
            is not None
        )

        if asset_type == "crypto":
            market = "crypto"
        elif quote.get("currency") == "INR":
            market = "in_stock"
        else:
            market = "us_stock"

        return render_template(
            "asset_detail.html",
            quote=quote,
            history=history,
            asset_type=asset_type,
            symbol=symbol,
            is_watched=is_watched,
            market=market,
        )

    @app.route("/asset/<asset_type>/<path:symbol>/history")
    def asset_history(asset_type, symbol):
        range_param = request.args.get("range", "1mo")

        if asset_type == "crypto":
            days_map = {"1d": 1, "5d": 5, "1mo": 30, "3mo": 90, "1y": 365}
            history = crypto.get_history(symbol, days=days_map.get(range_param, 30))
        else:
            history = stocks.get_history(symbol, period=range_param)

        return jsonify({"history": history})


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_error):
        return render_template("not_found.html", symbol=None), 404


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
