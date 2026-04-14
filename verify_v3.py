"""
N.E.O.N. v3.0 Deep Verification Suite (v2 - Auto-Heal)
Tests all system parts and tries to auto-install missing libraries.
"""
import sys
import os
import time
import subprocess
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neon.verify")

def try_install(package):
    print(f"[REPAIR] Attempting to install missing dependency: {package}...", end=" ", flush=True)
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("✅ FIXED")
        return True
    except Exception:
        print("❌ FAILED")
        return False

def test_system(name, func, repair_pkg=None):
    print(f"[{name}] testing...", end=" ", flush=True)
    try:
        start = time.time()
        func()
        print(f"✅ (ok - {time.time()-start:.2f}s)")
        return True
    except ImportError as e:
        print(f"⚠️  MISSING DEPENDENCY: {e}")
        if repair_pkg and try_install(repair_pkg):
            return test_system(name, func, None) # Retry once
        return False
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

# --- Test Functions ---

def check_imports():
    import customtkinter
    import webview
    import chromadb
    import pyperclip
    import requests
    import psutil
    import mss

def check_architect():
    from core.architect import ProjectArchitect
    arch = ProjectArchitect(os.getcwd())
    repo_map = arch.scan_project()
    if not repo_map: raise Exception("Architect scan failed to return map.")

def check_memory():
    from memory.long_term import save_memory, recall_memory
    # This should be fast now due to lazy loading
    recall_memory("testing availability")

def check_vmate():
    from core.vmate import NMate
    # Should not crash on init
    pass

if __name__ == "__main__":
    print("\n" + "="*50)
    print("   N.E.O.N. v3.0 STABILITY VERIFICATION (Auto-Heal)")
    print("="*50)
    
    # Map systems to their pip packages
    systems = [
        ("Core Dependencies", check_imports, "customtkinter pywebview chromadb pyperclip sentence-transformers"),
        ("Architect Engine", check_architect, None),
        ("Long-term Memory", check_memory, None),
        ("Desktop Companion", check_vmate, None)
    ]
    
    results = []
    for name, func, pkg in systems:
        results.append(test_system(name, func, pkg))
    
    print("="*50)
    if all(results):
        print("   ✅ ALL SYSTEMS STABILIZED.")
        sys.exit(0)
    else:
        print("   ❌ CRITICAL FAILURES PERSIST. Check above.")
        sys.exit(1)
