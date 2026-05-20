"""
修复静态文件问题
"""
from pathlib import Path
import shutil

# 路径设置
project_root = Path(__file__).parent
frontend_dir = project_root / 'frontend'
flask_static_dir = project_root / 'backend' / 'web' / 'static'
flask_templates_dir = project_root / 'backend' / 'web' / 'templates'

print("=" * 60)
print("修复静态文件问题")
print("=" * 60)

# 1. 创建Flask的static目录
print(f"\n1. 创建Flask static目录: {flask_static_dir}")
flask_static_dir.mkdir(exist_ok=True)

# 2. 复制CSS文件
css_src = frontend_dir / 'css'
css_dst = flask_static_dir / 'css'
if css_src.exists():
    print(f"2. 复制CSS目录: {css_src} -> {css_dst}")
    if css_dst.exists():
        shutil.rmtree(css_dst)
    shutil.copytree(css_src, css_dst)
else:
    print(f"   警告: CSS目录不存在: {css_src}")

# 3. 复制JS文件
js_src = frontend_dir / 'js'
js_dst = flask_static_dir / 'js'
if js_src.exists():
    print(f"3. 复制JS目录: {js_src} -> {js_dst}")
    if js_dst.exists():
        shutil.rmtree(js_dst)
    shutil.copytree(js_src, js_dst)
else:
    print(f"   警告: JS目录不存在: {js_src}")

# 4. 验证
print(f"\n4. 验证结果:")
print(f"   static/css: {(flask_static_dir / 'css' / 'style.css').exists()}")
print(f"   static/js: {(flask_static_dir / 'js' / 'main.js').exists()}")

# 5. 更新app.py使用本地static目录
print(f"\n5. 更新app.py配置...")
app_py = project_root / 'backend' / 'web' / 'app.py'
if app_py.exists():
    app_content = app_py.read_text(encoding='utf-8')
    # 更新static_folder配置
    old_config = '''static_folder=str(project_root / 'frontend'),'''
    new_config = '''static_folder=str(Path(__file__).parent / 'static'),'''

    if old_config in app_content:
        app_content = app_content.replace(old_config, new_config)
        app_py.write_text(app_content, encoding='utf-8')
        print("   app.py已更新为使用本地static目录")
    else:
        print("   警告: 未找到需要替换的配置")

print("\n完成！现在可以重新启动Web服务器测试。")
