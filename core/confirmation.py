"""
N.E.O.N Confirmation & Security Engine
Risk-gated execution with audit logging.
Risky actions require explicit confirmation via voice or text.
"""
import os
import re
import logging
import datetime
from enum import Enum

from core.path_utils import get_persistent_path

logger = logging.getLogger("neon.confirmation")

AUDIT_LOG = os.path.join(get_persistent_path("data"), "neon_audit.log")


class Risk(Enum):
    LOW    = 1
    MEDIUM = 2
    HIGH   = 3


class SecurityBlockedError(Exception):
    pass


TOOL_RISK_MAP: dict[str, Risk] = {
    "get_time":               Risk.LOW,
    "duckduckgo_search":      Risk.LOW,
    "take_screenshot":        Risk.LOW,
    "system_status":          Risk.LOW,
    "analyze_screen":         Risk.LOW,
    "execute_system_command": Risk.MEDIUM,
    "manage_file_system":     Risk.MEDIUM,
    "change_or_download_wallpaper": Risk.MEDIUM,
    "send_whatsapp_message":  Risk.MEDIUM,
    "run_powershell":         Risk.HIGH,
    "scan_files_for_viruses": Risk.HIGH,
}

RISKY_KEYWORDS = ["delete", "shutdown", "restart", "format", "uninstall", "empty", "wipe", "kill"]


def _get_blocked_patterns() -> list[str]:
    try:
        from core.config_loader import get_config
        return get_config().get("security", {}).get("blocked_patterns", [])
    except Exception:
        return [r"format\s+[a-z]:", r"rm\s+-rf\s+/", r"shutdown\s*/[srf]", r"bcdedit", r"diskpart"]


def validate(command: str) -> bool:
    """Block against hard-coded dangerous regex patterns."""
    cmd = command.lower()
    for pattern in _get_blocked_patterns():
        if re.search(pattern, cmd):
            raise SecurityBlockedError(
                f"Command blocked by security policy (pattern: '{pattern}'). "
                "Requires explicit override."
            )
    return True


def needs_confirmation(action: str) -> bool:
    return any(kw in action.lower() for kw in RISKY_KEYWORDS)


def parse_confirmation(text: str) -> bool:
    return bool(text) and any(
        w in text.lower() for w in ["yes", "sure", "confirm", "do it", "go ahead", "proceed", "yep", "yeah"]
    )


def ask_confirmation_voice(action_description: str) -> bool:
    from core.tts import speak
    from core.stt import listen_and_transcribe
    speak(f"Are you sure you want to {action_description}? Say yes to confirm.")
    response = listen_and_transcribe(duration=5)
    return parse_confirmation(response)


def _get_threshold() -> Risk:
    try:
        from core.config_loader import get_config
        level = get_config().get("security", {}).get("permission_threshold", "MEDIUM")
        return Risk[level.upper()]
    except Exception:
        return Risk.MEDIUM


def check_permission(tool: str, command: str) -> bool:
    risk = TOOL_RISK_MAP.get(tool, Risk.MEDIUM)
    if tool == "manage_file_system" and "delete" in command.lower():
        risk = Risk.HIGH
    threshold = _get_threshold()
    if risk.value > threshold.value:
        raise SecurityBlockedError(
            f"Permission required: '{tool}' is {risk.name} risk. Reply 'yes' to confirm."
        )
    return True


def audit_log(tool: str, command: str, risk: Risk, outcome: str, blocked: bool = False):
    try:
        os.makedirs(os.path.dirname(AUDIT_LOG), exist_ok=True)
        status = "BLOCKED" if blocked else "ALLOWED"
        ts     = datetime.datetime.now().isoformat(timespec="seconds")
        line   = f"{ts} | {status} | {risk.name} | tool={tool} | cmd={command[:150]!r} | result={outcome[:150]!r}\n"
        with open(AUDIT_LOG, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def secure_execute(tool_name: str, command: str, fn, *args, **kwargs) -> str:
    """Security pipeline: validate → permission → execute → audit."""
    risk = TOOL_RISK_MAP.get(tool_name, Risk.MEDIUM)
    try:
        validate(command)
        check_permission(tool_name, command)
    except SecurityBlockedError as e:
        audit_log(tool_name, command, risk, str(e), blocked=True)
        return f"⛔ {e}"
    try:
        result = fn(*args, **kwargs)
        audit_log(tool_name, command, risk, str(result)[:200])
        return result
    except Exception as e:
        audit_log(tool_name, command, risk, f"ERROR: {e}")
        return f"Execution error: {e}"


def get_recent_audit(lines: int = 20) -> str:
    try:
        with open(AUDIT_LOG, "r", encoding="utf-8") as f:
            return "".join(f.readlines()[-lines:])
    except FileNotFoundError:
        return "No audit log yet."
