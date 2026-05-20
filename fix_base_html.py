"""
修改base.html，移除socket.io
"""
from pathlib import Path

base_html = Path(__file__).parent / 'backend' / 'web' / 'templates' / 'base.html'

content = base_html.read_text(encoding='utf-8')

# 移除socket.io脚本
old_script = '''    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/socket.io-client@4.7.2/dist/socket.io.min.js"></script>
    <script src="/static/js/main.js"></script>'''

new_script = '''    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script src="/static/js/main.js"></script>'''

content = content.replace(old_script, new_script)

base_html.write_text(content, encoding='utf-8')

print("base.html updated!")
