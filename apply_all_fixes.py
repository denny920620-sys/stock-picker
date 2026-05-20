"""
应用所有修复
"""
from pathlib import Path
import shutil

print("正在应用所有修复...")

# 1. 替换路由文件
routes_dir = Path("D:/股票选股系统/backend/web")
shutil.copy(routes_dir / "routes_final.py", routes_dir / "routes.py")
print("✓ 已更新路由文件")

# 2. 更新选股页面标题
screener_html = Path("D:/股票选股系统/backend/web/templates/screener.html")
content = screener_html.read_text(encoding='utf-8')
content = content.replace("选股结果 - 股票选股系统", "选股策略 - 股票选股系统")
content = content.replace("<h1>选股结果</h1>", "<h1>选股策略</h1>")

# 添加策略说明区域
strategy_info = '''
    <!-- 策略说明 -->
    <div class="strategy-info-section">
        <h3>策略说明</h3>
        <div class="strategy-list">
            <div class="strategy-item">
                <div class="strategy-title">📊 孕线擒牛战法</div>
                <div class="strategy-desc">K线形态：前一根K线完全包含后一根K线，是反转信号。出现此形态后，股价往往有较大变化。</div>
            </div>
            <div class="strategy-item">
                <div class="strategy-title">📈 底量超顶量战法</div>
                <div class="strategy-desc">成交量：底部成交量超过前期顶部成交量，是资金介入信号。说明有主力资金在低位吸纳筹码。</div>
            </div>
            <div class="strategy-item">
                <div class="strategy-title">🔗 MACD+KDJ共振</div>
                <div class="strategy-desc">技术指标：MACD和KDJ同时出现买入信号，胜率更高。双指标共振，提高交易准确性。</div>
            </div>
        </div>
    </div>
'''

if "策略说明" not in content:
    # 在筛选区域后面插入
    insert_pos = content.find("</div>", content.find("filter-section")) + 6
    content = content[:insert_pos] + strategy_info + content[insert_pos:]

# 添加策略说明的样式
extra_css = '''
.strategy-info-section {
    background: white;
    padding: 24px;
    border-radius: 12px;
    margin-bottom: 24px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.strategy-info-section h3 {
    font-size: 18px;
    color: #1e293b;
    margin-bottom: 16px;
}

.strategy-list {
    display: grid;
    gap: 16px;
}

.strategy-item {
    padding: 16px;
    background: #f8fafc;
    border-radius: 8px;
}

.strategy-title {
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 8px;
}

.strategy-desc {
    font-size: 14px;
    color: #64748b;
    line-height: 1.6;
}
'''

if "strategy-info-section" not in content:
    content = content.replace("{% block extra_css %}", "{% block extra_css %}" + extra_css)

screener_html.write_text(content, encoding='utf-8')
print("✓ 已更新选股策略页面")

# 3. 更新组合监控页面为股票监控
portfolio_html = Path("D:/股票选股系统/backend/web/templates/portfolio.html")
content = portfolio_html.read_text(encoding='utf-8')
content = content.replace("组合监控 - 股票选股系统", "股票监控 - 股票选股系统")
content = content.replace("<h1>组合监控</h1>", "<h1>股票监控</h1>")
portfolio_html.write_text(content, encoding='utf-8')
print("✓ 已更新股票监控页面")

# 4. 确保JS文件在static目录
frontend_dir = Path("D:/股票选股系统/frontend/js")
static_js_dir = Path("D:/股票选股系统/backend/web/static/js")

static_js_dir.mkdir(exist_ok=True)

for js_file in ["main.js", "analysis.js", "screener.js", "portfolio.js", "backtest.js"]:
    src = frontend_dir / js_file
    dst = static_js_dir / js_file
    if src.exists():
        shutil.copy(src, dst)
        print(f"✓ 已复制 {js_file}")

# 5. 更新main.js为简化版
main_simple = Path("D:/股票选股系统/frontend/js/main_simple.js")
if main_simple.exists():
    shutil.copy(main_simple, frontend_dir / "main.js")
    shutil.copy(main_simple, static_js_dir / "main.js")
    print("✓ 已更新main.js")

print("\n所有修复已应用完成！")
print("\n现在请重启服务器：")
print("cd D:/股票选股系统")
print("python start_simple.py")
