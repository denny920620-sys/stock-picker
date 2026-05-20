
/**
 * 股票监控页面 JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    loadSummary();
    loadPositions();
    loadTrades();
    initEventListeners();
});

function initEventListeners() {
    const addBtn = document.getElementById('add-position-btn');
    if (addBtn) {
        addBtn.addEventListener('click', showAddModal);
    }
}

async function loadSummary() {
    try {
        const response = await fetch('/api/portfolio/summary');
        const result = await response.json();
        if (result.success) {
            renderSummary(result.summary);
        }
    } catch (error) {
        console.error('加载失败:', error);
    }
}

function renderSummary(summary) {
    const elTotalMV = document.getElementById('total-market-value');
    const elTotalPNL = document.getElementById('total-pnl');
    const elPNLRatio = document.getElementById('pnl-ratio');
    const elPosCount = document.getElementById('position-count');
    const elTotalTrades = document.getElementById('total-trades');
    const elWinCount = document.getElementById('win-count');
    const elLossCount = document.getElementById('loss-count');

    if (elTotalMV) elTotalMV.textContent = formatNumber(summary.total_market_value, 0);
    if (elTotalPNL) {
        elTotalPNL.textContent = (summary.total_pnl >= 0 ? '+' : '') + formatNumber(summary.total_pnl, 2);
        elTotalPNL.className = summary.total_pnl >= 0 ? 'positive' : 'negative';
    }
    if (elPNLRatio) {
        elPNLRatio.textContent = (summary.pnl_ratio >= 0 ? '+' : '') + formatNumber(summary.pnl_ratio, 2) + '%';
        elPNLRatio.className = summary.pnl_ratio >= 0 ? 'positive' : 'negative';
    }
    if (elPosCount) elPosCount.textContent = summary.position_count;
    if (elTotalTrades) elTotalTrades.textContent = summary.total_trades;
    if (elWinCount) elWinCount.textContent = summary.win_count;
    if (elLossCount) elLossCount.textContent = summary.loss_count;
}

async function loadPositions() {
    try {
        const response = await fetch('/api/portfolio/positions');
        const result = await response.json();
        if (result.success) {
            renderPositions(result.positions || []);
        }
    } catch (error) {
        console.error('加载失败:', error);
    }
}

function renderPositions(positionsList) {
    const tbody = document.getElementById('positions-body');
    if (!tbody) return;

    if (!positionsList || positionsList.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">暂无持仓，请点击"添加持仓"按钮添加</td></tr>';
        return;
    }

    tbody.innerHTML = positionsList.map(pos => `
        <tr>
            <td>${pos.code}</td>
            <td>${pos.name || pos.code}</td>
            <td>${pos.quantity || 0}</td>
            <td>${formatNumber(pos.cost_price, 2)}</td>
            <td>${formatNumber(pos.current_price, 2)}</td>
            <td class="${(pos.pnl || 0) >= 0 ? 'positive' : 'negative'}">
                ${(pos.pnl || 0) >= 0 ? '+' : ''}${formatNumber(pos.pnl, 2)}
            </td>
            <td>
                <button class="btn btn-small btn-danger" onclick="removePosition('${pos.code}')">删除</button>
            </td>
        </tr>
    `).join('');
}

async function loadTrades() {
    try {
        const response = await fetch('/api/portfolio/trades');
        const result = await response.json();
        if (result.success) {
            renderTrades(result.trades || []);
        }
    } catch (error) {
        console.error('加载失败:', error);
    }
}

function renderTrades(tradesList) {
    const tbody = document.getElementById('trades-body');
    if (!tbody) return;

    if (!tradesList || tradesList.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">暂无交易记录</td></tr>';
        return;
    }

    tbody.innerHTML = tradesList.map(trade => `
        <tr>
            <td>${trade.date || '-'}</td>
            <td>${trade.code}</td>
            <td>${trade.name || trade.code}</td>
            <td>${trade.direction || '-'}</td>
            <td>${trade.quantity || 0}</td>
            <td>${formatNumber(trade.price, 2)}</td>
        </tr>
    `).join('');
}

function showAddModal() {
    const code = prompt('请输入股票代码:');
    if (!code) return;
    const name = prompt('请输入股票名称 (可选):', code);
    const qtyStr = prompt('请输入持仓数量:', '100');
    const qty = parseInt(qtyStr) || 100;
    const priceStr = prompt('请输入成本价:', '10.0');
    const price = parseFloat(priceStr) || 10.0;
    addPosition(code, name || code, qty, price);
}

async function addPosition(code, name, quantity, costPrice) {
    try {
        const response = await fetch('/api/portfolio/positions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code: code, name: name, quantity: quantity, cost_price: costPrice })
        });
        const result = await response.json();
        if (result.success) {
            showNotification('添加成功', 'success');
            loadSummary();
            loadPositions();
        } else {
            showNotification(result.message || '添加失败', 'error');
        }
    } catch (error) {
        showNotification('添加失败: ' + error.message, 'error');
    }
}

async function removePosition(code) {
    if (!confirm('确定要删除该持仓吗？')) return;
    try {
        const response = await fetch(`/api/portfolio/positions/${encodeURIComponent(code)}`, { method: 'DELETE' });
        const result = await response.json();
        if (result.success) {
            showNotification('删除成功', 'success');
            loadSummary();
            loadPositions();
        } else {
            showNotification(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showNotification('删除失败: ' + error.message, 'error');
    }
}
