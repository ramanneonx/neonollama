"""
N.E.O.N Workflow Learner
Detects behavioral patterns and generates automation suggestions.
Runs in background, distills recent action logs into habits.
"""
import logging
import time

logger = logging.getLogger("neon.workflow_learner")


class WorkflowLearner:
    def __init__(self, check_interval: int = 3600):
        self.interval = check_interval

    def start(self):
        import threading
        t = threading.Thread(target=self._loop, daemon=True, name="neon-workflow-learner")
        t.start()

    def _loop(self):
        time.sleep(60)  # Initial delay
        while True:
            try:
                self._analyze()
            except Exception as e:
                logger.debug(f"Workflow learner error: {e}")
            time.sleep(self.interval)

    def _analyze(self):
        """Analyze recent actions for patterns and push automation suggestions."""
        try:
            from memory.long_term import get_frequent_actions
            from core.background_agents import suggestion_queue

            frequent = get_frequent_actions(top=5)
            if not frequent:
                return

            # Example: if "open chrome" is top command, suggest a shortcut tip
            top_cmd = frequent[0].lower()
            if "open chrome" in top_cmd:
                suggestion_queue.put(
                    "[WORKFLOW] You open Chrome a lot. Want me to make it a voice trigger?"
                )
            elif "screenshot" in top_cmd:
                suggestion_queue.put(
                    "[WORKFLOW] Frequent screenshots detected. Want auto-organize enabled?"
                )
        except Exception as e:
            logger.debug(f"Workflow analyze error: {e}")


# Singleton
_learner = WorkflowLearner()

def get_workflow_learner() -> WorkflowLearner:
    return _learner
