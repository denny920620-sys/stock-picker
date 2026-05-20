
/**
 * 自选股页面 JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    loadWatchlist();
    initEventListeners();
});

function initEventListeners() {
    const addBtn = document.getElementById('add-btn');
    if (addBtn) {
        addBtn.addEventListener('click', handleAddStock);
    }

    const stockInput = document.getElementById('stock-input');
    if (stockInput) {
        stockInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleAddStock();
            }
        });
    }
}

async function loadWatchlist() {
    try {
        const response = await fetch('/api/watchlist');
        const result = await response.json();
        if (result.success) {
            renderWatchlist(result.watchlist || []);
        }
    } catch (error) {
        console.error('加载失败:', error);
    }
}

function renderWatchlist(watchlist) {
    const tbody = document.getElementById('watchlist-body');
    if (!tbody) return;

    if (!watchlist || watchlist.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center">暂无数据</td></tr>';
        return;
    }

    tbody.innerHTML = watchlist.map(stock => `
        <tr>
            <td>${stock.code}</td>
            <td>${stock.name || stock.code}</td>
            <td>${stock.add_date || '-'}</td>
            <td>
                <button class="btn btn-small btn-secondary" onclick="window.location.href='/analysis?code=${stock.code}'">分析</button>
                <button class="btn btn-small btn-danger" onclick="removeStock('${stock.code}')">删除</button>
            </td>
        </tr>
    `).join('');
}

async function handleAddStock() {
    const input = document.getElementById('stock-input');
    if (!input) return;

    const stockCode = input.value.trim();
    if (!stockCode) {
        showNotification('请输入股票代码', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/watchlist/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code: stockCode, name: stockCode })
        });
        const result = await response.json();
        if (result.success) {
            showNotification('添加成功', 'success');
            input.value = '';
            loadWatchlist();
        } else {
            showNotification(result.message || '添加失败', 'error');
        }
    } catch (error) {
        showNotification('添加失败: ' + error.message, 'error');
    }
}

async function removeStock(stockCode) {
    if (!confirm('确定要删除该股票吗？')) return;
    try {
        const response = await fetch(`/api/watchlist/${encodeURIComponent(stockCode)}`, { method: 'DELETE' });
        const result = await response.json();
        if (result.success) {
            showNotification('删除成功', 'success');
            loadWatchlist();
        } else {
            showNotification(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showNotification('删除失败: ' + error.message, 'error');
    }
}
