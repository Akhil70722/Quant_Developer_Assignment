
"""
Backend package for the Quant Developer Assignment.

Logical layers:
- ingestion: connects to Binance WebSocket and writes ticks to storage
- storage: lightweight SQLite persistence and query helpers
- analytics: quantitative computations (sampling, hedge ratio, spread, z-score, ADF, rolling correlation)
- alerts: simple rule-based alert definitions and evaluation

The frontend (Streamlit) imports and uses these modules directly, keeping
the codebase modular while still runnable via a single `python app.py` command.
"""


