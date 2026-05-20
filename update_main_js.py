"""
更新main.js为简化版
"""
from pathlib import Path
import shutil

frontend_dir = Path(__file__).parent / 'frontend' / 'js'
static_dir = Path(__file__).parent / 'backend' / 'web' / 'static' / 'js'

print("Updating main.js...")

simple_js = frontend_dir / 'main_simple.js'
if simple_js.exists():
    shutil.copy(simple_js, frontend_dir / 'main.js')
    shutil.copy(simple_js, static_dir / 'main.js')
    print("Updated!")
else:
    print("Error: main_simple.js not found!")
