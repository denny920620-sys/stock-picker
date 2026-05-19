
"""
Flask Web 应用主入口
提供 HTTP 服务和 Socket.io 实时推送
"""
from flask import Flask
from flask_socketio import SocketIO
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# 初始化 Flask 应用
app = Flask(__name__,
            template_folder=str(Path(__file__).parent / 'templates'),
            static_folder=str(Path(__file__).parent.parent.parent / 'frontend'),
            static_url_path='/static')

app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'  # TODO: 生产环境使用环境变量

# 初始化 Socket.io
socketio = SocketIO(app, cors_allowed_origins="*")

# 导入路由和 Socket 处理器（延迟导入避免循环依赖）
from backend.web import routes
from backend.web import socket

# 启动定时通知线程（仅开发用）
socket.start_notice_thread()

# 仅用于直接运行
if __name__ == '__main__':
    print("=" * 60)
    print("  股票选股系统 - Web 界面")
    print("=" * 60)
    print("  访问地址: http://localhost:5000")
    print("=" * 60)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
