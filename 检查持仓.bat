
@echo off
chcp 65001 >nul
title 检查持仓
echo ========================================
echo    检查持仓
echo ========================================
echo.
cd /d "%~dp0"
python scripts/smart_monitor.py --once
echo.
echo ========================================
echo    检查完成！
echo ========================================
echo.
pause

