"""
N.E.O.N Mate Server
WebSocket bridge for the Desktop V-Mate hologram.
Broadcasts state/emotion/text events to any connected WebSocket client.
Fault-tolerant: if websockets is not installed or port busy, silently degrades.
"""
import json
import logging
import threading
from queue import Queue

logger = logging.getLogger("neon.mate")

_server_running   = False
_broadcast_queue  = Queue(maxsize=50)
_connected_clients: set = set()


def send_state(state: str, text: str = "", emotion: str = ""):
    """Non-blocking, fault-tolerant state broadcast. Safe to call from anywhere."""
    if not _server_running:
        return
    try:
        msg = {"state": state, "emotion": emotion or state, "text": text[:200]}
        _broadcast_queue.put_nowait(msg)
    except Exception:
        pass


def run_mate_server():
    """Launch the WebSocket server in a background daemon thread."""
    global _server_running
    try:
        import websockets  # noqa: F401 — fast-fail if not installed
    except ImportError:
        logger.warning("⚠ websockets not installed — Desktop Mate disabled")
        return

    threading.Thread(target=_server_thread, daemon=True, name="neon-mate-ws").start()
    _server_running = True
    logger.info("✅ Mate WebSocket server on ws://localhost:8765")


def _server_thread():
    import asyncio
    global _server_running
    try:
        asyncio.run(_async_main())
    except Exception as e:
        logger.error(f"Mate WS server crashed: {e}")
    finally:
        _server_running = False


async def _async_main():
    import websockets

    async def _handler(ws):
        _connected_clients.add(ws)
        try:
            await ws.wait_closed()
        finally:
            _connected_clients.discard(ws)

    async def _pump():
        """Drain the queue and broadcast to all connected clients."""
        while True:
            import asyncio
            try:
                while not _broadcast_queue.empty():
                    msg = _broadcast_queue.get_nowait()
                    payload = json.dumps(msg)
                    dead: set = set()
                    for client in list(_connected_clients):
                        try:
                            await client.send(payload)
                        except Exception:
                            dead.add(client)
                    _connected_clients.difference_update(dead)
            except Exception as e:
                logger.debug(f"Mate pump error: {e}")
            await asyncio.sleep(0.05)

    import asyncio
    try:
        async with websockets.serve(_handler, "localhost", 8765):
            await _pump()
    except OSError as e:
        logger.error(f"Mate port 8765 unavailable: {e}")
