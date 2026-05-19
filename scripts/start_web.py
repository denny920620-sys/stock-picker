
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
股票选股系统 - Web 界面启动脚本
用于启动 Flask Web 服务
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 检查依赖是否已安装
try:
    from flask import Flask
    from flask_socketio import SocketIO
except ImportError:
    print("=" * 60)
    print("  缺少依赖！请先运行:")
    print("  pip install -r requirements.txt")
    print("=" * 60)
    sys.exit(1)

# 检查核心模块是否可用
try:
    # 导入主应用
    from backend.web.app import socketio, app
except Exception as e:
    print("=" * 60)
    print(f"  导入模块失败: {e}")
    print("=" * 60)
    sys.exit(1)


def main():
    """主函数"""
    print("=" * 60)
    print("  股票选股系统 - Web 界面")
    print("=" * 60)
    print()
    print("  系统信息:")
    print(f"  Python 版本: {sys.version}")
    print(f"  项目路径: {Path(__file__).parent.parent}")
    print()
    print("=" * 60)
    print("  访问地址: http://localhost:5000")
    print("  按 Ctrl+C 停止服务")
    print("=" * 60)
    print()

    # 启动服务
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)


if __name__ == '__main__':
    main()
