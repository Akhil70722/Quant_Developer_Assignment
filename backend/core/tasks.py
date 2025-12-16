"""
Background task to ingest data from Binance WebSocket.
"""
import asyncio
import json
import logging
import threading
import time
from typing import List

import websockets
from asgiref.sync import sync_to_async
from django.conf import settings

from .models import Tick

logger = logging.getLogger(__name__)

_INGESTION_THREAD = None
_INGESTION_STOP = threading.Event()


def _build_stream_url(symbols: List[str]) -> str:
    """Build Binance combined stream URL for trade events."""
    streams = "/".join(f"{sym.lower()}@trade" for sym in symbols)
    return f"wss://stream.binance.com:9443/stream?streams={streams}"


@sync_to_async
def _bulk_create_ticks(ticks: List[Tick]) -> None:
    """Synchronously bulk create ticks."""
    Tick.objects.bulk_create(ticks, ignore_conflicts=True)


async def _consume_stream(symbols: List[str]) -> None:
    """Consume Binance WebSocket stream and store ticks."""
    url = _build_stream_url(symbols)
    logger.info("Connecting to Binance WebSocket: %s", url)

    while not _INGESTION_STOP.is_set():
        try:
            # Optimized WebSocket connection settings for Binance
            # Reduced max_size to prevent MemoryError (1MB is sufficient for trade messages)
            # Use longer ping intervals to match Binance's expectations
            async with websockets.connect(
                url,
                ping_interval=60,    # Send ping every 60 seconds (Binance-friendly)
                ping_timeout=30,     # Wait 30 seconds for pong response
                close_timeout=10,    # Wait 10 seconds for close frame
                max_size=2**20,      # 1MB max message size (reduced from 8MB to prevent MemoryError)
                read_limit=2**20,    # 1MB read buffer limit
                write_limit=2**20,   # 1MB write buffer limit
            ) as ws:
                logger.info("Connected to Binance WebSocket: %s", url)
                batch = []
                last_commit = time.time()
                last_message_time = time.time()
                message_count = 0

                try:
                    async for msg in ws:
                        if _INGESTION_STOP.is_set():
                            break

                        last_message_time = time.time()
                        message_count += 1

                        # Process message immediately to avoid buffer accumulation
                        try:
                            # Limit message size check before parsing
                            if len(msg) > 100000:  # Skip messages larger than 100KB
                                logger.warning("Skipping oversized message (%d bytes)", len(msg))
                                continue

                            payload = json.loads(msg)
                            data = payload.get("data") or payload
                            event_time_ms = data.get("E") or data.get("T")
                            symbol = data.get("s")
                            price = float(data.get("p"))
                            qty = float(data.get("q"))
                            ts = int(event_time_ms / 1000)

                            batch.append(Tick(symbol=symbol, ts=ts, price=price, qty=qty))

                            # Batch insert every 0.5 seconds or 100 items
                            # More frequent commits reduce memory pressure
                            now = time.time()
                            if len(batch) >= 100 or (now - last_commit) >= 0.5:
                                await _bulk_create_ticks(batch)
                                batch = []  # Clear batch immediately
                                last_commit = now

                        except (KeyError, ValueError, TypeError) as exc:
                            # Skip malformed messages but log them
                            logger.debug("Failed to parse message: %s (%s)", msg[:100] if len(str(msg)) > 100 else msg, exc)
                            continue
                        except MemoryError:
                            logger.error("MemoryError processing message. Clearing batch and reconnecting...")
                            batch = []  # Clear batch to free memory
                            await asyncio.sleep(1.0)  # Brief pause before reconnecting
                            break  # Break inner loop to reconnect
                        except Exception as exc:  # noqa: BLE001
                            logger.warning("Unexpected error processing message: %s", exc)
                            continue

                    # Flush remaining batch
                    if batch:
                        await _bulk_create_ticks(batch)
                        batch = []

                except MemoryError:
                    logger.error("MemoryError in WebSocket read loop. Reconnecting...")
                    # Clear batch if it exists (it's in the inner scope)
                    try:
                        if 'batch' in locals() and batch:
                            batch.clear()
                    except NameError:
                        pass  # batch doesn't exist yet, that's fine
                    await asyncio.sleep(2.0)  # Longer pause to allow memory cleanup
                    continue  # Reconnect

        except MemoryError:
            logger.error("MemoryError in WebSocket connection. Waiting before reconnect...")
            await asyncio.sleep(5.0)  # Longer wait to allow system memory cleanup
        except websockets.exceptions.ConnectionClosed as exc:
            # Normal connection closure - just reconnect
            logger.debug("WebSocket connection closed (code: %s). Reconnecting...", exc.code)
            await asyncio.sleep(3.0)
        except asyncio.TimeoutError:
            logger.debug("WebSocket connection timeout. Reconnecting...")
            await asyncio.sleep(3.0)
        except Exception as exc:  # noqa: BLE001
            error_msg = str(exc)
            # Handle MemoryError in exception message
            if isinstance(exc, MemoryError) or "MemoryError" in error_msg:
                logger.error("MemoryError detected: %s. Waiting before reconnect...", error_msg)
                await asyncio.sleep(5.0)  # Longer wait for memory cleanup
                continue
            # Suppress frequent keepalive timeout messages (they're normal and handled by reconnection)
            elif "keepalive" in error_msg.lower() or "ping timeout" in error_msg.lower() or "1011" in error_msg:
                # These are normal - connection will reconnect automatically
                # Only log occasionally to avoid spam
                if not hasattr(_consume_stream, '_keepalive_count'):
                    _consume_stream._keepalive_count = 0
                _consume_stream._keepalive_count += 1
                if _consume_stream._keepalive_count == 1:
                    logger.info("WebSocket keepalive timeout detected (normal, auto-reconnecting). This may occur periodically.")
                elif _consume_stream._keepalive_count % 50 == 0:  # Log every 50th occurrence
                    logger.debug("WebSocket reconnection count: %d (keepalive timeouts are normal)", _consume_stream._keepalive_count)
            else:
                logger.warning("WebSocket connection error: %s. Reconnecting in 3s...", error_msg)
            await asyncio.sleep(3.0)


def _run_loop(symbols: List[str]) -> None:
    """Run asyncio event loop in a thread."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_consume_stream(symbols))
    finally:
        loop.close()


def start_ingestion(symbols: List[str] = None) -> None:
    """Start background ingestion thread."""
    global _INGESTION_THREAD  # noqa: PLW0603

    if _INGESTION_THREAD and _INGESTION_THREAD.is_alive():
        logger.info("Ingestion already running.")
        return

    if symbols is None:
        symbols = getattr(settings, "DEFAULT_SYMBOLS", ["BTCUSDT", "ETHUSDT", "BNBUSDT"])

    _INGESTION_STOP.clear()
    thread = threading.Thread(
        target=_run_loop,
        args=(symbols,),
        name="binance-ingestion",
        daemon=True,
    )
    _INGESTION_THREAD = thread
    thread.start()
    logger.info("Started ingestion thread for symbols: %s", symbols)


def stop_ingestion() -> None:
    """Stop background ingestion."""
    _INGESTION_STOP.set()
    time.sleep(0.1)


def start_ingestion_if_needed() -> None:
    """Auto-start ingestion when Django app is ready."""
    import sys
    
    # Check if we're running a server (not migrations, shell, etc.)
    is_server = any(
        cmd in sys.argv 
        for cmd in ["runserver", "uwsgi", "gunicorn", "daphne"]
    )
    
    if is_server:
        # Small delay to ensure Django is fully initialized
        import threading
        def delayed_start():
            import time
            time.sleep(2)  # Wait 2 seconds for Django to fully start
            start_ingestion()
        
        thread = threading.Thread(target=delayed_start, daemon=True)
        thread.start()
        logger.info("Scheduled ingestion to start in 2 seconds...")


