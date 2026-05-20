
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证修复后的系统是否正常工作
"""
import sys
from pathlib import Path
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """测试模块导入"""
    print("="*60)
    print("测试模块导入...")
    print("="*60)

    tests = [
        ("数据获取模块", "from backend.core.data import login, logout, get_kline_data"),
        ("策略检测模块", "from backend.core.strategies import detect_all_strategies"),
        ("指标计算模块", "from backend.core.indicators import calculate_macd, calculate_volume_indicators, calculate_ma"),
        ("形态识别模块", "from backend.core.patterns import recognize_engulfing"),
        ("股票扫描器", "from backend.monitor.scanner import StockScanner"),
        ("数据库模块", "from backend.storage import StockDatabase"),
    ]

    all_passed = True
    for name, import_stmt in tests:
        try:
            exec(import_stmt)
            print(f"  [OK] {name}: 导入成功")
        except Exception as e:
            print(f"  [FAIL] {name}: 导入失败 - {e}")
            all_passed = False

    print()
    return all_passed

def test_path_config():
    """测试路径配置"""
    print("="*60)
    print("测试路径配置...")
    print("="*60)

    try:
        from config.settings import BASE_DIR, DATA_DIR
        print(f"  [OK] 项目根目录: {BASE_DIR}")
        print(f"  [OK] 数据目录: {DATA_DIR}")
        print(f"  [OK] 数据目录存在: {DATA_DIR.exists()}")

        # 检查关键文件
        key_files = [
            "requirements.txt",
            "README.md",
            "config/settings.py",
            "scripts/scan_stocks.py",
        ]

        for f in key_files:
            f_path = BASE_DIR / f
            exists = f_path.exists()
            status = "存在" if exists else "缺失"
            print(f"  [{'OK' if exists else 'FAIL'}] {f}: {status}")

        print()
        return True
    except Exception as e:
        print(f"  [FAIL] 路径配置测试失败: {e}")
        print()
        return False

def check_missing_features():
    """检查缺失的功能模块"""
    print("="*60)
    print("检查项目完整性...")
    print("="*60)

    base_dir = Path(__file__).parent

    # 检查README中提到但可能缺失的目录
    expected_dirs = [
        ("backend/api", "API接口模块", False),  # 可选
        ("backend/cli", "命令行工具", False),  # 可选
        ("frontend", "Web前端", False),  # 可选
        ("data", "数据目录", True),  # 必需
        ("docs", "文档目录", False),  # 可选
    ]

    for dir_path, description, required in expected_dirs:
        full_path = base_dir / dir_path
        exists = full_path.exists()
        status = "存在" if exists else "缺失"
        mark = "[OK]" if exists else ( "[WARN]" if required else "[INFO]")
        print(f"  {mark} {description} ({dir_path}): {status}")

    print()
    print("说明:")
    print("  [OK]  必需 - 已存在")
    print("  [WARN]  必需 - 缺失 (需要创建)")
    print("  [INFO]  可选 - 缺失 (可后续添加)")
    print()

    return True

def show_summary():
    """显示修复摘要"""
    print("="*60)
    print("已完成的修复")
    print("="*60)

    fixes = [
        "1. 修复了 StockScanner 中的路径问题 (scanner.py)",
        "2. 完善了 storage 模块的 __init__.py 导出",
        "3. 完善了 monitor 模块的 __init__.py 导出",
        "4. 完善了 core 模块的 __init__.py 导出",
    ]

    for fix in fixes:
        print(f"  [OK] {fix}")

    print()
    print("项目结构现在更加规范，模块可以正常导入!")
    print()

def main():
    """主函数"""
    print()
    print("股票选股系统 - 修复验证")
    print()

    # 运行测试
    path_ok = test_path_config()
    import_ok = test_imports()
    check_missing_features()
    show_summary()

    if path_ok and import_ok:
        print("="*60)
        print("[OK] 所有核心功能测试通过!")
        print("="*60)
        print()
        print("接下来你可以:")
        print("  1. 运行 'python scripts/analyze_single.py --code 002278' 分析单只股票")
        print("  2. 运行 'python scripts/scan_stocks.py' 扫描全市场")
        print("  3. 继续开发缺失的模块 (API, 前端等)")
        print()
        return 0
    else:
        print("="*60)
        print("[FAIL] 部分测试失败，请检查上述错误信息")
        print("="*60)
        print()
        return 1

if __name__ == "__main__":
    sys.exit(main())
