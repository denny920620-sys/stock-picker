
@echo off
chcp 65001 >nul
title 股票监控 - 利欧股份+远东传动
echo ========================================
echo    股票持仓监控
echo ========================================
echo.
echo 正在启动智能监控...
echo.
cd /d "%~dp0"
python scripts/smart_monitor.py
echo.
pause

