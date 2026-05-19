
/**
 * 股票选股系统 - 通用 JavaScript
 */

// 全局变量
let socket = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initSocket();
});

/**
 * 初始化 Socket.io 连接
 */
function initSocket() {
    // 连接到 Socket.io 服务器
    socket = io();

    // 连接成功
    socket.on('connect', function() {
        console.log('WebSocket 连接成功');
        updateConnectionStatus(true);
    });

    // 连接断开
    socket.on('disconnect', function() {
        console.log('WebSocket 连接断开');
        updateConnectionStatus(false);
    });

    // 连接错误
    socket.on('error', function(error) {
        console.error('WebSocket 错误:', error);
        updateConnectionStatus(false);
    });

    // 系统通知
    socket.on('system_notice', function(data) {
        console.log('系统通知:', data);
        showNotification(data.message, 'info');
    });
}

/**
 * 更新连接状态显示
 */
function updateConnectionStatus(connected) {
    const statusDot = document.getElementById('connection-status');
    const statusText = document.querySelector('.status-text');

    if (statusDot &amp;&amp; statusText) {
        if (connected) {
            statusDot.className = 'status-dot status-connected';
            statusText.textContent = '已连接';
        } else {
            statusDot.className = 'status-dot status-disconnected';
            statusText.textContent = '未连接';
        }
    }
}

/**
 * 显示通知（简单实现，后续可优化为弹窗）
 */
function showNotification(message, type = 'info') {
    console.log(`[${type}] ${message}`);

    // 简单的浏览器通知
    if (Notification &amp;&amp; Notification.permission === 'granted') {
        new Notification('股票选股系统', {
            body: message
        });
    }
}

/**
 * 格式化数字
 */
function formatNumber(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    return num.toFixed(decimals);
}

/**
 * 格式化金额
 */
function formatCurrency(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    return '¥' + num.toFixed(decimals);
}

/**
 * 格式化百分比
 */
function formatPercent(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    const prefix = num &gt;= 0 ? '+' : '';
    return prefix + (num * 100).toFixed(decimals) + '%';
}
