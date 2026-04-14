from core.path_utils import get_bundle_path, get_persistent_path
import os

print("--- N.E.O.N. Path Verification ---")
bundle_root = get_bundle_path()
persistent_root = get_persistent_path()

print(f"Bundle Root: {bundle_root}")
print(f"Persistent Root: {persistent_root}")

# Test sub-paths
config_path = get_persistent_path("config.yaml")
frontend_path = get_bundle_path("frontend")

print(f"Config Path: {config_path}")
print(f"Frontend Path: {frontend_path}")

# Check if persistent root exists (should be created by get_persistent_path)
if os.path.exists(persistent_root):
    print("✅ Persistent root directory created successfully.")
else:
    print("❌ Persistent root directory missing.")
