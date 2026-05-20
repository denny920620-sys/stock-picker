"""
应用所有修复
"""
from pathlib import Path
import shutil

print("正在应用所有修复...")

# 1. 替换路由文件
routes_dir = Path("D:/股票选股系统/backend/web")
shutil.copy(routes_dir / "routes_final.py", routes_dir / "routes.py")
print("OK 已更新路由文件")

# 2. 更新选股页面标题
screener_html = Path("D:/股票选股系统/backend/web/templates/screener.html")
content = screener_html.read_text(encoding='utf-8')
content = content.replace("选股结果 - 股票选股系统", "选股策略 - 股票选股系统")
content = content.replace("<h1>选股结果</h1>", "<h1>选股策略</h1>")
screener_html.write_text(content, encoding='utf-8')
print("OK 已更新选股策略页面")

# 3. 更新组合监控页面为股票监控
portfolio_html = Path("D:/股票选股系统/backend/web/templates/portfolio.html")
content = portfolio_html.read_text(encoding='utf-8')
content = content.replace("组合监控 - 股票选股系统", "股票监控 - 股票选股系统")
content = content.replace("<h1>组合监控</h1>", "<h1>股票监控</h1>")
portfolio_html.write_text(content, encoding='utf-8')
print("OK 已更新股票监控页面")

# 4. 确保JS文件在static目录
frontend_dir = Path("D:/股票选股系统/frontend/js")
static_js_dir = Path("D:/股票选股系统/backend/web/static/js")
static_css_dir = Path("D:/股票选股系统/backend/web/static/css")

static_js_dir.mkdir(exist_ok=True)
static_css_dir.mkdir(exist_ok=True)

for js_file in ["main.js", "analysis.js", "screener.js", "portfolio.js", "backtest.js"]:
    src = frontend_dir / js_file
    dst = static_js_dir / js_file
    if src.exists():
        shutil.copy(src, dst)
        print(f"OK 已复制 {js_file}")

# 复制CSS
frontend_css_dir = Path("D:/股票选股系统/frontend/css")
for css_file in ["style.css"]:
    src = frontend_css_dir / css_file
    dst = static_css_dir / css_file
    if src.exists():
        shutil.copy(src, dst)
        print(f"OK 已复制 {css_file}")

print("\n所有修复已应用完成！")
