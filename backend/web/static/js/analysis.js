/**
 * 股票分析页 JavaScript
 */

// 全局变量
let klineChart = null;
let indicatorChart = null;
let currentStockCode = null;
let currentIndicator = 'macd';
let currentPeriod = 'day';
let stockData = [];
let realtimeTimer = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initCharts();
    initEventListeners();
    // 默认加载四川路桥作为示例
    loadStockData('sh.600039');
});

/**
 * 初始化 ECharts
 */
function initCharts() {
    const klineChartDom = document.getElementById('kline-chart');
    if (klineChartDom) {
        klineChart = echarts.init(klineChartDom);
        window.addEventListener('resize', function() {
            klineChart.resize();
        });
    }

    const indicatorChartDom = document.getElementById('indicator-chart');
    if (indicatorChartDom) {
        indicatorChart = echarts.init(indicatorChartDom);
        window.addEventListener('resize', function() {
            indicatorChart.resize();
        });
    }
}

/**
 * 初始化事件监听
 */
function initEventListeners() {
    // 搜索按钮
    const searchBtn = document.getElementById('search-btn');
    if (searchBtn) {
        searchBtn.addEventListener('click', handleSearch);
    }

    // 回车搜索
    const stockInput = document.getElementById('stock-input');
    if (stockInput) {
        stockInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                handleSearch();
            }
        });
    }

    // 添加自选按钮
    const addWatchlistBtn = document.getElementById('add-watchlist-btn');
    if (addWatchlistBtn) {
        addWatchlistBtn.addEventListener('click', handleAddWatchlist);
    }

    // 刷新实时数据按钮
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', refreshRealtimeData);
    }

    // 周期切换
    const periodBtns = document.querySelectorAll('.period-btn');
    periodBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            periodBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentPeriod = this.dataset.period;
            if (currentStockCode) {
                loadStockData(currentStockCode);
            }
        });
    });

    // 指标切换
    const indicatorBtns = document.querySelectorAll('.indicator-btn');
    indicatorBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            indicatorBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            const indicator = this.dataset.indicator;
            currentIndicator = indicator;
            renderIndicatorChart();
        });
    });
}

/**
 * 处理搜索
 */
function handleSearch() {
    const input = document.getElementById('stock-input');
    if (input) {
        let stockCode = input.value.trim();
        if (!stockCode) {
            showNotification('请输入股票代码或名称', 'warning');
            return;
        }

        loadStockData(stockCode);
    }
}

/**
 * 添加到自选股
 */
async function handleAddWatchlist() {
    if (!currentStockCode) {
        showNotification('请先选择股票', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/watchlist/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                code: currentStockCode,
                name: document.getElementById('stock-name').textContent
            })
        });
        const result = await response.json();
        if (result.success) {
            showNotification('已添加到自选股', 'success');
        } else {
            showNotification(result.message || '添加失败', 'error');
        }
    } catch (error) {
        showNotification('添加失败: ' + error.message, 'error');
    }
}

/**
 * 加载股票数据
 */
async function loadStockData(stockCode) {
    try {
        showNotification('正在加载数据...', 'info');

        const response = await fetch(`/api/analysis/data/${encodeURIComponent(stockCode)}?days=120&period=${currentPeriod}`);
        const result = await response.json();

        if (!result.success) {
            showNotification(result.message || '加载数据失败', 'error');
            return;
        }

        currentStockCode = result.code;
        stockData = result.data || [];

        if (stockData.length === 0) {
            showNotification('暂无数据', 'warning');
            return;
        }

        renderKlineChart(stockData);
        updateStockInfo(stockData, result.name);
        renderIndicatorChart();

        // 同时加载实时数据
        await loadRealtimeData(stockCode);

        showNotification('数据加载成功', 'success');
    } catch (error) {
        console.error('加载数据失败:', error);
        showNotification('加载数据失败: ' + error.message, 'error');
    }
}

/**
 * 加载实时数据
 */
async function loadRealtimeData(stockCode) {
    try {
        const response = await fetch(`/api/realtime/${encodeURIComponent(stockCode)}`);
        const data = await response.json();

        if (data && data.success) {
            updateRealtimeDisplay(data);
        }
    } catch (error) {
        console.error('加载实时数据失败:', error);
    }
}

/**
 * 刷新实时数据
 */
async function refreshRealtimeData() {
    if (!currentStockCode) {
        showNotification('请先选择股票', 'warning');
        return;
    }

    await loadRealtimeData(currentStockCode);
    showNotification('实时数据已刷新', 'success');
}

/**
 * 更新实时数据显示
 */
function updateRealtimeDisplay(data) {
    if (!data) return;

    // 更新价格显示
    const priceEl = document.getElementById('current-price');
    const changeEl = document.getElementById('price-change');

    if (priceEl) {
        priceEl.textContent = formatNumber(data.current, 2);
    }

    if (changeEl) {
        const changeStr = (data.change >= 0 ? '+' : '') + formatNumber(data.change, 2);
        const changePctStr = (data.change_pct >= 0 ? '+' : '') + formatNumber(data.change_pct, 2) + '%';
        changeEl.textContent = `${changeStr} (${changePctStr})`;
        changeEl.className = 'price-change ' + (data.change >= 0 ? 'positive' : 'negative');
    }

    // 更新详细信息
    const updateEl = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };

    updateEl('open-price', formatNumber(data.open, 2));
    updateEl('high-price', formatNumber(data.high, 2));
    updateEl('low-price', formatNumber(data.low, 2));
    updateEl('pre-close', formatNumber(data.pre_close, 2));
    updateEl('volume', formatVolume(data.volume));
    updateEl('amount', formatAmount(data.amount));
    updateEl('data-time', data.datetime || '--');
    updateEl('update-time', '最后刷新: ' + new Date().toLocaleTimeString());
}

/**
 * 格式化成交量
 */
function formatVolume(volume) {
    if (!volume) return '--';
    if (volume >= 100000000) {
        return (volume / 100000000).toFixed(2) + '亿';
    } else if (volume >= 10000) {
        return (volume / 10000).toFixed(2) + '万';
    }
    return volume.toString();
}

/**
 * 格式化成交额
 */
function formatAmount(amount) {
    if (!amount) return '--';
    if (amount >= 100000000) {
        return (amount / 100000000).toFixed(2) + '亿';
    } else if (amount >= 10000) {
        return (amount / 10000).toFixed(2) + '万';
    }
    return amount.toString();
}

/**
 * 渲染 K线图
 */
function renderKlineChart(data) {
    if (!klineChart || !data || data.length === 0) return;

    const dates = data.map(d => d.date);
    const values = data.map(d => [d.open, d.close, d.low, d.high]);
    const volumes = data.map(d => d.volume);
    const ma5 = data.map(d => d.ma5);
    const ma10 = data.map(d => d.ma10);
    const ma20 = data.map(d => d.ma20);
    const bollUpper = data.map(d => d.boll_upper);
    const bollMid = data.map(d => d.boll_mid);
    const bollLower = data.map(d => d.boll_lower);

    const option = {
        title: {
            text: 'K线图',
            left: 'center'
        },
        tooltip: {
            trigger: 'axis',
            axisPointer: { type: 'cross' }
        },
        legend: {
            data: ['K线', 'MA5', 'MA10', 'MA20', 'BOLL上轨', 'BOLL中轨', 'BOLL下轨', '成交量'],
            top: 30
        },
        grid: [
            { left: '10%', right: '8%', top: 80, height: '50%' },
            { left: '10%', right: '8%', top: '72%', height: '15%' }
        ],
        xAxis: [
            { type: 'category', data: dates, scale: true, boundaryGap: false, axisLine: { onZero: false }, splitLine: { show: false }, min: 'dataMin', max: 'dataMax' },
            { type: 'category', gridIndex: 1, data: dates, scale: true, boundaryGap: false, axisLine: { onZero: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false } }
        ],
        yAxis: [
            { scale: true, splitArea: { show: true } },
            { scale: true, gridIndex: 1, splitNumber: 2, axisLabel: { show: false }, axisLine: { show: false }, axisTick: { show: false }, splitLine: { show: false } }
        ],
        dataZoom: [
            { type: 'inside', xAxisIndex: [0, 1], start: 50, end: 100 },
            { show: true, xAxisIndex: [0, 1], type: 'slider', bottom: '5%', start: 50, end: 100 }
        ],
        series: [
            { name: 'K线', type: 'candlestick', data: values, itemStyle: { color: '#EF4444', color0: '#10B981', borderColor: '#EF4444', borderColor0: '#10B981' } },
            { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1, opacity: 0.8 }, showSymbol: false },
            { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1, opacity: 0.8 }, showSymbol: false },
            { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1, opacity: 0.8 }, showSymbol: false },
            { name: 'BOLL上轨', type: 'line', data: bollUpper, smooth: true, lineStyle: { width: 1, opacity: 0.6, type: 'dashed' }, showSymbol: false },
            { name: 'BOLL中轨', type: 'line', data: bollMid, smooth: true, lineStyle: { width: 1, opacity: 0.6 }, showSymbol: false },
            { name: 'BOLL下轨', type: 'line', data: bollLower, smooth: true, lineStyle: { width: 1, opacity: 0.6, type: 'dashed' }, showSymbol: false },
            { name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volumes, itemStyle: { color: function(params) { const d = data[params.dataIndex]; return d && d.close >= d.open ? '#EF4444' : '#10B981'; } } }
        ]
    };

    klineChart.setOption(option, true);
}

/**
 * 更新股票信息面板
 */
function updateStockInfo(data, name) {
    if (!data || data.length === 0) return;

    const latest = data[data.length - 1];
    const prev = data[data.length - 2] || latest;

    document.getElementById('stock-name').textContent = name || currentStockCode;
    document.getElementById('current-price').textContent = formatNumber(latest.close, 2);

    const priceChange = latest.close - prev.close;
    const priceChangePercent = ((priceChange / prev.close) * 100).toFixed(2);

    const priceChangeEl = document.getElementById('price-change');
    priceChangeEl.textContent = (priceChange >= 0 ? '+' : '') + formatNumber(priceChange, 2) + ' (' + (priceChange >= 0 ? '+' : '') + priceChangePercent + '%)';
    priceChangeEl.className = 'price-change ' + (priceChange >= 0 ? 'positive' : 'negative');

    document.getElementById('open-price').textContent = formatNumber(latest.open, 2);
    document.getElementById('high-price').textContent = formatNumber(latest.high, 2);
    document.getElementById('low-price').textContent = formatNumber(latest.low, 2);
    document.getElementById('volume').textContent = (latest.volume / 10000).toFixed(2) + '万';
}

/**
 * 渲染指标图表
 */
function renderIndicatorChart() {
    if (!indicatorChart || !stockData || stockData.length === 0) return;
    const dates = stockData.map(d => d.date);
    let option = {};

    switch (currentIndicator) {
        case 'macd': option = getMACDChartOption(dates); break;
        case 'kdj': option = getKDJChartOption(dates); break;
        case 'rsi': option = getRSIChartOption(dates); break;
        case 'boll': option = getBOLLChartOption(dates); break;
        case 'cci': option = getCCIChartOption(dates); break;
        case 'wr': option = getWRChartOption(dates); break;
        case 'obv': option = getOBVChartOption(dates); break;
        case 'dmi': option = getDMIChartOption(dates); break;
        default: option = getDefaultChartOption(dates);
    }

    indicatorChart.setOption(option, true);
}

/**
 * 获取MACD图表配置
 */
function getMACDChartOption(dates) {
    const dif = stockData.map(d => d.dif);
    const dea = stockData.map(d => d.dea);
    const macdBar = stockData.map(d => d.macd_bar);

    return {
        title: { text: 'MACD', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['DIF', 'DEA', 'MACD柱'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value' },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [
            { name: 'DIF', type: 'line', data: dif, smooth: true, showSymbol: false },
            { name: 'DEA', type: 'line', data: dea, smooth: true, showSymbol: false },
            { name: 'MACD柱', type: 'bar', data: macdBar, itemStyle: { color: function(params) { return params.value >= 0 ? '#EF4444' : '#10B981'; } } }
        ]
    };
}

/**
 * 获取KDJ图表配置
 */
function getKDJChartOption(dates) {
    const k = stockData.map(d => d.k);
    const d = stockData.map(d => d.d);
    const j = stockData.map(d => d.j);

    return {
        title: { text: 'KDJ', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['K', 'D', 'J'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value', min: 0, max: 100 },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [
            { name: 'K', type: 'line', data: k, smooth: true, showSymbol: false },
            { name: 'D', type: 'line', data: d, smooth: true, showSymbol: false },
            { name: 'J', type: 'line', data: j, smooth: true, showSymbol: false }
        ]
    };
}

/**
 * 获取RSI图表配置
 */
function getRSIChartOption(dates) {
    const rsi6 = stockData.map(d => d.rsi6);
    const rsi12 = stockData.map(d => d.rsi12);
    const rsi24 = stockData.map(d => d.rsi24);

    return {
        title: { text: 'RSI', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['RSI6', 'RSI12', 'RSI24'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value', min: 0, max: 100 },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [
            { name: 'RSI6', type: 'line', data: rsi6, smooth: true, showSymbol: false },
            { name: 'RSI12', type: 'line', data: rsi12, smooth: true, showSymbol: false },
            { name: 'RSI24', type: 'line', data: rsi24, smooth: true, showSymbol: false }
        ]
    };
}

/**
 * 获取BOLL图表配置
 */
function getBOLLChartOption(dates) {
    const bollMid = stockData.map(d => d.boll_mid);
    const bollUpper = stockData.map(d => d.boll_upper);
    const bollLower = stockData.map(d => d.boll_lower);
    const close = stockData.map(d => d.close);

    return {
        title: { text: 'BOLL布林带', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['收盘价', '上轨', '中轨', '下轨'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value' },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [
            { name: '收盘价', type: 'line', data: close, smooth: true, showSymbol: false, lineStyle: { width: 2 } },
            { name: '上轨', type: 'line', data: bollUpper, smooth: true, showSymbol: false, lineStyle: { type: 'dashed' } },
            { name: '中轨', type: 'line', data: bollMid, smooth: true, showSymbol: false },
            { name: '下轨', type: 'line', data: bollLower, smooth: true, showSymbol: false, lineStyle: { type: 'dashed' } }
        ]
    };
}

/**
 * 获取CCI图表配置
 */
function getCCIChartOption(dates) {
    const cci = stockData.map(d => d.cci);

    return {
        title: { text: 'CCI商品通道指标', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['CCI'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value' },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [{ name: 'CCI', type: 'line', data: cci, smooth: true, showSymbol: false }]
    };
}

/**
 * 获取WR图表配置
 */
function getWRChartOption(dates) {
    const wr = stockData.map(d => d.wr);

    return {
        title: { text: 'WR威廉指标', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['WR'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value', min: -100, max: 0 },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [{ name: 'WR', type: 'line', data: wr, smooth: true, showSymbol: false }]
    };
}

/**
 * 获取OBV图表配置
 */
function getOBVChartOption(dates) {
    const obv = stockData.map(d => d.obv);

    return {
        title: { text: 'OBV能量潮', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['OBV'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value' },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [{ name: 'OBV', type: 'line', data: obv, smooth: true, showSymbol: false, areaStyle: { opacity: 0.3 } }]
    };
}

/**
 * 获取DMI图表配置
 */
function getDMIChartOption(dates) {
    const pdi = stockData.map(d => d.pdi);
    const mdi = stockData.map(d => d.mdi);
    const adx = stockData.map(d => d.adx);

    return {
        title: { text: 'DMI趋向指标', left: 'center' },
        tooltip: { trigger: 'axis' },
        legend: { data: ['+DI', '-DI', 'ADX'], top: 30 },
        grid: { left: '10%', right: '8%', top: 70, bottom: '15%' },
        xAxis: { type: 'category', data: dates, boundaryGap: false },
        yAxis: { type: 'value', min: 0, max: 100 },
        dataZoom: [{ type: 'inside', start: 50, end: 100 }],
        series: [
            { name: '+DI', type: 'line', data: pdi, smooth: true, showSymbol: false },
            { name: '-DI', type: 'line', data: mdi, smooth: true, showSymbol: false },
            { name: 'ADX', type: 'line', data: adx, smooth: true, showSymbol: false }
        ]
    };
}

/**
 * 获取默认图表配置
 */
function getDefaultChartOption(dates) {
    return {
        title: { text: '技术指标', left: 'center' },
        tooltip: { trigger: 'axis' },
        grid: { left: '10%', right: '8%', top: '20%', bottom: '15%' },
        xAxis: { type: 'category', data: dates },
        yAxis: { type: 'value' },
        series: []
    };
}