"""
使用简化版app和socket
"""
from pathlib import Path
import shutil

web_dir = Path(__file__).parent / 'backend' / 'web'

print("Backing up original files...")
shutil.copy(web_dir / 'app.py', web_dir / 'app.py.backup')
shutil.copy(web_dir / 'socket.py', web_dir / 'socket.py.backup')

print("Switching to simple versions...")
shutil.copy(web_dir / 'app_simple.py', web_dir / 'app.py')
shutil.copy(web_dir / 'socket_simple.py', web_dir / 'socket.py')

print("Done!")
