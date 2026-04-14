# N.E.O.N. — Full System Rebuild Plan

## Architecture
- main.py → Boot orchestrator
- config.yaml → Master config
- core/ → Brain, TTS, STT, Context, Persona, Agents, Wake Word, Intent
- perception/ → OCR, Screen Watcher, Process Monitor, Vision Engine
- modes/ → System, Ollama, API
- memory/ → Short-term, Long-term
- system_tasks/ → App control, File ops, Browser, Settings, Task Runner
- frontend/ → HTML + CSS + JS (holographic UI)
- web_server.py → FastAPI server
- tray.py → System tray

## Rebuild Order
1. config.yaml — master config (DONE)
2. core/path_utils.py
3. core/config_loader.py
4. core/emotion_classifier.py
5. memory/short_term.py
6. memory/long_term.py
7. memory/personality.py
8. core/tts.py
9. core/stt.py
10. core/wake_word.py
11. core/confirmation.py
12. core/persona_engine.py
13. core/context_engine.py
14. core/intent_router.py
15. core/architect.py
16. core/workflow_learner.py
17. core/proactive_engine.py
18. core/mate_server.py
19. core/vmate.py
20. modes/system_mode.py
21. modes/ollama_mode.py
22. modes/api_mode.py
23. system_tasks/ (all 6 files)
24. perception/ocr_fast.py
25. perception/screen_watcher.py
26. perception/process_monitor.py
27. perception/vision_engine.py
28. perception/mouse_monitor.py
29. core/background_agents.py
30. core/neon_brain.py
31. web_server.py
32. frontend/style.css
33. frontend/orb.js
34. frontend/script.js
35. frontend/index.html
36. frontend/neon_window.py
37. tray.py
38. main.py
39. requirements.txt
40. Start_Neon.bat
