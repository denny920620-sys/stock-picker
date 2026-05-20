
"""
复制文件到static目录并补充样式
"""
from pathlib import Path
import shutil

print("正在复制文件...")

# 创建目录
static_js = Path("backend/web/static/js")
static_css = Path("backend/web/static/css")
static_js.mkdir(parents=True, exist_ok=True)
static_css.mkdir(parents=True, exist_ok=True)

# 复制JS文件
js_files = ["main.js", "analysis.js", "screener.js", "portfolio.js", "backtest.js", "watchlist.js"]
for f in js_files:
    src = Path("frontend/js") / f
    dst = static_js / f
    if src.exists():
        shutil.copy(src, dst)
        print(f"✓ 复制 {f}")

# 复制CSS
css_src = Path("frontend/css/style.css")
css_dst = static_css / "style.css"
if css_src.exists():
    shutil.copy(css_src, css_dst)
    print("✓ 复制 style.css")

    # 补充样式
    css_content = css_src.read_text(encoding="utf-8")
    if "btn-small" not in css_content:
        extra_css = """

/* 补充样式 */
.btn-small {
    padding: 4px 8px;
    font-size: 12px;
}
.btn-danger {
    background-color: #EF4444;
    color: white;
}
.btn-danger:hover {
    background-color: #DC2626;
}
.text-center {
    text-align: center;
}
.positive {
    color: #EF4444;
}
.negative {
    color: #10B981;
}
.data-table {
    width: 100%;
    border-collapse: collapse;
}
.data-table th,
.data-table td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #E5E7EB;
}
.data-table th {
    background-color: #F9FAFB;
    font-weight: 600;
}
.card {
    background: white;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}
.card-header {
    padding: 16px 20px;
    border-bottom: 1px solid #E5E7EB;
}
.card-body {
    padding: 20px;
}
.page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
}
.search-bar {
    display: flex;
    gap: 12px;
}
.search-bar input {
    padding: 10px 14px;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    width: 300px;
}
"""
        css_content += extra_css
        css_src.write_text(css_content, encoding="utf-8")
        static_css.joinpath("style.css").write_text(css_content, encoding="utf-8")
        print("✓ 补充样式")

print("\n✓ 所有文件已就绪！")
print("\n现在请运行: python start_simple.py")
print("然后访问: http://localhost:5000\n")
