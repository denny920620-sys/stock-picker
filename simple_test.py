"""
最简单的Flask测试
"""
from flask import Flask, send_from_directory
from pathlib import Path

app = Flask(__name__)

# 路径设置
project_root = Path(__file__).parent
frontend_dir = project_root / 'frontend'
templates_dir = project_root / 'backend' / 'web' / 'templates'


@app.route('/')
def hello():
    return '''
<!DOCTYPE html>
<html>
<head>
    <title>简单测试</title>
    <style>
        body { font-family: Microsoft YaHei; padding: 40px; background: #f0f0f0; }
        .container { background: white; padding: 30px; border-radius: 10px; max-width: 600px; margin: 0 auto; }
        h1 { color: #3B82F6; }
        .success { color: #10B981; font-weight: bold; }
        .error { color: #EF4444; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Flask 静态文件测试</h1>
        <p>这是一个简单的测试页面</p>
        <p class="success">如果你看到这个页面有样式，说明内联CSS工作正常！</p>
        <hr>
        <p>测试外部文件：</p>
        <ul>
            <li><a href="/test-css">测试CSS文件</a></li>
            <li><a href="/test-js">测试JS文件</a></li>
        </ul>
    </div>
</body>
</html>
    '''


@app.route('/test-css')
def test_css():
    css_file = frontend_dir / 'css' / 'style.css'
    if css_file.exists():
        return send_from_directory(str(css_file.parent), css_file.name)
    return f'<h1>CSS文件不存在</h1><p>路径: {css_file}</p>'


@app.route('/test-js')
def test_js():
    js_file = frontend_dir / 'js' / 'main.js'
    if js_file.exists():
        return send_from_directory(str(js_file.parent), js_file.name)
    return f'<h1>JS文件不存在</h1><p>路径: {js_file}</p>'


if __name__ == '__main__':
    print("=" * 60)
    print("简单Flask测试")
    print("=" * 60)
    print(f"项目目录: {project_root}")
    print(f"前端目录: {frontend_dir}")
    print(f"前端存在: {frontend_dir.exists()}")
    print()
    print("访问: http://localhost:5002")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5002, debug=True)
