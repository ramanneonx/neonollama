"""
N.E.O.N Main Entry Point v3
Boot sequence:
  1. Load config
  2. Migrate data to AppData
  3. Start background agents (perception, memory, proactive)
  4. Start Mate WebSocket server
  5. Launch mode: native | web | cli
     native → CustomTkinter NeonApp window
     web    → FastAPI server
     cli    → Interactive loop
"""
import sys
import os
import logging
import threading
import argparse

# ─── Logging Setup ─────────────────────────────────────────────────────────
from core.path_utils import get_persistent_path

log_dir  = get_persistent_path()
log_file = os.path.join(log_dir, "neon.log")

class UTF8StreamHandler(logging.StreamHandler):
    def emit(self, record):
        try:
            msg = self.format(record)
            stream = self.stream
            # Write bytes if stream supports buffer, else safely encode
            if hasattr(stream, 'buffer'):
                stream.buffer.write((msg + self.terminator).encode('utf-8'))
                stream.flush()
            else:
                stream.write(msg.encode('utf-8', 'replace').decode('utf-8') + self.terminator)
                self.flush()
        except Exception:
            self.handleError(record)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        UTF8StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("neon.main")


# ─── Boot Sequence ─────────────────────────────────────────────────────────

def _boot():
    logger.info("=" * 50)
    logger.info("  N.E.O.N v3.0 — Neural Electronic Organic Network")
    logger.info("=" * 50)

    # 1. Load config
    from core.config_loader import load_config
    cfg = load_config()
    logger.info(f"Config loaded. Default mode: {cfg.get('neon', {}).get('default_mode', 'ollama')}")

    # 2. Migrate data
    try:
        from core.path_utils import migrate_local_to_persistent
        migrate_local_to_persistent()
    except Exception as e:
        logger.warning(f"Migration skipped: {e}")

    # 3. Background agents (daemon — never block boot)
    try:
        from core.background_agents import start_background_agents
        start_background_agents()
    except Exception as e:
        logger.error(f"Background agents failed to start: {e}")

    # 4. Ollama status
    try:
        from modes.ollama_mode import check_ollama_status, list_ollama_models
        if check_ollama_status():
            models = list_ollama_models()
            logger.info(f"✅ Ollama online. Models: {models}")
        else:
            logger.warning("⚠ Ollama offline — will use cloud API or limited mode")
    except Exception as e:
        logger.warning(f"Ollama check failed: {e}")


def _parse_args():
    parser = argparse.ArgumentParser(description="N.E.O.N v3")
    parser.add_argument("--mode", choices=["native", "web", "cli"], default=None,
                        help="Launch mode (overrides config)")
    parser.add_argument("--port", type=int, default=None, help="Web server port")
    parser.add_argument("--no-voice", action="store_true", help="Disable wake word listener")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    return parser.parse_args()


def main():
    args = _parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    _boot()

    from core.config_loader import get_config
    cfg = get_config()
    sys_cfg = cfg.get("system", {})

    # Determine launch mode
    mode = args.mode or _detect_launch_mode(cfg)
    port = args.port or sys_cfg.get("web_port", 8000)
    host = sys_cfg.get("web_host", "127.0.0.1")

    logger.info(f"Launch mode: {mode}")

    # Start wake word unless disabled or web mode
    if not args.no_voice and mode != "web":
        _start_wake_word()

    if mode == "native":
        _launch_native(cfg)
    elif mode == "web":
        _launch_web(host, port)
    else:
        _launch_cli()


def _detect_launch_mode(cfg: dict) -> str:
    """Auto-detect best mode based on environment."""
    try:
        import customtkinter  # noqa: F401
        import ctypes
        if ctypes.windll.user32.GetSystemMetrics(0) > 0:  # Has display
            return "native"
    except Exception:
        pass
    return "cli"


def _start_wake_word():
    from core.config_loader import get_config
    cfg = get_config()
    trigger_words = cfg.get("neon", {}).get("wake_words", ["hey neon", "neon"])
    try:
        from core.wake_word import start_wake_listener
        from core.neon_brain import listen_and_respond
        start_wake_listener(on_wake_callback=listen_and_respond, trigger_words=trigger_words)
        logger.info(f"✅ Wake word listener active: {trigger_words}")
    except Exception as e:
        logger.warning(f"Wake word listener failed: {e}")


def _launch_native(cfg: dict):
    """Launch the CustomTkinter native window (blocking)."""
    sys_cfg = cfg.get("system", {})
    try:
        from frontend.neon_window import NeonApp
        app = NeonApp()
        app.mainloop()
    except ImportError as e:
        logger.error(f"Native UI import failed: {e}. Falling back to CLI.")
        _launch_cli()
    except Exception as e:
        logger.error(f"Native UI crashed: {e}")
        _launch_cli()


def _launch_web(host: str, port: int):
    """Launch the FastAPI web server (blocking)."""
    from web_server import start_web_server
    start_web_server(host, port)


def _launch_cli():
    """Interactive CLI loop."""
    from core.neon_brain import process_command
    from core.tts import speak

    print("\n⚡ N.E.O.N v3.0 — CLI Mode ⚡")
    print("Type your command. Type 'exit' to quit.\n")

    speak("N.E.O.N online. Ready.")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nN.E.O.N signing off.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "bye"):
            speak("Shutting down. Stay sharp.")
            break

        response = process_command(user_input, speak_response=True)
        print(f"Neon: {response}\n")


if __name__ == "__main__":
    main()
