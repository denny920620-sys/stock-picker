
/**
 * 股票分析页 JavaScript
 */

// 全局变量
let klineChart = null;
let indicatorChart = null;
let currentStockCode = null;
let currentIndicator = null;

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

    // 周期切换
    const periodBtns = document.querySelectorAll('.period-btn');
    periodBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            periodBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            // TODO: 根据周期重新加载数据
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

        // 简单处理：如果是纯数字，默认是上海
        if (/^\d+$/.test(stockCode)) {
            if (stockCode.startsWith('6')) {
                stockCode = 'sh.' + stockCode;
            } else {
                stockCode = 'sz.' + stockCode;
            }
        }

        loadStockData(stockCode);
    }
}

/**
 * 加载股票数据
 */
async function loadStockData(stockCode) {
    try {
        // TODO: 从后端 API 加载真实数据
        // 这里先使用模拟数据演示
        const mockData = generateMockData();

        currentStockCode = stockCode;
        renderKlineChart(mockData);
        updateStockInfo(mockData);

        showNotification('数据加载成功', 'success');
    } catch (error) {
        console.error('加载数据失败:', error);
        showNotification('加载数据失败: ' + error.message, 'error');
    }
}

/**
 * 生成模拟 K线数据（演示用）
 */
function generateMockData() {
    const basePrice = 8.0;
    const days = 120;
    const data = [];
    let price = basePrice;

    for (let i = days; i &gt; 0; i--) {
        const date = new Date();
        date.setDate(date.getDate() - i);
        const dateStr = date.toISOString().substring(0, 10);

        const volatility = (Math.random() - 0.5) * 0.04;
        const open = price * (1 + (Math.random() - 0.5) * 0.02);
        const close = price * (1 + volatility);
        const high = Math.max(open, close) * (1 + Math.random() * 0.02);
        const low = Math.min(open, close) * (1 - Math.random() * 0.02);
        const volume = Math.floor(Math.random() * 5000000) + 1000000;

        data.push({
            date: dateStr,
            open: open,
            high: high,
            low: low,
            close: close,
            volume: volume
        });

        price = close;
    }

    return data;
}

/**
 * 渲染 K线图
 */
function renderKlineChart(data) {
    if (!klineChart || !data || data.length === 0) return;

    const dates = data.map(d =&gt; d.date);
    const values = data.map(d =&gt; [d.open, d.close, d.low, d.high]);
    const volumes = data.map(d =&gt; d.volume);

    const option = {
        title: {
            text: 'K线图',
            left: 'center'
        },
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'cross'
            }
        },
        grid: [
            {
                left: '10%',
                right: '8%',
                top: '15%',
                height: '55%'
            },
            {
                left: '10%',
                right: '8%',
                top: '75%',
                height: '15%'
            }
        ],
        xAxis: [
            {
                type: 'category',
                data: dates,
                scale: true,
                boundaryGap: false,
                axisLine: { onZero: false },
                splitLine: { show: false },
                min: 'dataMin',
                max: 'dataMax'
            },
            {
                type: 'category',
                gridIndex: 1,
                data: dates,
                scale: true,
                boundaryGap: false,
                axisLine: { onZero: false },
                axisTick: { show: false },
                splitLine: { show: false },
                axisLabel: { show: false }
            }
        ],
        yAxis: [
            {
                scale: true,
                splitArea: {
                    show: true
                }
            },
            {
                scale: true,
                gridIndex: 1,
                splitNumber: 2,
                axisLabel: { show: false },
                axisLine: { show: false },
                axisTick: { show: false },
                splitLine: { show: false }
            }
        ],
        dataZoom: [
            {
                type: 'inside',
                xAxisIndex: [0, 1],
                start: 50,
                end: 100
            },
            {
                show: true,
                xAxisIndex: [0, 1],
                type: 'slider',
                bottom: '5%',
                start: 50,
                end: 100
            }
        ],
        series: [
            {
                name: 'K线',
                type: 'candlestick',
                data: values,
                itemStyle: {
                    color: '#10B981',
                    color0: '#EF4444',
                    borderColor: '#10B981',
                    borderColor0: '#EF4444'
                }
            },
            {
                name: '成交量',
                type: 'bar',
                xAxisIndex: 1,
                yAxisIndex: 1,
                data: volumes,
                itemStyle: {
                    color: function(params) {
                        const dataIndex = params.dataIndex;
                        const d = data[dataIndex];
                        return d.close &gt;= d.open ? '#10B981' : '#EF4444';
                    }
                }
            }
        ]
    };

    klineChart.setOption(option, true);
}

/**
 * 更新股票信息面板
 */
function updateStockInfo(data) {
    if (!data || data.length === 0) return;

    const latest = data[data.length - 1];
    const prev = data[data.length - 2] || latest;

    document.getElementById('stock-name').textContent = currentStockCode;
    document.getElementById('current-price').textContent = formatNumber(latest.close, 2);

    const priceChange = latest.close - prev.close;
    const priceChangePercent = ((priceChange / prev.close) * 100).toFixed(2);

    const priceChangeEl = document.getElementById('price-change');
    priceChangeEl.textContent = (priceChange &gt;= 0 ? '+' : '') + formatNumber(priceChange, 2) + ' (' + (priceChange &gt;= 0 ? '+' : '') + priceChangePercent + '%)';
    priceChangeEl.className = 'price-change ' + (priceChange &gt;= 0 ? 'positive' : 'negative');

    document.getElementById('open-price').textContent = formatNumber(latest.open, 2);
    document.getElementById('high-price').textContent = formatNumber(latest.high, 2);
    document.getElementById('low-price').textContent = formatNumber(latest.low, 2);
    document.getElementById('volume').textContent = (latest.volume / 10000).toFixed(2) + '万';
}

/**
 * 渲染指标图（占位实现）
 */
function renderIndicatorChart() {
    if (!indicatorChart) return;

    const indicatorNames = {
        'macd': 'MACD',
        'kdj': 'KDJ',
        'rsi': 'RSI',
        'boll': 'BOLL',
        'cci': 'CCI',
        'wr': 'WR',
        'obv': 'OBV',
        'dmi': 'DMI'
    };

    const name = indicatorNames[currentIndicator] || '技术指标';

    const option = {
        title: {
            text: name,
            left: 'center'
        },
        tooltip: {
            trigger: 'axis'
        },
        grid: {
            left: '10%',
            right: '8%',
            top: '20%',
            bottom: '15%'
        },
        xAxis: {
            type: 'category',
            data: []
        },
        yAxis: {
            type: 'value'
        },
        series: [
            {
                name: name,
                type: 'line',
                data: []
            }
        ]
    };

    indicatorChart.setOption(option, true);
}
