"""
N.E.O.N. v2.1 Verification Script
Tests core perception and proactive modules for basic functionality and threading stability.
"""
import time
import logging
import threading
import sys
import os

# Add current dir to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neon.verify")

def test_screen_and_ocr():
    logger.info("--- Testing Screen & OCR Integration ---")
    try:
        from perception.screen_watcher import get_watcher
        from perception.ocr_fast import get_ocr
        
        watcher = get_watcher()
        ocr = get_ocr()
        
        # Subscribe OCR to screen frames
        watcher.subscribe(ocr.process_frame_async)
        
        # Start watcher for 5 seconds
        watcher.start()
        logger.info("Watcher started. Waiting for frames...")
        time.sleep(5)
        watcher.stop()
        
        logger.info(f"Stats: {watcher.stats}")
        if watcher.stats['frames_grabbed'] > 0:
            logger.info("✅ Screen capture successful.")
        else:
            logger.warning("❌ No frames grabbed. Check monitor detection.")
            
        logger.info("✅ OCR module check complete.")
    except Exception as e:
        logger.error(f"❌ Screen/OCR test failed: {e}")

def test_proactive_engine():
    logger.info("--- Testing Proactive Engine ---")
    try:
        from core.proactive_engine import get_proactive_engine
        from core.background_agents import suggestion_queue
        
        proactive = get_proactive_engine()
        
        # Manually inject a trigger into context
        from core.context_engine import update_context
        update_context("ocr_content", "SyntaxError: invalid syntax at line 10")
        
        # Trigger check
        proactive._check_triggers()
        
        # Check queue
        try:
            msg = suggestion_queue.get_nowait()
            logger.info(f"✅ Proactive suggestion received: {msg}")
        except:
            logger.warning("❌ No suggestion triggered for SyntaxError.")
            
    except Exception as e:
        logger.error(f"❌ Proactive test failed: {e}")

if __name__ == "__main__":
    logger.info("Starting N.E.O.N. v2.1 Verification...")
    test_screen_and_ocr()
    test_proactive_engine()
    logger.info("Verification Complete.")
