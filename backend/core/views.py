"""
Unified API views for ingestion, analytics, and alerts.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import statsmodels.api as sm
from django.http import HttpResponse
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from statsmodels.tsa.stattools import adfuller

from .models import Alert, AlertEvent, Tick
from . import tasks


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@api_view(["GET"])
def health_check(request):
    """Simple health check endpoint."""
    return Response({"status": "ok", "message": "Backend is running"})


# ---------------------------------------------------------------------------
# Analytics helpers
# ---------------------------------------------------------------------------

TIMEFRAME_TO_FREQ = {
    "tick": None,
    "1s": "1S",
    "1min": "1T",
    "5min": "5T",
}


def _resample(df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Resample tick data to the given timeframe."""
    if df.empty or timeframe == "tick":
        return df
    freq = TIMEFRAME_TO_FREQ.get(timeframe)
    if freq is None:
        return df
    agg = df.resample(freq).agg({"price": "last", "qty": "sum"}).dropna()
    return agg


def _get_symbol_series(symbol: str, lookback_seconds: int, timeframe: str) -> pd.DataFrame:
    """Fetch and resample a symbol's time-series."""
    since_ts = int(time.time()) - int(lookback_seconds)
    ticks = Tick.objects.filter(symbol=symbol, ts__gte=since_ts).order_by("ts")

    if not ticks.exists():
        return pd.DataFrame(columns=["price", "qty"])

    data: List[Dict[str, Any]] = []
    for tick in ticks:
        data.append(
            {
                "ts": pd.Timestamp.fromtimestamp(tick.ts, tz="UTC"),
                "price": tick.price,
                "qty": tick.qty,
            }
        )

    df = pd.DataFrame(data)
    if df.empty:
        return pd.DataFrame(columns=["price", "qty"])

    df.set_index("ts", inplace=True)
    return _resample(df, timeframe)


# ---------------------------------------------------------------------------
# Ingestion endpoints
# ---------------------------------------------------------------------------


@api_view(["POST"])
def start_ingestion(request):
    """Start ingestion for given symbols."""
    symbols = request.data.get("symbols", [])
    if not symbols:
        return Response({"error": "symbols list required"}, status=status.HTTP_400_BAD_REQUEST)
    tasks.start_ingestion(symbols)
    return Response({"status": "started", "symbols": symbols})


@api_view(["POST"])
def stop_ingestion(request):
    """Stop ingestion."""
    tasks.stop_ingestion()
    return Response({"status": "stopped"})


# ---------------------------------------------------------------------------
# Analytics endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
def symbol_stats(request, symbol: str):
    """Get summary statistics for a symbol."""
    lookback_minutes = int(request.query_params.get("lookback_minutes", 60))
    timeframe = request.query_params.get("timeframe", "1s")

    df = _get_symbol_series(symbol, lookback_minutes * 60, timeframe)

    if df.empty:
        return Response(
            {"error": "No data available", "detail": "No tick data for this symbol yet. Make sure Binance WebSocket ingestion is running."}, 
            status=status.HTTP_404_NOT_FOUND
        )

    stats = {
        "last_price": float(df["price"].iloc[-1]),
        "mean": float(df["price"].mean()),
        "std": float(df["price"].std()),
        "min": float(df["price"].min()),
        "max": float(df["price"].max()),
    }

    if "qty" in df.columns:
        stats["total_volume"] = float(df["qty"].sum())
        stats["mean_volume"] = float(df["qty"].mean())

    return Response(stats)


@api_view(["GET"])
def symbol_series(request, symbol: str):
    """Get time series data for a symbol."""
    lookback_minutes = int(request.query_params.get("lookback_minutes", 60))
    timeframe = request.query_params.get("timeframe", "1s")

    df = _get_symbol_series(symbol, lookback_minutes * 60, timeframe)

    if df.empty:
        return Response({"data": []})

    data: List[Dict[str, Any]] = []
    for idx, row in df.iterrows():
        data.append(
            {
                "ts": idx.isoformat(),
                "price": float(row["price"]),
                "qty": float(row["qty"]) if "qty" in row else 0.0,
            }
        )

    return Response({"data": data})


@api_view(["GET"])
def pair_analytics(request):
    """Compute pair analytics (spread, z-score, correlation, etc.)."""
    symbol_x = request.query_params.get("symbol_x")
    symbol_y = request.query_params.get("symbol_y")
    lookback_minutes = int(request.query_params.get("lookback_minutes", 60))
    timeframe = request.query_params.get("timeframe", "1s")
    window = int(request.query_params.get("window", 200))

    if not symbol_x or not symbol_y:
        return Response(
            {"error": "symbol_x and symbol_y required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    df_x = _get_symbol_series(symbol_x, lookback_minutes * 60, timeframe)
    df_y = _get_symbol_series(symbol_y, lookback_minutes * 60, timeframe)

    if df_x.empty or df_y.empty:
        return Response(
            {
                "error": "Insufficient data",
                "detail": "No tick data available for one or both symbols yet. Waiting for Binance WebSocket ingestion..."
            },
            status=status.HTTP_404_NOT_FOUND
        )

    df = pd.DataFrame(
        {
            "x": df_x["price"],
            "y": df_y["price"],
        }
    ).dropna()

    if len(df) < max(window, 30):
        return Response(
            {
                "error": "Insufficient data points",
                "detail": f"Need at least {max(window, 30)} data points, but only have {len(df)}. Waiting for more ticks..."
            },
            status=status.HTTP_404_NOT_FOUND
        )

    recent = df.tail(window)
    X = sm.add_constant(recent["y"])
    model = sm.OLS(recent["x"], X).fit()
    beta = float(model.params["y"])

    spread = df["x"] - beta * df["y"]

    rolling_mean = spread.rolling(window=window, min_periods=window // 2).mean()
    rolling_std = spread.rolling(window=window, min_periods=window // 2).std()
    zscore = (spread - rolling_mean) / rolling_std

    adf_stat = None
    adf_pvalue = None
    if spread.dropna().shape[0] >= 30:
        try:
            adf_result = adfuller(spread.dropna(), autolag="AIC")
            adf_stat = float(adf_result[0])
            adf_pvalue = float(adf_result[1])
        except Exception:  # noqa: BLE001
            pass

    rolling_corr = (
        df["x"].rolling(window=window, min_periods=window // 2)
        .corr(df["y"])
        .dropna()
    )

    latest_idx = df.index[-1]
    latest_metrics = {
        "price_x": float(df.loc[latest_idx, "x"]),
        "price_y": float(df.loc[latest_idx, "y"]),
        "spread": float(spread.loc[latest_idx]),
        "zscore": float(zscore.loc[latest_idx]) if not np.isnan(zscore.loc[latest_idx]) else None,
        "rolling_corr": float(rolling_corr.iloc[-1]) if not rolling_corr.empty else None,
        "hedge_ratio": beta,
        "adf_stat": adf_stat,
        "adf_pvalue": adf_pvalue,
    }

    spread_series = []
    zscore_series = []
    for idx in spread.index:
        spread_series.append(
            {
                "ts": idx.isoformat(),
                "value": float(spread.loc[idx]),
            }
        )
        if idx in zscore.index and not np.isnan(zscore.loc[idx]):
            zscore_series.append(
                {
                    "ts": idx.isoformat(),
                    "value": float(zscore.loc[idx]),
                }
            )

    corr_series = []
    for idx in rolling_corr.index:
        corr_series.append(
            {
                "ts": idx.isoformat(),
                "value": float(rolling_corr.loc[idx]),
            }
        )

    return Response(
        {
            "latest_metrics": latest_metrics,
            "spread_series": spread_series,
            "zscore_series": zscore_series,
            "corr_series": corr_series,
        }
    )


@api_view(["GET"])
def export_data(request):
    """Export analytics data as CSV."""
    symbol_x = request.query_params.get("symbol_x")
    symbol_y = request.query_params.get("symbol_y")
    lookback_minutes = int(request.query_params.get("lookback_minutes", 60))
    timeframe = request.query_params.get("timeframe", "1s")
    window = int(request.query_params.get("window", 200))

    if not symbol_x or not symbol_y:
        return Response(
            {"error": "symbol_x and symbol_y required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    df_x = _get_symbol_series(symbol_x, lookback_minutes * 60, timeframe)
    df_y = _get_symbol_series(symbol_y, lookback_minutes * 60, timeframe)

    if df_x.empty or df_y.empty:
        return Response(
            {
                "error": "Insufficient data",
                "detail": "No tick data available for one or both symbols yet. Waiting for Binance WebSocket ingestion..."
            },
            status=status.HTTP_404_NOT_FOUND
        )

    df = pd.DataFrame(
        {
            "x": df_x["price"],
            "y": df_y["price"],
        }
    ).dropna()

    if len(df) < max(window, 30):
        return Response(
            {
                "error": "Insufficient data points",
                "detail": f"Need at least {max(window, 30)} data points, but only have {len(df)}. Waiting for more ticks..."
            },
            status=status.HTTP_404_NOT_FOUND
        )

    recent = df.tail(window)
    X = sm.add_constant(recent["y"])
    model = sm.OLS(recent["x"], X).fit()
    beta = float(model.params["y"])

    spread = df["x"] - beta * df["y"]
    rolling_mean = spread.rolling(window=window, min_periods=window // 2).mean()
    rolling_std = spread.rolling(window=window, min_periods=window // 2).std()
    zscore = (spread - rolling_mean) / rolling_std

    export_df = pd.DataFrame(
        {
            "timestamp": df.index,
            "price_x": df["x"],
            "price_y": df["y"],
            "spread": spread,
            "zscore": zscore,
        }
    ).dropna()

    csv = export_df.to_csv(index=False)

    response = HttpResponse(csv, content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="pair_analytics_{symbol_x}_{symbol_y}.csv"'
    )
    return response


# ---------------------------------------------------------------------------
# Alerts helpers and endpoints
# ---------------------------------------------------------------------------


def _serialize_alert(alert: Alert) -> Dict[str, Any]:
    """Convert an Alert instance to a plain dict."""
    return {
        "id": alert.id,
        "symbol_x": alert.symbol_x,
        "symbol_y": alert.symbol_y,
        "threshold": alert.threshold,
        "direction": alert.direction,
        "window": alert.window,
        "timeframe": alert.timeframe,
        "active": alert.active,
        "created_at": alert.created_at,
        "last_triggered_at": alert.last_triggered_at,
    }


def _serialize_event(event: AlertEvent) -> Dict[str, Any]:
    """Convert an AlertEvent instance to a plain dict including alert fields."""
    return {
        "id": event.id,
        "alert_id": event.alert_id,
        "ts": event.ts,
        "zscore": event.zscore,
        "symbol_x": event.alert.symbol_x,
        "symbol_y": event.alert.symbol_y,
        "threshold": event.alert.threshold,
        "direction": event.alert.direction,
    }


@api_view(["GET", "POST"])
def alert_list(request):
    """List all alerts or create a new one."""
    if request.method == "GET":
        active_only = request.query_params.get("active_only", "false").lower() == "true"
        queryset = Alert.objects.all()
        if active_only:
            queryset = queryset.filter(active=True)
        data = [_serialize_alert(a) for a in queryset]
        return Response(data)

    if request.method == "POST":
        payload = request.data or {}
        required = ["symbol_x", "symbol_y", "threshold", "direction", "window", "timeframe"]
        missing = [f for f in required if f not in payload]
        if missing:
            return Response(
                {"error": f"Missing required fields: {', '.join(missing)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        direction = str(payload.get("direction", "")).lower()
        if direction not in {"above", "below"}:
            return Response(
                {"error": "direction must be 'above' or 'below'"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            alert = Alert.objects.create(
                symbol_x=str(payload["symbol_x"]),
                symbol_y=str(payload["symbol_y"]),
                threshold=float(payload["threshold"]),
                direction=direction,
                window=int(payload["window"]),
                timeframe=str(payload["timeframe"]),
                active=True,
                created_at=int(time.time()),
            )
        except (ValueError, TypeError) as exc:  # noqa: BLE001
            return Response(
                {"error": f"Invalid field types: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(_serialize_alert(alert), status=status.HTTP_201_CREATED)


@api_view(["GET", "DELETE", "PATCH"])
def alert_detail(request, alert_id: int):
    """Get, update, or delete an alert."""
    try:
        alert = Alert.objects.get(pk=alert_id)
    except Alert.DoesNotExist:
        return Response({"error": "Alert not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        return Response(_serialize_alert(alert))

    if request.method == "DELETE":
        alert.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if request.method == "PATCH":
        if "active" in request.data:
            alert.active = bool(request.data.get("active"))
        alert.save()
        return Response(_serialize_alert(alert))


@api_view(["POST"])
def evaluate_alerts(request):
    """Evaluate all active alerts and record triggers."""
    active_alerts = Alert.objects.filter(active=True)
    triggered: List[Dict[str, Any]] = []

    for alert in active_alerts:
        try:
            lookback_seconds = 6 * 3600  # 6 hours
            df_x = _get_symbol_series(alert.symbol_x, lookback_seconds, alert.timeframe)
            df_y = _get_symbol_series(alert.symbol_y, lookback_seconds, alert.timeframe)

            if df_x.empty or df_y.empty:
                continue

            df = pd.DataFrame(
                {
                    "x": df_x["price"],
                    "y": df_y["price"],
                }
            ).dropna()

            if len(df) < max(alert.window, 30):
                continue

            recent = df.tail(alert.window)
            X = sm.add_constant(recent["y"])
            model = sm.OLS(recent["x"], X).fit()
            beta = float(model.params["y"])

            spread = df["x"] - beta * df["y"]
            rolling_mean = spread.rolling(window=alert.window, min_periods=alert.window // 2).mean()
            rolling_std = spread.rolling(window=alert.window, min_periods=alert.window // 2).std()
            zscore = (spread - rolling_mean) / rolling_std

            latest_zscore = zscore.iloc[-1]
            if np.isnan(latest_zscore):
                continue

            should_trigger = False
            if alert.direction == "above" and latest_zscore > alert.threshold:
                should_trigger = True
            elif alert.direction == "below" and latest_zscore < alert.threshold:
                should_trigger = True

            if should_trigger:
                now = int(time.time())
                AlertEvent.objects.create(
                    alert=alert,
                    ts=now,
                    zscore=float(latest_zscore),
                )
                alert.last_triggered_at = now
                alert.save()
                triggered.append(
                    {
                        "alert_id": alert.id,
                        "zscore": float(latest_zscore),
                    }
                )
        except Exception as exc:  # noqa: BLE001
            import logging

            logging.getLogger(__name__).error("Error evaluating alert %s: %s", alert.id, exc)
            continue

    return Response({"triggered": triggered, "count": len(triggered)})


@api_view(["GET"])
def alert_events(request):
    """Get recent alert trigger events."""
    lookback_seconds = int(request.query_params.get("lookback_seconds", 3600))
    since_ts = int(time.time()) - lookback_seconds

    events = (
        AlertEvent.objects.filter(ts__gte=since_ts)
        .select_related("alert")
        .order_by("-ts")
    )
    data = [_serialize_event(e) for e in events]
    return Response(data)


