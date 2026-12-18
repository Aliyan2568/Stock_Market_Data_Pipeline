from fastapi import FastAPI
from fastapi import HTTPException
from sqlalchemy import text
from database import engine

app = FastAPI(title="Stock Market Data API")

@app.get("/")
def home():
    return {"message": "Stock Market Data API is running"}

@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")

    return {"status": "ok", "database": "ok"}

@app.get("/stocks")
def get_stocks():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT ticker, company_name FROM stocks ORDER BY ticker")
        )

        return [
            {"ticker": row.ticker, "company_name": row.company_name}
            for row in result
        ]

@app.get("/stocks/{ticker}")
def get_stock_prices(ticker: str, limit: int = 30):
    if limit < 1 or limit > 365:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 365"
        )

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT s.ticker, d.trade_date, d.open_price,
                       d.high_price, d.low_price, d.close_price, d.volume
                FROM daily_prices d
                JOIN stocks s ON s.stock_id = d.stock_id
                WHERE s.ticker = :ticker
                ORDER BY d.trade_date DESC
                LIMIT :limit
            """),
            {"ticker": ticker.upper(), "limit": limit}
        )

        rows = result.mappings().all()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="Stock not found or no price data available"
        )

    return [dict(row) for row in rows]


@app.get("/stocks/{ticker}/latest")
def get_latest_price(ticker: str):
    with engine.connect() as connection:
        row = connection.execute(
            text("""
                SELECT s.ticker, d.trade_date, d.open_price,
                       d.high_price, d.low_price, d.close_price, d.volume
                FROM daily_prices d
                JOIN stocks s ON s.stock_id = d.stock_id
                WHERE s.ticker = :ticker
                ORDER BY d.trade_date DESC
                LIMIT 1
            """),
            {"ticker": ticker.upper()}
        ).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Stock not found or no price data available"
        )

    return dict(row)


@app.get("/pipeline-runs")
def get_pipeline_runs(limit: int = 10):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT run_id, started_at, finished_at, status,
                       records_processed, error_message
                FROM pipeline_runs
                ORDER BY started_at DESC
                LIMIT :limit
            """),
            {"limit": limit}
        )

        return [dict(row) for row in result.mappings().all()]


@app.get("/pipeline-runs/latest")
def get_latest_pipeline_run():
    with engine.connect() as connection:
        row = connection.execute(
            text("""
                SELECT run_id, started_at, finished_at, status,
                       records_processed, error_message
                FROM pipeline_runs
                ORDER BY started_at DESC
                LIMIT 1
            """)
        ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="No pipeline runs found")

    return dict(row)
