"""
Neon Personality & User Behavior Profiling
Tracks usage patterns, time-of-day habits, and builds a user profile.
"""
import datetime
import logging
from collections import Counter

logger = logging.getLogger("neon.memory.personality")


def detect_patterns() -> list[str]:
    """Analyze action history for time-based patterns."""
    patterns = []
    try:
        from memory.long_term import _get_db
        conn = _get_db()

        # Morning habits (before 10am)
        cursor = conn.execute("SELECT command FROM actions WHERE hour < 10")
        morning = [row[0] for row in cursor.fetchall()]
        if morning:
            top = Counter(morning).most_common(1)[0][0]
            patterns.append(f"Morning routine: '{top[:60]}'")

        # Night habits (after 9pm)
        cursor = conn.execute("SELECT command FROM actions WHERE hour >= 21")
        night = [row[0] for row in cursor.fetchall()]
        if night:
            top = Counter(night).most_common(1)[0][0]
            patterns.append(f"Night routine: '{top[:60]}'")

        # Most active hour
        cursor = conn.execute(
            "SELECT hour, COUNT(*) as cnt FROM actions GROUP BY hour ORDER BY cnt DESC LIMIT 1"
        )
        row = cursor.fetchone()
        if row:
            patterns.append(f"Most active hour: {row[0]}:00 ({row[1]} commands)")

        conn.close()
    except Exception as e:
        logger.error(f"Pattern detection failed: {e}")
    return patterns


def get_top_apps(top: int = 3) -> list[str]:
    """Get most frequently opened apps."""
    try:
        from memory.long_term import _get_db
        conn = _get_db()
        cursor = conn.execute(
            "SELECT command FROM actions WHERE command LIKE '%open%' ORDER BY timestamp DESC LIMIT 50"
        )
        apps = []
        for row in cursor.fetchall():
            cmd = row[0].lower()
            if "open" in cmd:
                app_name = cmd.replace("open", "").strip()
                if app_name:
                    apps.append(app_name)
        conn.close()
        if apps:
            return [item[0] for item in Counter(apps).most_common(top)]
        return []
    except Exception:
        return []


def build_personality_context() -> str:
    """Build a personality context string for prompt injection."""
    parts = []

    patterns = detect_patterns()
    if patterns:
        parts.append("Behavior habits: " + "; ".join(patterns))

    apps = get_top_apps()
    if apps:
        parts.append(f"Loves using: {', '.join(apps)}")

    now = datetime.datetime.now()
    hour = now.hour
    if hour < 6:
        parts.append("Heads up — it's the middle of the night. User might be tired or grinding on something.")
    elif hour < 9:
        parts.append("Early morning. User's probably just getting started.")
    elif hour >= 22:
        parts.append("Late night. Keep it sharp and quick.")

    return "[User context] " + " | ".join(parts) if parts else ""
