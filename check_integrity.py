import sys, os
sys.path.insert(0, r"c:\Users\Admin\AndroidStudioProjects\mind timer")
os.chdir(r"c:\Users\Admin\AndroidStudioProjects\mind timer")
errors = []

modules = [
    'core.path_utils',
    'core.config_loader',
    'core.emotion_classifier',
    'memory.short_term',
    'core.confirmation',
    'core.persona_engine',
    'core.context_engine',
    'core.intent_router',
    'core.architect',
    'core.proactive_engine',
    'core.mate_server',
    'core.workflow_learner',
    'memory.long_term',
    'modes.system_mode',
    'modes.ollama_mode',
    'modes.api_mode',
    'system_tasks.task_runner',
    'core.background_agents',
    'core.neon_brain',
]

for m in modules:
    try:
        __import__(m)
        print(f'  OK  {m}')
    except ImportError as e:
        print(f'  IMPORT  {m}: {e}')
        errors.append((m, str(e)))
    except Exception as e:
        print(f'  !!  {m}: {e}')
        errors.append((m, str(e)))

print()
if errors:
    print(f'FAILURES: {len(errors)}/{len(modules)}')
    for m, e in errors:
        print(f'  - {m}: {e}')
else:
    print(f'REBUILD COMPLETE: ALL {len(modules)} MODULES IMPORT CLEANLY')
