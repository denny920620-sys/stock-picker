"""
测试路由导入（简单版）
"""
from pathlib import Path
import sys

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("Testing module imports...")
print()

# Test 1: Basic Flask
try:
    from flask import render_template, jsonify, request
    print("[OK] Flask imported")
except Exception as e:
    print(f"[FAIL] Flask: {e}")
    sys.exit(1)

# Test 2: Try importing routes
try:
    print("Testing routes import...")
    from backend.web.routes import app
    print("[OK] Routes imported")
except Exception as e:
    print(f"[FAIL] Routes: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("All imports OK!")
