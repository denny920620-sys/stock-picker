/**
 * 选股结果页 JavaScript
 */

// 全局变量
let scanResults = [];
let isScanning = false;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initEventListeners();
    loadResults();
});

/**
 * 初始化事件监听
 */
function initEventListeners() {
    // 扫描按钮
    const scanBtn = document.getElementById('scanBtn');
    if (scanBtn) {
        scanBtn.addEventListener('click', startScan);
    }

    // 刷新按钮
    const refreshBtn = document.getElementById('refreshBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', loadResults);
    }

    // 策略筛选
    const strategyFilter = document.getElementById('strategyFilter');
    if (strategyFilter) {
        strategyFilter.addEventListener('change', renderResults);
    }
}

/**
 * 加载已有结果
 */
async function loadResults() {
    try {
        const response = await fetch('/api/screener/results');
        const data = await response.json();

        if (data.success) {
            scanResults = data.results || [];
            renderResults();
        }
    } catch (error) {
        console.error('加载结果失败:', error);
    }
}

/**
 * 开始扫描
 */
async function startScan() {
    if (isScanning) {
        return;
    }

    isScanning = true;
    updateScanButton(true);
    showScanning(true);

    try {
        const response = await fetch('/api/screener/scan', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            scanResults = data.results || [];
            renderResults();
            showNotification('扫描完成！', 'success');
        } else {
            showNotification(data.message || '扫描失败', 'error');
        }
    } catch (error) {
        console.error('扫描失败:', error);
        showNotification('扫描失败: ' + error.message, 'error');
    } finally {
        isScanning = false;
        updateScanButton(false);
        showScanning(false);
    }
}

/**
 * 更新扫描按钮状态
 */
function updateScanButton(scanning) {
    const btn = document.getElementById('scanBtn');
    const btnText = document.getElementById('scanBtnText');

    if (btn && btnText) {
        btn.disabled = scanning;
        btnText.textContent = scanning ? '扫描中...' : '开始扫描';
    }
}

/**
 * 显示/隐藏扫描状态
 */
function showScanning(show) {
    const scanningSection = document.getElementById('scanningSection');
    const resultsSection = document.getElementById('resultsSection');
    const emptySection = document.getElementById('emptySection');
    const summarySection = document.getElementById('summarySection');

    if (scanningSection) {
        scanningSection.style.display = show ? 'block' : 'none';
    }

    if (!show) {
        if (scanResults.length > 0) {
            if (resultsSection) resultsSection.style.display = 'block';
            if (summarySection) summarySection.style.display = 'block';
            if (emptySection) emptySection.style.display = 'none';
        } else {
            if (resultsSection) resultsSection.style.display = 'none';
            if (summarySection) summarySection.style.display = 'none';
            if (emptySection) emptySection.style.display = 'block';
        }
    } else {
        if (resultsSection) resultsSection.style.display = 'none';
        if (summarySection) summarySection.style.display = 'none';
        if (emptySection) emptySection.style.display = 'none';
    }
}

/**
 * 渲染结果
 */
function renderResults() {
    const filter = document.getElementById('strategyFilter')?.value || 'all';

    // 过滤结果
    let filteredResults = scanResults;
    if (filter !== 'all') {
        filteredResults = scanResults.filter(r => r.strategy === filter);
    }

    // 更新统计
    updateSummary();

    // 渲染表格
    const tbody = document.getElementById('resultsTableBody');
    if (!tbody) {
        return;
    }

    tbody.innerHTML = '';

    if (filteredResults.length === 0) {
        showScanning(false);
        return;
    }

    filteredResults.forEach(result => {
        const row = document.createElement('tr');

        // 策略标签样式
        const strategyClass = result.strategy.includes('孕线')
            ? 'strategy-pregnancy'
            : 'strategy-bottom-volume';

        row.innerHTML = `
            <td>${result.stock_code}</td>
            <td>${result.stock_name}</td>
            <td>
                <span class="strategy-tag ${strategyClass}">${result.strategy}</span>
            </td>
            <td>${result.signal_date}</td>
            <td>
                <button class="btn btn-primary btn-sm" onclick="viewStock('${result.stock_code}')">
                    查看详情
                </button>
            </td>
        `;

        tbody.appendChild(row);
    });

    showScanning(false);
}

/**
 * 更新统计摘要
 */
function updateSummary() {
    const totalEl = document.getElementById('totalSignals');
    const pregnancyEl = document.getElementById('pregnancyCount');
    const bottomVolumeEl = document.getElementById('bottomVolumeCount');

    if (totalEl) {
        totalEl.textContent = scanResults.length;
    }

    if (pregnancyEl) {
        const count = scanResults.filter(r => r.strategy.includes('孕线')).length;
        pregnancyEl.textContent = count;
    }

    if (bottomVolumeEl) {
        const count = scanResults.filter(r => r.strategy.includes('底量')).length;
        bottomVolumeEl.textContent = count;
    }
}

/**
 * 查看股票详情 - 跳转到分析页
 */
function viewStock(stockCode) {
    // 设置股票代码到 sessionStorage，然后跳转到分析页
    sessionStorage.setItem('selectedStock', stockCode);
    window.location.href = '/analysis';
}
