/**
 * 股票选股系统 - 简化版 JavaScript（不依赖WebSocket）
 */

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成');
    // 更新连接状态为模拟已连接
    updateConnectionStatus(true);
});

/**
 * 更新连接状态显示
 */
function updateConnectionStatus(connected) {
    const statusDot = document.getElementById('connection-status');
    const statusText = document.querySelector('.status-text');

    if (statusDot && statusText) {
        if (connected) {
            statusDot.className = 'status-dot status-connected';
            statusText.textContent = '就绪';
        } else {
            statusDot.className = 'status-dot status-disconnected';
            statusText.textContent = '未连接';
        }
    }
}

/**
 * 显示通知
 */
function showNotification(message, type = 'info') {
    console.log(`[${type}] ${message}`);

    // 创建简单的通知元素
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 80px;
        right: 20px;
        padding: 15px 20px;
        background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    notification.textContent = message;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * 格式化数字
 */
function formatNumber(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    if (typeof num !== 'number') num = Number(num);
    if (isNaN(num)) return '--';
    return num.toFixed(decimals).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

/**
 * 格式化金额
 */
function formatCurrency(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    return '¥' + formatNumber(num, decimals);
}

/**
 * 格式化百分比
 */
function formatPercent(num, decimals = 2) {
    if (num === null || num === undefined) return '--';
    if (typeof num !== 'number') num = Number(num);
    const prefix = num >= 0 ? '+' : '';
    return prefix + num.toFixed(decimals) + '%';
}

// 添加CSS动画
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);
