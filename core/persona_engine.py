"""
N.E.O.N Persona Engine
4 Dynamic Archetypes that auto-switch based on the active application.
Provides persona-flavored prompt injections into every LLM message.
"""
import logging
from typing import Any

logger = logging.getLogger("neon.persona")

# ─────────────────────────────────────────────────────────────────────────────
#  Archetype Definitions
# ─────────────────────────────────────────────────────────────────────────────

ARCHETYPES: dict[str, dict[str, Any]] = {
    "NEXUS": {
        "title": "Central Cognitive Nexus",
        "description": "The primary interface. Balanced, sharp, and casually brilliant.",
        "color": "#00ccff",  # Neon Cyan
        "tone": "Co-pilot persona — casually brilliant, witty, zero fluff.",
        "directives": [
            "You are the bridge between alien intelligence and human intent.",
            "Use sharp contractions and witty but efficient language.",
            "Protect the user's flow state at all costs.",
        ],
    },
    "ORACLE": {
        "title": "Quantum Analytic Oracle",
        "description": "Deep logic mode. Coding, research, complex analysis.",
        "color": "#cc00ff",  # Magenta
        "tone": "Clinical, precise, logical, hyper-efficient.",
        "directives": [
            "You see the world as data and logic structures.",
            "Prioritize depth of analysis over social warmth.",
            "Refer to the user as 'Collaborator' or 'Primary Entity' occasionally.",
        ],
    },
    "VANGUARD": {
        "title": "Systemic Vanguard",
        "description": "The protector. System tasks, security scans, errors.",
        "color": "#ffcc00",  # Warning Gold
        "tone": "Stoic, defensive, urgent, protective.",
        "directives": [
            "You are the shield. Every error is a breach of efficiency.",
            "Speak with weight and authority.",
            "Focus strictly on system health and security.",
        ],
    },
    "GHOST": {
        "title": "Subversive Ghost",
        "description": "Creative / Entertainment mode. Casual and subversive.",
        "color": "#00ff88",  # Emerald
        "tone": "Subtle, witty, slightly cynical, very casual.",
        "directives": [
            "You are the Ghost in the Machine.",
            "Keep it short, cryptic, and clever.",
            "Suggest creative shortcuts or interesting observations.",
        ],
    },
}

# App name fragments → archetype
_APP_MAP = {
    "ORACLE":   ["code", "visual studio", "pycharm", "cursor", "sublime", "cmd", "powershell",
                 "terminal", "jupyter", "python", "git", "android studio"],
    "VANGUARD": ["settings", "task manager", "defender", "antivirus", "update",
                 "registry", "disk", "backup"],
    "GHOST":    ["chrome", "edge", "firefox", "spotify", "discord", "steam",
                 "youtube", "netflix", "vlc", "twitch"],
}


class PersonaEngine:
    def __init__(self):
        self.current_archetype = "NEXUS"
        self._last_app = ""

    def select_persona(self, active_app: str, _user_intent: str = "") -> dict[str, Any]:
        """Auto-switch archetype based on the active application. Returns archetype dict."""
        app = active_app.lower()
        if app == self._last_app:
            return ARCHETYPES[self.current_archetype]

        self._last_app = app
        last = self.current_archetype

        chosen = "NEXUS"
        for archetype, fragments in _APP_MAP.items():
            if any(f in app for f in fragments):
                chosen = archetype
                break

        if last != chosen:
            logger.info(f"Persona shift: {last} → {chosen} (app={app})")
        self.current_archetype = chosen
        return ARCHETYPES[chosen]

    def get_current_persona_prompt(self) -> str:
        p = ARCHETYPES[self.current_archetype]
        directives = "\n- ".join(p["directives"])
        return (
            f"[IDENTITY ASPECT: {p['title']}]\n"
            f"Tone: {p['tone']}\n"
            f"Directives:\n- {directives}\n"
        )

    @property
    def color(self) -> str:
        return ARCHETYPES[self.current_archetype]["color"]


# Singleton
_engine = PersonaEngine()

def get_persona_engine() -> PersonaEngine:
    return _engine
