/**
 * 回测分析页 JavaScript
 */

// 全局变量
let equityChart = null;
let drawdownChart = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initEventListeners();
    initCharts();
});

/**
 * 初始化事件监听
 */
function initEventListeners() {
    const runBtn = document.getElementById('runBacktestBtn');
    if (runBtn) {
        runBtn.addEventListener('click', runBacktest);
    }
}

/**
 * 初始化图表
 */
function initCharts() {
    const equityChartDom = document.getElementById('equityChart');
    if (equityChartDom) {
        equityChart = echarts.init(equityChartDom);
        window.addEventListener('resize', function() {
            equityChart.resize();
        });
    }

    const drawdownChartDom = document.getElementById('drawdownChart');
    if (drawdownChartDom) {
        drawdownChart = echarts.init(drawdownChartDom);
        window.addEventListener('resize', function() {
            drawdownChart.resize();
        });
    }
}

/**
 * 运行回测
 */
async function runBacktest() {
    const stockCode = document.getElementById('stockCodeInput').value.trim();
    const initialCash = parseFloat(document.getElementById('initialCashInput').value) || 100000;
    const days = parseInt(document.getElementById('daysInput').value) || 250;

    if (!stockCode) {
        showNotification('请输入股票代码', 'warning');
        return;
    }

    const runBtn = document.getElementById('runBacktestBtn');
    if (runBtn) {
        runBtn.disabled = true;
        runBtn.textContent = '回测中...';
    }

    try {
        showNotification('正在回测...', 'info');

        const response = await fetch('/api/backtest/run', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                stock_code: stockCode,
                initial_cash: initialCash,
                days: days
            })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('回测完成', 'success');
            displayResults(data.result);
        } else {
            showNotification(data.message || '回测失败', 'error');
        }

    } catch (error) {
        console.error('回测失败:', error);
        showNotification('回测失败: ' + error.message, 'error');
    } finally {
        if (runBtn) {
            runBtn.disabled = false;
            runBtn.textContent = '运行回测';
        }
    }
}

/**
 * 显示回测结果
 */
function displayResults(result) {
    // 显示摘要区
    const summarySection = document.getElementById('summarySection');
    const chartsSection = document.getElementById('chartsSection');
    const emptySection = document.getElementById('emptySection');

    if (summarySection) {
        summarySection.style.display = 'block';
    }
    if (chartsSection) {
        chartsSection.style.display = 'block';
    }
    if (emptySection) {
        emptySection.style.display = 'none';
    }

    // 更新摘要
    document.getElementById('initialCash').textContent = '¥' + formatNumber(result.initial_cash, 2);
    document.getElementById('finalEquity').textContent = '¥' + formatNumber(result.final_equity, 2);

    const totalReturnEl = document.getElementById('totalReturn');
    const totalReturn = result.total_return || 0;
    totalReturnEl.textContent = (totalReturn >= 0 ? '+' : '') + formatNumber(totalReturn, 2) + '%';
    totalReturnEl.className = 'summary-value ' + (totalReturn >= 0 ? 'pnl-positive' : 'pnl-negative');

    const annualReturnEl = document.getElementById('annualReturn');
    const annualReturn = result.annual_return || 0;
    annualReturnEl.textContent = (annualReturn >= 0 ? '+' : '') + formatNumber(annualReturn, 2) + '%';
    annualReturnEl.className = 'summary-value ' + (annualReturn >= 0 ? 'pnl-positive' : 'pnl-negative');

    document.getElementById('maxDrawdown').textContent = formatNumber(result.max_drawdown, 2) + '%';
    document.getElementById('sharpeRatio').textContent = formatNumber(result.sharpe_ratio, 2);
    document.getElementById('calmarRatio').textContent = formatNumber(result.calmar_ratio, 2);
    document.getElementById('winRate').textContent = formatNumber(result.win_rate, 2) + '%';
    document.getElementById('profitFactor').textContent = formatNumber(result.profit_factor, 2);
    document.getElementById('totalTrades').textContent = result.total_trades || 0;

    // 渲染图表
    renderEquityChart(result.equity_curve);
    renderDrawdownChart(result.drawdown_curve);
}

/**
 * 渲染净值曲线
 */
function renderEquityChart(data) {
    if (!equityChart || !data || data.length === 0) {
        return;
    }

    const dates = data.map(d => d.date);
    const equityValues = data.map(d => d.equity);

    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                const date = params[0].axisValue;
                const value = params[0].data;
                return date + '<br/>净值: ¥' + formatNumber(value, 2);
            }
        },
        grid: {
            left: '10%',
            right: '8%',
            top: '15%',
            bottom: '15%'
        },
        xAxis: {
            type: 'category',
            data: dates,
            boundaryGap: false,
            axisLabel: {
                rotate: 45,
                fontSize: 10
            }
        },
        yAxis: {
            type: 'value',
            axisLabel: {
                formatter: function(value) {
                    return '¥' + formatNumber(value, 0);
                }
            }
        },
        dataZoom: [
            {
                type: 'inside',
                start: 0,
                end: 100
            },
            {
                show: true,
                type: 'slider',
                bottom: '5%',
                start: 0,
                end: 100
            }
        ],
        series: [
            {
                name: '净值',
                type: 'line',
                data: equityValues,
                smooth: true,
                symbol: 'none',
                lineStyle: {
                    width: 2,
                    color: '#3b82f6'
                },
                areaStyle: {
                    color: {
                        type: 'linear',
                        x: 0,
                        y: 0,
                        x2: 0,
                        y2: 1,
                        colorStops: [
                            { offset: 0, color: 'rgba(59, 130, 246, 0.3)' },
                            { offset: 1, color: 'rgba(59, 130, 246, 0.05)' }
                        ]
                    }
                }
            }
        ]
    };

    equityChart.setOption(option, true);
}

/**
 * 渲染回撤曲线
 */
function renderDrawdownChart(data) {
    if (!drawdownChart || !data || data.length === 0) {
        return;
    }

    const dates = data.map(d => d.date);
    const drawdownValues = data.map(d => d.drawdown);

    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                const date = params[0].axisValue;
                const value = params[0].data;
                return date + '<br/>回撤: ' + formatNumber(value, 2) + '%';
            }
        },
        grid: {
            left: '10%',
            right: '8%',
            top: '15%',
            bottom: '15%'
        },
        xAxis: {
            type: 'category',
            data: dates,
            boundaryGap: false,
            axisLabel: {
                rotate: 45,
                fontSize: 10
            }
        },
        yAxis: {
            type: 'value',
            axisLabel: {
                formatter: function(value) {
                    return formatNumber(value, 2) + '%';
                }
            }
        },
        dataZoom: [
            {
                type: 'inside',
                start: 0,
                end: 100
            },
            {
                show: true,
                type: 'slider',
                bottom: '5%',
                start: 0,
                end: 100
            }
        ],
        series: [
            {
                name: '回撤',
                type: 'line',
                data: drawdownValues,
                smooth: true,
                symbol: 'none',
                lineStyle: {
                    width: 2,
                    color: '#ef4444'
                },
                areaStyle: {
                    color: {
                        type: 'linear',
                        x: 0,
                        y: 0,
                        x2: 0,
                        y2: 1,
                        colorStops: [
                            { offset: 0, color: 'rgba(239, 68, 68, 0.3)' },
                            { offset: 1, color: 'rgba(239, 68, 68, 0.05)' }
                        ]
                    }
                }
            }
        ]
    };

    drawdownChart.setOption(option, true);
}
