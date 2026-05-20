"""
测试静态文件路径配置
"""
from pathlib import Path
import sys

# 添加项目根目录
sys.path.insert(0, str(Path(__file__).parent))

# 检查路径
frontend_path = Path(__file__).parent / 'frontend'
css_path = frontend_path / 'css' / 'style.css'
js_path = frontend_path / 'js' / 'main.js'

print("=" * 60)
print("静态文件路径检查")
print("=" * 60)
print(f"前端目录: {frontend_path}")
print(f"  存在: {frontend_path.exists()}")
print(f"CSS文件: {css_path}")
print(f"  存在: {css_path.exists()}")
print(f"JS文件: {js_path}")
print(f"  存在: {js_path.exists()}")

if frontend_path.exists():
    print("\n前端目录内容:")
    for item in frontend_path.rglob('*'):
        if item.is_file():
            print(f"  {item.relative_to(frontend_path)}")
