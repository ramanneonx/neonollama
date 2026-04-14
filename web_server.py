"""
N.E.O.N FastAPI Web Server v3
Endpoints:
  GET  /          → Web UI
  POST /chat      → Text chat
  POST /chat/stream → Streaming chat (SSE)
  POST /voice     → Voice chat (listen + respond)
  GET  /tts       → Text-to-speech base64 audio
  GET  /status    → System health check
  GET  /context   → Live system snapshot
  GET  /memory    → Memory summary
  GET  /events    → SSE proactive alerts
"""
import asyncio
import json
import logging
import os
import time
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

logger = logging.getLogger("neon.web")

app = FastAPI(title="N.E.O.N v3", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount frontend static files
_FRONTEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")
if os.path.isdir(_FRONTEND):
    app.mount("/static", StaticFiles(directory=_FRONTEND), name="static")


class ChatRequest(BaseModel):
    message: str
    mode:    str | None = None


# ─────────────────────────────────────────────────────────────────────────────
#  HTML UI
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    index = os.path.join(_FRONTEND, "index.html")
    if os.path.exists(index):
        with open(index, encoding="utf-8") as f:
            return HTMLResponse(f.read())
    return HTMLResponse("<h1>N.E.O.N v3</h1><p>Frontend not found.</p>")


# ─────────────────────────────────────────────────────────────────────────────
#  Chat
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/chat")
async def chat(req: ChatRequest):
    t0  = time.time()
    try:
        from core.neon_brain import process_command
        response = await asyncio.get_event_loop().run_in_executor(
            None, lambda: process_command(req.message, speak_response=False, mode_override=req.mode)
        )
        return JSONResponse({
            "response": response,
            "latency_ms": int((time.time() - t0) * 1000),
        })
    except Exception as e:
        logger.error(f"/chat error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """Streaming chat via Server-Sent Events."""
    async def _gen() -> AsyncGenerator[str, None]:
        from core.neon_brain import stream_command
        loop = asyncio.get_event_loop()
        chunks = await loop.run_in_executor(
            None, lambda: list(stream_command(req.message, req.mode))
        )
        for chunk in chunks:
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(_gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})


# ─────────────────────────────────────────────────────────────────────────────
#  Voice
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/voice")
async def voice():
    """Listen to mic, transcribe, and respond."""
    try:
        from core.neon_brain import listen_and_respond
        response = await asyncio.get_event_loop().run_in_executor(None, listen_and_respond)
        return JSONResponse({"response": response})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# ─────────────────────────────────────────────────────────────────────────────
#  TTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/tts")
async def tts(text: str = ""):
    if not text:
        return JSONResponse({"error": "No text provided"}, status_code=400)
    try:
        from core.tts import generate_tts_base64
        b64 = await asyncio.get_event_loop().run_in_executor(
            None, lambda: generate_tts_base64(text[:500])
        )
        return JSONResponse({"audio_base64": b64})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# ─────────────────────────────────────────────────────────────────────────────
#  System Status
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/status")
async def system_status():
    try:
        import psutil, datetime
        from modes.ollama_mode import check_ollama_status

        cpu     = psutil.cpu_percent(interval=0.5)
        ram     = psutil.virtual_memory()
        disk    = psutil.disk_usage("C:\\")
        battery = psutil.sensors_battery()

        return JSONResponse({
            "neon_version": "3.0.0",
            "timestamp":    datetime.datetime.now().isoformat(),
            "ollama_online": check_ollama_status(),
            "cpu_pct":      cpu,
            "ram_pct":      ram.percent,
            "disk_free_gb": disk.free // (1024**3),
            "battery_pct":  battery.percent if battery else None,
            "charging":     battery.power_plugged if battery else None,
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/context")
async def context():
    try:
        from core.context_engine import get_system_snapshot
        snap = await asyncio.get_event_loop().run_in_executor(None, get_system_snapshot)
        return JSONResponse(snap)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/memory")
async def memory_summary():
    try:
        from memory.long_term import get_memory_summary, get_frequent_actions
        from memory.short_term import get_short_term
        return JSONResponse({
            "summary":  get_memory_summary(),
            "frequent": get_frequent_actions(5),
            "recent":   get_short_term()[-6:],
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# ─────────────────────────────────────────────────────────────────────────────
#  Proactive Events SSE
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/events")
async def proactive_events():
    """Server-Sent Events stream for proactive suggestions."""
    async def _gen() -> AsyncGenerator[str, None]:
        from core.background_agents import get_pending_suggestions
        while True:
            suggestions = get_pending_suggestions()
            for s in suggestions:
                yield f"data: {json.dumps({'message': s})}\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(_gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})


# ─────────────────────────────────────────────────────────────────────────────
#  Server Startup
# ─────────────────────────────────────────────────────────────────────────────

def start_web_server(host: str = "127.0.0.1", port: int = 8000):
    """Launch the Uvicorn web server in the current thread (blocking)."""
    import uvicorn
    logger.info(f"✅ N.E.O.N Web Server → http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="warning")
