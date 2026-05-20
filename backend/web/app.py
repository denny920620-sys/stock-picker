"""
Flask Web 应用主入口 - 简化版（不依赖Socket.io）
"""
from flask import Flask
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

app = Flask(__name__,
            template_folder=str(Path(__file__).parent / 'templates'),
            static_folder=str(Path(__file__).parent / 'static'),
            static_url_path='/static')

app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'

# 导入路由
from backend.web import routes

# 仅用于直接运行
if __name__ == '__main__':
    print("=" * 60)
    print("  股票选股系统 - Web 界面")
    print("=" * 60)
    print("  访问地址: http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
