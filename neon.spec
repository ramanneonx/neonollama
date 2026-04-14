# -*- mode: python ; coding: utf-8 -*-
"""
Neon PyInstaller Spec
Bundles the entire Neon project into a single Neon.exe.

Build:  pyinstaller neon.spec
Output: dist/Neon.exe
"""

import os

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('config.yaml', '.'),
        ('frontend', 'frontend'),
        ('assets/mate', 'assets/mate'),
        ('neon.ico', '.'),
        ('README_FOR_FRIENDS.txt', '.'),
    ],
    hiddenimports=[
        # Core
        'core.config_loader', 'core.wake_word', 'core.stt', 'core.tts',
        'core.intent_router', 'core.confirmation', 'core.neon_brain',
        'core.context_engine', 'core.background_agents',
        # Modes
        'modes.system_mode', 'modes.ollama_mode', 'modes.api_mode',
        # Memory
        'memory.short_term', 'memory.long_term', 'memory.personality',
        # System tasks
        'system_tasks.file_ops', 'system_tasks.app_control',
        'system_tasks.window_mgmt', 'system_tasks.browser_control',
        'system_tasks.system_settings', 'system_tasks.task_runner',
        # Frontend
        'frontend.neon_window',
        # Dependencies
        'webview', 'webview.platforms.winforms',
        'clr_loader', 'pythonnet',
        'pystray', 'PIL', 'PIL.Image', 'PIL.ImageDraw',
        'pyautogui', 'psutil', 'pyttsx3', 'yaml', 'requests',
        'langchain', 'langchain_core', 'langchain_community',
        'langchain_ollama', 'langchain_openai',
        'win32gui', 'win32con', 'win32api',
        'pygetwindow', 'pynput',
        'speech_recognition', 'edge_tts',
        'uvicorn', 'fastapi', 'pydantic',
        # Perception v2 & Cognitive
        'mss', 'cv2', 'numpy', 'pytesseract', 'PIL', 'PIL.Image',
        'vosk', 'customtkinter', 'pyperclip', 'sentence_transformers', 'chromadb',
        'huggingface_hub', 'tokenizers', 'importlib_metadata',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'scipy', 'pandas', 'jupyter', 'notebook', 'tkinter.test'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='NeonAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # No CMD window — native desktop app
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='neon.ico' if os.path.exists('neon.ico') else None,
)
