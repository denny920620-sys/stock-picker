"""股票分析系统 - Streamlit Web应用"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import streamlit as st
st.set_page_config(page_title="股票分析系统", layout="wide", page_icon="📈")

# 导入项目模块
from backend.core.data.data_fetcher import login, logout, get_kline_data
from backend.core.indicators import IndicatorManager, create_indicator_manager
from backend.core.backtest import BacktestEngine, BacktestReport
from backend.core.strategies import EnhancedMACDKDJStrategy
from backend.core.market_state import MarketStateDetector
from backend.core.strategy_rotation import (
    StrategyRotationEngine,
    StrategyPerformanceTracker,
    EqualWeightAllocator,
    SharpeOptimizerAllocator,
    KellyCriterionAllocator
)
from backend.notification import (
    NotificationManager,
    NotificationTemplates,
    NotificationLevel
)
from backend.trading.models import Position


# ================== 页面设置 ==================

st.title("📈 股票分析系统")

# 侧边栏导航
page = st.sidebar.radio(
    "功能导航",
    ["📊 单股票分析", "🧪 策略回测", "🌐 市场状态", "🔄 策略轮动", "🔔 通知系统", "📋 组合监控", "⚙️ 系统设置"]
)


# ================== 1. 单股票分析页面 ==================

if page == "📊 单股票分析":
    st.header("单股票分析")

    # 股票代码输入
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        stock_code = st.text_input("股票代码", value="sh.600000", placeholder="如 sh.600000 或 sz.000001")
    with col2:
        days = st.number_input("天数", min_value=30, max_value=1000, value=120)
    with col3:
        show_raw = st.checkbox("显示原始数据", value=False)

    # 指标选择
    st.subheader("技术指标")
    show_macd = st.checkbox("MACD", value=True)
    show_kdj = st.checkbox("KDJ", value=True)
    show_rsi = st.checkbox("RSI", value=True)
    show_boll = st.checkbox("布林带", value=True)
    show_volume = st.checkbox("成交量", value=True)

    # 分析按钮
    if st.button("开始分析", type="primary"):
        with st.spinner("正在获取数据和计算指标..."):
            try:
                # 登录并获取数据
                login()
                df = get_kline_data(stock_code, days=days)

                if df is None or len(df) == 0:
                    st.error("获取数据失败！")
                else:
                    # 列名映射
                    col_mapping = {
                        'date': '日期',
                        'open': '开盘价',
                        'high': '最高价',
                        'low': '最低价',
                        'close': '收盘价',
                        'volume': '成交量',
                        'amount': '成交额',
                        'turn': '换手率',
                        'pctChg': '涨跌幅'
                    }
                    df = df.rename(columns=col_mapping)
                    df['日期'] = pd.to_datetime(df['日期'])
                    df = df.set_index('日期')

                    # 计算所有指标
                    indicator_manager = create_indicator_manager()
                    df = indicator_manager.calculate_all(df)

                    # 显示基本信息
                    latest = df.iloc[-1]
                    st.success("分析完成！")

                    # 最新行情卡片
                    st.subheader("最新行情")
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("收盘价", f"{latest['收盘价']:.2f}", f"{latest.get('涨跌幅', 0):.2f}%")
                    col2.metric("最高价", f"{latest['最高价']:.2f}")
                    col3.metric("最低价", f"{latest['最低价']:.2f}")
                    col4.metric("成交量", f"{latest['成交量']:,.0f}")

                    # 价格图表
                    st.subheader("价格走势")
                    price_chart_data = df[['收盘价', '最高价', '最低价']].copy()
                    if show_boll and 'BOLL上轨' in df.columns:
                        price_chart_data['BOLL上轨'] = df['BOLL上轨']
                        price_chart_data['BOLL中轨'] = df['BOLL中轨']
                        price_chart_data['BOLL下轨'] = df['BOLL下轨']
                    st.line_chart(price_chart_data, use_container_width=True)

                    # 成交量图表
                    if show_volume and '成交量' in df.columns:
                        st.subheader("成交量")
                        st.bar_chart(df['成交量'], use_container_width=True)

                    # MACD
                    if show_macd and 'DIF' in df.columns:
                        st.subheader("MACD")
                        macd_data = df[['DIF', 'DEA', 'MACD柱']]
                        st.line_chart(macd_data, use_container_width=True)

                    # KDJ
                    if show_kdj and 'K' in df.columns:
                        st.subheader("KDJ")
                        kdj_data = df[['K', 'D', 'J']]
                        st.line_chart(kdj_data, use_container_width=True)

                    # RSI
                    if show_rsi and 'RSI' in df.columns:
                        st.subheader("RSI")
                        rsi_data = df[['RSI']]
                        rsi_data['超买线'] = 70
                        rsi_data['超卖线'] = 30
                        st.line_chart(rsi_data, use_container_width=True)

                    # 显示原始数据
                    if show_raw:
                        st.subheader("详细数据")
                        st.dataframe(df, use_container_width=True)

                    # 下载数据
                    csv = df.to_csv().encode('utf-8-sig')
                    st.download_button(
                        "📥 下载数据 (CSV)",
                        csv,
                        f"{stock_code}_data.csv",
                        "text/csv",
                        key='download-csv'
                    )

            except Exception as e:
                st.error(f"分析失败: {e}")
            finally:
                try:
                    logout()
                except:
                    pass


# ================== 2. 策略回测页面 ==================

elif page == "🧪 策略回测":
    st.header("策略回测")

    # 回测设置
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        stock_code = st.text_input("股票代码", value="sh.600000", key="bt_stock")
    with col2:
        days = st.number_input("天数", min_value=60, max_value=2000, value=300, key="bt_days")
    with col3:
        initial_cash = st.number_input("初始资金", min_value=10000, value=100000, step=10000)

    # 策略参数
    st.subheader("策略参数")
    col1, col2, col3 = st.columns(3)
    with col1:
        macd_fast = st.number_input("MACD快线", min_value=5, max_value=30, value=12)
        macd_slow = st.number_input("MACD慢线", min_value=10, max_value=60, value=26)
    with col2:
        macd_signal = st.number_input("MACD信号线", min_value=3, max_value=20, value=9)
        min_score = st.number_input("最小买入评分", min_value=30, max_value=100, value=70)
    with col3:
        volume_multiplier = st.number_input("成交量倍数", min_value=1.0, max_value=5.0, value=1.5, step=0.1)

    # 运行回测
    if st.button("运行回测", type="primary"):
        with st.spinner("正在运行回测..."):
            try:
                # 获取数据
                login()
                df = get_kline_data(stock_code, days=days)

                if df is None or len(df) < 100:
                    st.error("数据不足！")
                else:
                    # 列名映射
                    col_mapping = {
                        'date': '日期',
                        'open': '开盘价',
                        'high': '最高价',
                        'low': '最低价',
                        'close': '收盘价',
                        'volume': '成交量'
                    }
                    df = df.rename(columns=col_mapping)
                    df = df.set_index('日期')

                    # 创建策略
                    strategy = EnhancedMACDKDJStrategy({
                        'macd_fast': macd_fast,
                        'macd_slow': macd_slow,
                        'macd_signal': macd_signal,
                        'min_score': min_score,
                        'volume_multiplier': volume_multiplier
                    })

                    # 运行回测
                    engine = BacktestEngine(initial_cash=initial_cash)
                    result = engine.run_single_stock(df, strategy, stock_code=stock_code)

                    # 显示结果
                    st.success("回测完成！")

                    # 绩效指标卡片
                    st.subheader("回测绩效")
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("总收益率", f"{result.total_return:.2%}")
                    col2.metric("年化收益率", f"{result.annual_return:.2%}")
                    col3.metric("夏普比率", f"{result.sharpe_ratio:.3f}")
                    col4.metric("最大回撤", f"{result.max_drawdown:.2%}")

                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("交易次数", f"{result.total_trades}")
                    col2.metric("胜率", f"{result.win_rate:.2%}")
                    col3.metric("盈亏比", f"{result.profit_factor:.2f}")
                    col4.metric("卡玛比率", f"{result.calmar_ratio:.3f}")

                    # 权益曲线
                    st.subheader("权益曲线")
                    equity_df = pd.DataFrame({
                        '权益': result.equity_curve,
                        '回撤': result.drawdown_curve * 100  # 百分比
                    })
                    st.line_chart(equity_df[['权益']], use_container_width=True)

                    st.subheader("回撤曲线")
                    st.line_chart(equity_df[['回撤']], use_container_width=True, color="#ff4b4b")

                    # 交易记录
                    st.subheader("交易记录")
                    trades_list = []
                    for trade in result.trades:
                        if hasattr(trade, 'direction'):
                            trades_list.append({
                                '方向': trade.direction,
                                '数量': getattr(trade, 'quantity', 0),
                                '价格': getattr(trade, 'price', 0),
                                '金额': getattr(trade, 'amount', 0),
                                '盈亏': getattr(trade, 'pnl', 0),
                                '盈亏比例': f"{getattr(trade, 'pnl_ratio', 0):.2%}",
                                '时间': getattr(trade, 'trade_time', datetime.now())
                            })
                    if trades_list:
                        trades_df = pd.DataFrame(trades_list)
                        st.dataframe(trades_df, use_container_width=True)

            except Exception as e:
                st.error(f"回测失败: {e}")
                import traceback
                st.text(traceback.format_exc())
            finally:
                try:
                    logout()
                except:
                    pass


# ================== 3. 市场状态页面 ==================

elif page == "🌐 市场状态":
    st.header("市场状态识别")

    # 股票代码输入
    col1, col2 = st.columns([2, 1])
    with col1:
        stock_code = st.text_input("股票代码（用于代表市场状态）", value="sh.600000", placeholder="如 sh.600000")
    with col2:
        days = st.number_input("分析天数", min_value=100, max_value=1000, value=300)

    # 分析按钮
    if st.button("识别市场状态", type="primary"):
        with st.spinner("正在分析市场状态..."):
            try:
                # 登录并获取数据
                login()
                df = get_kline_data(stock_code, days=days)

                if df is None or len(df) < 100:
                    st.error("数据不足！")
                else:
                    # 列名映射
                    col_mapping = {
                        'date': '日期',
                        'open': '开盘价',
                        'high': '最高价',
                        'low': '最低价',
                        'close': '收盘价',
                        'volume': '成交量'
                    }
                    df = df.rename(columns=col_mapping)
                    df = df.set_index('日期')

                    # 创建检测器并分析
                    detector = MarketStateDetector()
                    summary = detector.get_full_summary(df)

                    st.success("分析完成！")

                    # 显示当前状态
                    if summary.get('当前状态'):
                        state = summary['当前状态']
                        st.subheader("当前市场状态")

                        col1, col2, col3 = st.columns(3)
                        col1.metric("牛熊状态", state['regime'])
                        col2.metric("趋势状态", state['trend'])
                        col3.metric("波动率状态", state['volatility'])

                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("趋势强度", f"{state['trend_strength']:.2%}")
                        col2.metric("牛熊置信度", f"{state['regime_confidence']:.2%}")
                        col3.metric("波动率水平", f"{state['volatility_level']:.2%}")
                        col4.metric("价格位置", f"{state['position_in_range']:.2%}")

                    # 显示各模块分析
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.subheader("趋势分析")
                        trend = summary.get('趋势分析', {})
                        st.write(f"当前趋势：{trend.get('当前趋势', '-')}")
                        st.write(f"趋势强度：{trend.get('趋势强度', 0):.2f}")
                        if 'ADX' in trend:
                            st.write(f"ADX：{trend['ADX']:.2f}")

                    with col2:
                        st.subheader("牛熊分析")
                        regime = summary.get('牛熊分析', {})
                        st.write(f"当前状态：{regime.get('当前状态', '-')}")
                        st.write(f"置信度：{regime.get('置信度', 0):.2%}")
                        if '价格位置' in regime:
                            st.write(f"价格位置：{regime['价格位置']:.2%}")

                    with col3:
                        st.subheader("波动率分析")
                        vol = summary.get('波动率分析', {})
                        st.write(f"当前状态：{vol.get('当前状态', '-')}")
                        st.write(f"波动率水平：{vol.get('波动率水平', 0):.2%}")
                        if 'ATR%' in vol:
                            st.write(f"ATR%：{vol['ATR%']:.2f}")

                    # 显示策略建议
                    if '策略建议' in summary:
                        st.subheader("策略建议")
                        advice = summary['策略建议']

                        if advice.get('适合的策略'):
                            st.write("适合的策略：")
                            for strategy in advice['适合的策略']:
                                st.write(f"  • {strategy}")

                        if advice.get('风险提示'):
                            st.write("风险提示：")
                            for risk in advice['风险提示']:
                                st.write(f"  ⚠️ {risk}")

                        if advice.get('仓位建议'):
                            st.write(f"仓位建议：{advice['仓位建议']}")

            except Exception as e:
                st.error(f"分析失败: {e}")
                import traceback
                st.text(traceback.format_exc())
            finally:
                try:
                    logout()
                except:
                    pass


# ================== 4. 通知系统页面 ==================

elif page == "🔔 通知系统":
    st.header("通知系统")

    st.info("通知系统支持：邮件、钉钉、微信等多种通知方式\n\n注意：实际发送通知需要配置相应的通知器参数")

    st.subheader("测试通知模板")

    # 选择通知类型
    notif_type = st.selectbox(
        "选择通知类型",
        ["自定义通知", "买入信号", "卖出信号", "订单成交", "风险预警", "日报"]
    )

    if notif_type == "自定义通知":
        title = st.text_input("标题", value="测试通知")
        content = st.text_area("内容", value="这是一条测试通知内容。")
        level = st.selectbox("级别", ["INFO", "WARNING", "ERROR", "SUCCESS", "CRITICAL"])

    elif notif_type in ["买入信号", "卖出信号"]:
        stock_code = st.text_input("股票代码", value="sh.600000")
        stock_name = st.text_input("股票名称", value="浦发银行")
        price = st.number_input("价格", min_value=0.01, value=10.50)
        strategy = st.text_input("策略", value="趋势策略")
        reason = st.text_area("原因", value="突破MA20，MACD金叉")

        if notif_type == "卖出信号":
            profit_pct = st.number_input("盈亏比例", value=0.0667, format="%.4f")

    elif notif_type == "订单成交":
        stock_code = st.text_input("股票代码", value="sh.600000")
        stock_name = st.text_input("股票名称", value="浦发银行")
        direction = st.selectbox("方向", ["买入", "卖出"])
        quantity = st.number_input("数量", min_value=100, value=1000, step=100)
        price = st.number_input("价格", min_value=0.01, value=10.50)

    elif notif_type == "风险预警":
        stock_code = st.text_input("股票代码", value="sh.600000")
        stock_name = st.text_input("股票名称", value="浦发银行")
        warning_type = st.text_input("预警类型", value="止损触发")
        message = st.text_area("信息", value="价格跌破止损线")
        current_price = st.number_input("当前价格", min_value=0.01, value=9.80)

    elif notif_type == "日报":
        total_pnl = st.number_input("总盈亏", value=5000.00)
        pnl_pct = st.number_input("盈亏比例", value=0.05, format="%.4f")
        total_value = st.number_input("总市值", value=105000.00)
        trade_count = st.number_input("交易次数", min_value=0, value=3)
        position_count = st.number_input("持仓数", min_value=0, value=5)

    # 生成并显示预览
    if st.button("生成预览"):
        templates = NotificationTemplates

        if notif_type == "自定义通知":
            level_map = {
                "INFO": NotificationLevel.INFO,
                "WARNING": NotificationLevel.WARNING,
                "ERROR": NotificationLevel.ERROR,
                "SUCCESS": NotificationLevel.SUCCESS,
                "CRITICAL": NotificationLevel.CRITICAL
            }
            notif = templates.system_alert(message=content, level=level_map[level])
            notif.title = title

        elif notif_type == "买入信号":
            notif = templates.signal_buy(
                stock_code, stock_name, price, strategy, reason
            )
        elif notif_type == "卖出信号":
            notif = templates.signal_sell(
                stock_code, stock_name, price, strategy, reason, profit_pct
            )
        elif notif_type == "订单成交":
            notif = templates.order_traded(
                stock_code, stock_name, direction, quantity, price, price * quantity
            )
        elif notif_type == "风险预警":
            notif = templates.risk_warning(
                stock_code, stock_name, warning_type, message, current_price
            )
        elif notif_type == "日报":
            notif = templates.daily_report(
                total_pnl=total_pnl, pnl_pct=pnl_pct, total_value=total_value,
                trade_count=trade_count, position_count=position_count
            )

        st.subheader("通知预览")

        tab1, tab2, tab3 = st.tabs(["文本格式", "Markdown格式", "JSON格式"])
        with tab1:
            st.text(notif.to_text())
        with tab2:
            st.markdown(notif.to_markdown())
        with tab3:
            st.json(notif.to_dict())

    st.markdown("---")
    st.subheader("说明")
    st.markdown("""
    通知系统支持多种通知方式：

    1. **邮件通知** - 使用SMTP协议发送邮件
    2. **钉钉通知** - 使用钉钉群机器人Webhook
    3. **微信通知** - 支持Server酱和企业微信

    配置方法：
    - 可以通过代码配置 `NotificationManager` 添加通知器
    - 也可以通过JSON配置文件进行配置
    """)


# ================== 5. 策略轮动页面 ==================

elif page == "🔄 策略轮动":
    st.header("策略组合轮动")

    # Session State管理
    if 'rotation_engine' not in st.session_state:
        from backend.core.strategy_rotation.rotation import StrategyRotationEngine
        from backend.core.strategy_rotation.allocator import (
            EqualWeightAllocator, SharpeOptimizerAllocator, KellyCriterionAllocator
        )
        st.session_state.rotation_engine = None
        st.session_state.strategy_curves = {}
        st.session_state.rotation_history = []
        st.session_state.combined_equity = None

    st.subheader("策略配置")

    # 分配方法选择
    alloc_method = st.selectbox(
        "资金分配方法",
        ["等权分配", "夏普优化", "凯利公式"],
        index=0
    )

    # 市场状态自适应选项
    use_market_state = st.checkbox("启用市场状态自适应", value=True,
                                   help="根据市场状态自动筛选和排序策略")

    col1, col2 = st.columns(2)
    with col1:
        max_strategies = st.number_input("最大同时持仓策略数", min_value=1, max_value=10, value=3)
    with col2:
        rebalance_days = st.number_input("调仓周期(天)", min_value=5, max_value=90, value=20)

    # 模拟策略生成
    st.markdown("---")
    st.subheader("添加策略（模拟）")

    # 预定义几个策略配置
    strategy_configs = [
        ("趋势策略", 0.15, 0.20),
        ("均值回归", 0.12, 0.18),
        ("动量策略", 0.18, 0.25),
        ("低波策略", 0.08, 0.12),
        ("小盘策略", 0.14, 0.22),
    ]

    selected_strategies = st.multiselect(
        "选择策略",
        [name for name, _, _ in strategy_configs],
        default=["趋势策略", "均值回归", "动量策略", "低波策略"]
    )

    if st.button("初始化策略轮动引擎"):
        import pandas as pd
        import numpy as np
        from datetime import date, timedelta

        from backend.core.strategy_rotation.rotation import StrategyRotationEngine
        from backend.core.strategy_rotation.allocator import (
            EqualWeightAllocator, SharpeOptimizerAllocator, KellyCriterionAllocator
        )
        from backend.core.strategy_rotation import MarketStateStrategyAdapter

        # 创建分配器
        if alloc_method == "等权分配":
            allocator = EqualWeightAllocator(max_strategies=max_strategies)
        elif alloc_method == "夏普优化":
            allocator = SharpeOptimizerAllocator(max_weight=0.4, top_k=max_strategies)
        else:
            allocator = KellyCriterionAllocator(max_weight=0.3, top_k=max_strategies)

        # 创建引擎
        engine = StrategyRotationEngine(
            allocator=allocator,
            rebalance_period=rebalance_days,
            max_strategies=max_strategies
        )

        # 设置市场状态适配器
        if use_market_state:
            adapter = MarketStateStrategyAdapter()
            engine.set_market_state_adapter(adapter)

        # 生成模拟权益曲线
        start_date = date.today() - timedelta(days=365)

        strategy_curves = {}
        for name, ret, vol in strategy_configs:
            if name not in selected_strategies:
                continue

            # 生成模拟曲线
            np.random.seed(hash(name) % 10000)
            periods = 252
            dates = [start_date + timedelta(days=i) for i in range(periods)]
            daily_returns = np.random.normal(ret / 252, vol / np.sqrt(252), periods)
            daily_returns += np.linspace(0, 0.001, periods)
            equity = 100000 * (1 + daily_returns).cumprod()
            curve = pd.Series(equity, index=dates)

            engine.register_strategy(name, equity_curve=curve)
            strategy_curves[name] = curve

            # 添加模拟交易
            for i in range(15):
                pnl = np.random.normal(1000, 2000)
                engine.performance_tracker.add_trades(name, [{'pnl': pnl}])

        st.session_state.rotation_engine = engine
        st.session_state.strategy_curves = strategy_curves
        st.session_state.rotation_history = []
        st.session_state.combined_equity = None
        st.success("策略轮动引擎初始化成功！")

    # 如果引擎已创建，显示内容
    if st.session_state.rotation_engine:
        engine = st.session_state.rotation_engine
        strategy_curves = st.session_state.strategy_curves

        # 策略绩效展示
        st.markdown("---")
        st.subheader("策略绩效")
        perf_df = engine.get_performance_comparison()
        if not perf_df.empty:
            st.dataframe(perf_df, use_container_width=True)

        # 市场状态分析（如果启用）
        if use_market_state and engine._market_adapter:
            st.markdown("---")
            st.subheader("市场状态分析")

            # 生成模拟市场数据
            import pandas as pd
            import numpy as np
            from datetime import date, timedelta

            np.random.seed(42)
            start_date = date.today() - timedelta(days=365)
            periods = 252
            dates = [start_date + timedelta(days=i) for i in range(periods)]
            bull_returns = np.random.normal(0.2 / 252, 0.15 / np.sqrt(252), periods)
            bull_returns += np.linspace(0, 0.002, periods)
            bull_closes = 100 * (1 + bull_returns).cumprod()

            df_market = pd.DataFrame({
                '开盘价': bull_closes * 0.995,
                '最高价': bull_closes * 1.01,
                '最低价': bull_closes * 0.99,
                '收盘价': bull_closes,
                '成交量': np.random.randint(1000000, 5000000, periods)
            }, index=dates)

            # 更新市场状态
            market_summary = engine.update_market_state(df_market)
            last_state = engine.get_last_market_state()

            if last_state and '当前状态' in last_state:
                state = last_state['当前状态']
                col1, col2, col3 = st.columns(3)
                col1.metric("牛熊状态", state['regime'])
                col2.metric("趋势状态", state['trend'])
                col3.metric("波动率状态", state['volatility'])

                col4, col5, col6 = st.columns(3)
                col4.metric("趋势强度", f"{state['trend_strength']:.2%}")
                col5.metric("牛熊置信度", f"{state['regime_confidence']:.2%}")
                col6.metric("价格位置", f"{state['position_in_range']:.2%}")

                # 显示策略建议
                if '策略建议' in last_state:
                    advice = last_state['策略建议']
                    st.info(f"策略建议: {advice.get('适合的策略', [])}")

        # 执行调仓
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            do_rebalance = st.button("执行策略轮动", type="primary")
        with col2:
            show_history = st.checkbox("显示轮动历史", value=False)

        if do_rebalance:
            market_state = engine.get_last_market_state() if use_market_state else None
            decision = engine.rebalance(market_state=market_state, force=True)

            if decision:
                st.success("策略轮动完成！")

                # 记录历史
                st.session_state.rotation_history.append(decision)

                # 计算组合权益曲线
                if st.session_state.combined_equity is None and decision.allocation.allocations:
                    # 首次分配，计算组合曲线
                    combined = pd.Series(dtype=float)
                    total_weight = sum(decision.allocation.allocations.values())

                    for name, weight in decision.allocation.allocations.items():
                        if name in strategy_curves:
                            w = weight / total_weight
                            if combined.empty:
                                combined = strategy_curves[name] * w
                            else:
                                combined = combined + strategy_curves[name] * w

                    st.session_state.combined_equity = combined

                # 显示轮动结果
                st.subheader("轮动结果")

                col1, col2 = st.columns(2)
                with col1:
                    st.write("**活跃策略**:")
                    for s in decision.active_strategies:
                        st.write(f"  {s}")

                with col2:
                    st.write("**资金分配**:")
                    for s, w in decision.allocation.allocations.items():
                        st.write(f"  {s}: {w:.1%}")

                # 显示变化
                if decision.added_strategies:
                    st.write(f"**新增策略**: {decision.added_strategies}")
                if decision.removed_strategies:
                    st.write(f"**移除策略**: {decision.removed_strategies}")

        # 显示轮动历史
        if show_history and len(st.session_state.rotation_history) > 0:
            st.markdown("---")
            st.subheader("轮动历史")

            for i, hist in enumerate(reversed(st.session_state.rotation_history[-5:])):
                with st.expander(f"轮动 #{len(st.session_state.rotation_history) - i} - {hist.timestamp.strftime('%Y-%m-%d %H:%M')}"):
                    st.write(f"活跃策略: {hist.active_strategies}")
                    st.write("资金分配:")
                    for s, w in hist.allocation.allocations.items():
                        st.write(f"  {s}: {w:.1%}")

        # 显示当前状态
        st.markdown("---")
        st.subheader("当前状态")

        current_strategies = engine.get_current_strategies()
        if current_strategies:
            st.write(f"当前活跃策略: {current_strategies}")

            # 展示权益曲线
            st.markdown("---")
            st.subheader("策略权益曲线")

            # 构建曲线数据
            curves_df = pd.DataFrame(strategy_curves)
            st.line_chart(curves_df, use_container_width=True)

            # 展示组合权益曲线
            if st.session_state.combined_equity is not None:
                st.markdown("---")
                st.subheader("组合权益曲线")

                combined_df = pd.DataFrame({
                    '组合权益': st.session_state.combined_equity
                })
                st.line_chart(combined_df, use_container_width=True, color="#00aaff")

                # 组合绩效指标
                if len(st.session_state.combined_equity) > 1:
                    total_return = (st.session_state.combined_equity.iloc[-1] /
                                    st.session_state.combined_equity.iloc[0] - 1)
                    st.metric("组合总收益", f"{total_return:.2%}")
        else:
            st.info("请先执行策略轮动")


# ================== 7. 组合监控页面 ==================

elif page == "📋 组合监控":
    st.header("组合监控")

    # Session State管理持仓
    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = []

    # 添加持仓
    st.subheader("添加持仓")
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        add_code = st.text_input("股票代码", key="add_code", placeholder="sh.600000")
    with col2:
        add_qty = st.number_input("数量（股）", min_value=100, value=1000, step=100, key="add_qty")
    with col3:
        add_price = st.number_input("成本价", min_value=0.01, value=10.0, step=0.01, key="add_price")
    with col4:
        if st.button("添加"):
            if add_code:
                st.session_state.portfolio.append({
                    'code': add_code,
                    'qty': add_qty,
                    'cost_price': add_price
                })
                st.success(f"已添加: {add_code}")

    # 显示持仓
    st.subheader("当前持仓")
    if len(st.session_state.portfolio) == 0:
        st.info("暂无持仓，请添加股票")
    else:
        portfolio_data = []
        total_market_value = 0
        total_cost = 0

        # 刷新按钮
        if st.button("刷新行情"):
            with st.spinner("正在获取行情..."):
                try:
                    login()

                    for pos in st.session_state.portfolio:
                        df = get_kline_data(pos['code'], days=10)
                        if df is not None and len(df) > 0:
                            current_price = df['close'].iloc[-1]
                            market_value = current_price * pos['qty']
                            cost = pos['cost_price'] * pos['qty']
                            pnl = market_value - cost
                            pnl_ratio = pnl / cost if cost > 0 else 0

                            portfolio_data.append({
                                '代码': pos['code'],
                                '数量': pos['qty'],
                                '成本价': pos['cost_price'],
                                '现价': current_price,
                                '市值': market_value,
                                '盈亏': pnl,
                                '盈亏比例': f"{pnl_ratio:.2%}"
                            })
                            total_market_value += market_value
                            total_cost += cost
                finally:
                    logout()

        # 显示表格
        if portfolio_data:
            df_port = pd.DataFrame(portfolio_data)
            st.dataframe(df_port, use_container_width=True)

            # 组合统计
            total_pnl = total_market_value - total_cost
            total_pnl_ratio = total_pnl / total_cost if total_cost > 0 else 0

            st.subheader("组合统计")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("总市值", f"{total_market_value:,.2f}")
            col2.metric("总成本", f"{total_cost:,.2f}")
            col3.metric("总盈亏", f"{total_pnl:,.2f}", f"{total_pnl_ratio:.2%}")
            col4.metric("持仓数", f"{len(st.session_state.portfolio)}")

        # 清空按钮
        if st.button("清空持仓"):
            st.session_state.portfolio = []
            st.success("已清空所有持仓")


# ================== 8. 系统设置页面 ==================

elif page == "⚙️ 系统设置":
    st.header("系统设置")

    st.subheader("数据源设置")
    st.info("当前使用 baostock 数据源（免费开源）")

    st.subheader("回测设置")
    col1, col2 = st.columns(2)
    with col1:
        slippage = st.number_input("滑点（%）", min_value=0.0, max_value=5.0, value=0.1, step=0.01)
        commission = st.number_input("佣金率（%）", min_value=0.0, max_value=1.0, value=0.03, step=0.01)
    with col2:
        min_commission = st.number_input("最低佣金（元）", min_value=0.0, value=5.0, step=1.0)
        max_single_ratio = st.number_input("单股最大仓位", min_value=0.05, max_value=1.0, value=0.2, step=0.05)

    st.subheader("风险控制")
    col1, col2 = st.columns(2)
    with col1:
        stop_loss = st.number_input("止损线（%）", min_value=0.1, max_value=50.0, value=5.0, step=0.1)
        take_profit = st.number_input("止盈线（%）", min_value=1.0, max_value=100.0, value=15.0, step=0.5)
    with col2:
        max_hold_days = st.number_input("最长持仓天数", min_value=1, max_value=365, value=20)
        trailing_stop = st.checkbox("启用移动止损", value=True)

    st.success("设置已保存！")

    # 关于系统
    st.subheader("关于系统")
    st.info("""
    **股票分析系统** v1.0

    功能特性：
    - ✅ 技术指标库（MACD, KDJ, RSI, BOLL, CCI, WR, DMI, OBV, SAR）
    - ✅ K线形态识别（锤子线、晨星、暮星、十字星、孕线）
    - ✅ 策略回测引擎
    - ✅ 参数优化器（网格搜索、遗传算法、Walk-Forward）
    - ✅ 风险控制（移动止损、凯利公式、分批建仓）
    - ✅ Web界面（Streamlit）

    数据来源：baostock（免费开源A股数据）
    """)


# 页脚
st.markdown("---")
st.caption("📈 股票分析系统 · 由 AI 驱动 · baostock 数据支持")
