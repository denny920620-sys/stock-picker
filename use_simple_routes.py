"""
使用简化版路由
"""
from pathlib import Path
import shutil

routes_dir = Path(__file__).parent / 'backend' / 'web'
routes_file = routes_dir / 'routes.py'
backup_file = routes_dir / 'routes.py.backup'
simple_file = routes_dir / 'routes_simple.py'

print("Backing up routes.py...")
if routes_file.exists():
    shutil.copy(routes_file, backup_file)
    print(f"Backup created: {backup_file}")

print("Replacing with simple version...")
if simple_file.exists():
    shutil.copy(simple_file, routes_file)
    print("Replaced successfully!")
    print("\nNow restart your web server and test.")
else:
    print("Error: routes_simple.py not found!")
