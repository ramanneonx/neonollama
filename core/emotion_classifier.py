"""
N.E.O.N Emotion Classifier
Maps text sentiment to Desktop Mate animation states.
Ultra-lightweight — no ML, pure keyword heuristics for zero latency.
"""
import re

_HAPPY = {"great", "awesome", "perfect", "love", "excellent", "amazing", "fantastic",
          "wonderful", "brilliant", "congrats", "congratulations", "nice", "good job",
          "well done", "thanks", "thank", "done", "complete", "success", "yay"}

_SAD = {"sorry", "apolog", "unfortunat", "fail", "error", "broke", "problem",
        "issue", "wrong", "bad", "couldn't", "can't", "unable", "stuck"}

_EXCITED = {"open", "launch", "start", "go", "play", "run", "execute", "fire",
            "now", "quick", "fast", "immediately", "urgent"}

_THINKING = {"analyz", "check", "search", "find", "look", "scan", "process",
             "think", "calculat", "research", "investigat"}

_ALERT = {"warning", "alert", "danger", "critical", "high", "spike", "low disk",
          "temperature", "overheat", "virus", "threat"}


def classify_emotion(text: str, default: str = "talking") -> str:
    """
    Classify text into an emotion state for Desktop Mate.
    Returns: talking | happy | sad | excited | thinking | alert | idle
    """
    t = text.lower()
    words = set(re.findall(r'\b\w+\b', t))

    if any(a in t for a in _ALERT):
        return "alert"
    if any(w in words for w in _SAD):
        return "sad"
    if any(w in words for w in _HAPPY):
        return "happy"
    if any(w in words for w in _EXCITED):
        return "excited"
    if any(w in words for w in _THINKING):
        return "thinking"

    return default
