"""
简单的Flask测试，验证静态文件
"""
from flask import Flask, send_from_directory
from pathlib import Path
import sys

# 添加项目根目录
sys.path.insert(0, str(Path(__file__).parent))

# 初始化Flask
app = Flask(__name__,
            template_folder=str(Path(__file__).parent / 'backend' / 'web' / 'templates'),
            static_folder=str(Path(__file__).parent / 'frontend'),
            static_url_path='/static')


@app.route('/')
def index():
    """测试首页"""
    html_content = '''
<!DOCTYPE html>
<html>
<head>
    <title>测试</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div style="padding: 20px;">
        <h1>Flask测试页面</h1>
        <p>如果看到有样式的页面，说明CSS加载成功！</p>
        <p><a href="/static/css/style.css">点击这里查看CSS文件</a></p>
        <p><a href="/static/js/main.js">点击这里查看JS文件</a></p>
    </div>
</body>
</html>
    '''
    return html_content


@app.route('/test-css')
def test_css():
    """直接测试CSS"""
    css_path = Path(__file__).parent / 'frontend' / 'css' / 'style.css'
    if css_path.exists():
        return send_from_directory(str(css_path.parent), css_path.name)
    return "CSS文件不存在"


if __name__ == '__main__':
    print("=" * 60)
    print("Flask静态文件测试")
    print("=" * 60)
    print(f"静态文件夹: {app.static_folder}")
    print(f"模板文件夹: {app.template_folder}")
    print(f"静态URL路径: {app.static_url_path}")
    print()
    print("访问: http://localhost:5001")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5001, debug=True)
