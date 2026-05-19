
"""
Socket.io 事件处理器模块
处理实时推送和客户端消息
"""
from backend.web.app import socketio
from flask_socketio import emit
import time
import threading


def send_system_notice(message):
    """发送系统通知到所有客户端"""
    socketio.emit('system_notice', {
        'message': message,
        'timestamp': time.time()
    })


# 定义 Socket.io 事件处理
@socketio.on('connect')
def handle_connect():
    """客户端连接事件"""
    print("客户端连接")
    # 发送欢迎消息
    emit('system_notice', {
        'message': '欢迎连接股票选股系统！',
        'timestamp': time.time()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开事件"""
    print("客户端断开")


@socketio.on('subscribe_portfolio')
def handle_subscribe_portfolio(data):
    """订阅组合更新事件"""
    print(f"订阅组合更新: {data}")
    # TODO: 实现订阅逻辑


@socketio.on('subscribe_screener')
def handle_subscribe_screener(data):
    """订阅选股更新事件"""
    print(f"订阅选股更新: {data}")
    # TODO: 实现订阅逻辑


@socketio.on('unsubscribe')
def handle_unsubscribe(data):
    """取消订阅事件"""
    print(f"取消订阅: {data}")
    # TODO: 实现取消订阅逻辑


# 定时通知测试（开发用）
def send_periodic_notice():
    """定时发送测试通知"""
    while True:
        time.sleep(30)  # 每30秒一次
        try:
            send_system_notice(f"系统运行正常 - {time.strftime('%H:%M:%S')}")
        except Exception as e:
            print(f"发送通知失败: {e}")


# 启动定时通知线程（仅开发环境）
def start_notice_thread():
    """启动通知线程"""
    thread = threading.Thread(target=send_periodic_notice, daemon=True)
    thread.start()
