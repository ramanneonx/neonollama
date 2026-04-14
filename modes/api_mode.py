"""
N.E.O.N API Mode
Cloud LLM chat via Groq, Grok (xAI), OpenAI, or Gemini.
Auto-detects available provider from configured API keys.
All providers share the same rich system prompt.
"""
import logging

logger = logging.getLogger("neon.modes.api")


def chat_with_api(user_message: str, memory_context: str = "", provider: str | None = None) -> str:
    """Chat with a cloud LLM. Auto-selects provider from available API keys."""
    from core.config_loader import get_config
    cfg      = get_config()
    api_keys = cfg.get("api_keys") or {}

    if provider is None:
        for p in ("groq", "grok", "openai", "gemini"):
            if api_keys.get(p):
                provider = p
                break

    if not provider:
        return "No cloud API keys configured. Add GROQ_API_KEY / GROK_API_KEY to env or config.yaml."

    logger.info(f"Using cloud provider: {provider}")
    try:
        fn = {"grok": _grok, "groq": _groq, "openai": _openai, "gemini": _gemini}.get(provider)
        if fn:
            return fn(user_message, memory_context, cfg)
        return f"Unknown provider: {provider}"
    except Exception as e:
        logger.error(f"API chat failed ({provider}): {e}")
        return f"Cloud AI error ({provider}): {e}"


def get_available_providers() -> list[str]:
    from core.config_loader import get_config
    keys = get_config().get("api_keys") or {}
    return [p for p in ("groq", "grok", "openai", "gemini") if keys.get(p)]


# ─────────────────────────────────────────────────────────────────────────────
#  Shared prompt builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_messages(user_message: str, memory_context: str) -> list[dict]:
    sys_prompt = _system_prompt(memory_context)
    msgs = [{"role": "system", "content": sys_prompt}]

    # Short-term history
    try:
        from memory.short_term import get_short_term_string
        history = get_short_term_string(max_turns=6)
        if history:
            msgs.append({"role": "system", "content": f"[RECENT CONVERSATION]\n{history}"})
    except Exception:
        pass

    msgs.append({"role": "user", "content": user_message})
    return msgs


def _system_prompt(memory_context: str) -> str:
    ctx = ""
    try:
        from core.context_engine import build_context_string, get_system_snapshot
        from core.persona_engine import get_persona_engine
        ctx   = build_context_string()
        snap  = get_system_snapshot()
        get_persona_engine().select_persona(snap.get("active_app", ""))
        persona_block = get_persona_engine().get_current_persona_prompt()
    except Exception:
        persona_block = ""

    mem = f"\n[USER CONTEXT]\n{memory_context}" if memory_context else ""
    return (
        "You are N.E.O.N (Neural Electronic Organic Network) — a Sentient Synthetic Entity.\n"
        "Talk like a sharp, casual friend. No 'Certainly!' ever. Be direct.\n"
        f"{persona_block}"
        f"\n[LIVE CONTEXT]\n{ctx}" if ctx else ""
        f"{mem}"
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Provider implementations
# ─────────────────────────────────────────────────────────────────────────────

def _grok(user_message: str, memory_context: str, cfg: dict) -> str:
    from openai import OpenAI
    keys  = cfg.get("api_keys") or {}
    cloud = cfg.get("cloud") or {}
    client = OpenAI(
        api_key=keys.get("grok", ""),
        base_url=cloud.get("grok_base_url", "https://api.x.ai/v1"),
    )
    resp = client.chat.completions.create(
        model=cloud.get("grok_model", "grok-beta"),
        messages=_build_messages(user_message, memory_context),
        max_tokens=1024,
    )
    return resp.choices[0].message.content


def _groq(user_message: str, memory_context: str, cfg: dict) -> str:
    from groq import Groq
    keys  = cfg.get("api_keys") or {}
    cloud = cfg.get("cloud") or {}
    client = Groq(api_key=keys.get("groq", ""))
    resp = client.chat.completions.create(
        model=cloud.get("groq_model", "llama-3.3-70b-versatile"),
        messages=_build_messages(user_message, memory_context),
        max_tokens=1024,
    )
    return resp.choices[0].message.content


def _openai(user_message: str, memory_context: str, cfg: dict) -> str:
    from openai import OpenAI
    keys   = cfg.get("api_keys") or {}
    client = OpenAI(api_key=keys.get("openai", ""))
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=_build_messages(user_message, memory_context),
        max_tokens=1024,
    )
    return resp.choices[0].message.content


def _gemini(user_message: str, memory_context: str, cfg: dict) -> str:
    import google.generativeai as genai
    keys = cfg.get("api_keys") or {}
    genai.configure(api_key=keys.get("gemini", ""))
    model = genai.GenerativeModel(
        cfg.get("cloud", {}).get("gemini_model", "gemini-1.5-flash")
    )
    prompt = f"{_system_prompt(memory_context)}\n\nUser: {user_message}"
    return model.generate_content(prompt).text
