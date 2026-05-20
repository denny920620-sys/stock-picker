"""
使用完整版路由
"""
from pathlib import Path
import shutil

routes_dir = Path(__file__).parent / 'backend' / 'web'
routes_file = routes_dir / 'routes.py'
complete_file = routes_dir / 'routes_complete.py'

print("Switching to complete routes...")
if complete_file.exists():
    shutil.copy(complete_file, routes_file)
    print("Done! Now restart your web server.")
else:
    print("Error: routes_complete.py not found!")
