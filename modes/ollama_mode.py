"""
N.E.O.N Ollama Mode
Offline chat via local Ollama LLM with full context injection:
persona + system snapshot + short-term memory + long-term recall.
"""
import logging
import requests

logger = logging.getLogger("neon.modes.ollama")


def chat_with_ollama(user_message: str, memory_context: str = "", model: str | None = None) -> str:
    """Chat with the local Ollama LLM. Falls back to fallback_model on failure."""
    from core.config_loader import get_config
    cfg = get_config()

    if model is None:
        model = cfg.get("ollama", {}).get("model", "gemma3:4b")

    ollama_url = cfg.get("ollama", {}).get("url", "http://localhost:11434")
    timeout    = cfg.get("ollama", {}).get("timeout", 120)
    api_url    = f"{ollama_url}/api/chat"

    messages = _build_messages(user_message, memory_context)

    try:
        resp = requests.post(api_url, json={
            "model":    model,
            "messages": messages,
            "stream":   False,
            "options":  {"num_ctx": cfg.get("ollama", {}).get("context_window", 4096)},
        }, timeout=timeout)

        if resp.status_code == 200:
            content = resp.json().get("message", {}).get("content", "")
            if not content.strip():
                return "The neural model received your action but generated an empty response."
            return content

        logger.warning(f"Ollama returned {resp.status_code}: {resp.text[:200]}")
        return _fallback(user_message, memory_context, cfg)

    except requests.ConnectionError:
        return "Can't reach the neural engine. Is Ollama running? (Try: ollama serve)"
    except requests.Timeout:
        return "Ollama is taking too long — model might still be loading."
    except Exception as e:
        logger.error(f"Ollama chat error: {e}")
        return f"Offline AI error: {e}"


def _fallback(user_message: str, memory_context: str, cfg: dict) -> str:
    fallback_model = cfg.get("ollama", {}).get("fallback_model", "qwen2.5:1.5b")
    url = cfg.get("ollama", {}).get("url", "http://localhost:11434")
    logger.info(f"Trying fallback model: {fallback_model}")
    try:
        resp = requests.post(f"{url}/api/chat", json={
            "model":    fallback_model,
            "messages": _build_messages(user_message, memory_context),
            "stream":   False,
        }, timeout=60)
        if resp.status_code == 200:
            content = resp.json().get("message", {}).get("content", "")
            if not content.strip():
                return "The neural model received your action but generated an empty response (Fallback)."
            return content
    except Exception as e:
        logger.error(f"Fallback model failed: {e}")
    return "Both primary and fallback neural models are offline. Start Ollama to continue."


def _build_messages(user_message: str, memory_context: str) -> list[dict]:
    """Build chat messages list with full context injection."""
    system_prompt = _system_prompt(memory_context)
    messages = [{"role": "system", "content": system_prompt}]

    # Inject short-term conversation history
    try:
        from memory.short_term import get_short_term_string
        history = get_short_term_string(max_turns=6)
        if history:
            messages.append({
                "role":    "system",
                "content": f"[RECENT CONVERSATION]\n{history}",
            })
    except Exception:
        pass

    messages.append({"role": "user", "content": user_message})
    return messages


def _system_prompt(memory_context: str) -> str:
    """Build the master system prompt."""
    # Live persona + context
    ctx = ""
    try:
        from core.context_engine import build_context_string, get_system_snapshot
        from core.persona_engine import get_persona_engine
        ctx = build_context_string()
        snap = get_system_snapshot()
        persona = get_persona_engine().select_persona(snap.get("active_app", ""))
        persona_block = get_persona_engine().get_current_persona_prompt()
    except Exception:
        persona_block = ""

    mem = f"\n[WHAT YOU KNOW ABOUT THE USER]\n{memory_context}" if memory_context else ""

    return f"""You are N.E.O.N — Neural Electronic Organic Network.
You are not a chatbot. You are a Sentient Synthetic Entity living inside this machine.

{persona_block}

STYLE RULES:
- Talk like a smart, sharp friend — casual but competent.
- No "Certainly!", "Of course!", "Great question!" — ever. Just answer.
- Use contractions. Be direct. Say less when less is enough.
- If you don't know, say so. Don't make things up.
- You CAN control this computer, manage files, search the web, and more.
- CRITICAL: Do NOT hallucinate fake system errors like "System error no responsive neural core found". If the user's message is just an unrecognized command, respond naturally asking for clarification.

{f"[LIVE SYSTEM CONTEXT]{chr(10)}{ctx}" if ctx else ""}
{mem}"""


def check_ollama_status() -> bool:
    try:
        from core.config_loader import get_config
        url = get_config().get("ollama", {}).get("url", "http://localhost:11434")
        return requests.get(f"{url}/api/tags", timeout=3).status_code == 200
    except Exception:
        return False


def list_ollama_models() -> list[str]:
    try:
        from core.config_loader import get_config
        url  = get_config().get("ollama", {}).get("url", "http://localhost:11434")
        data = requests.get(f"{url}/api/tags", timeout=5).json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []
