@echo off
chcp 65001
echo ====================================
echo   股票分析系统 - Web界面启动
echo ====================================
echo.
echo 正在启动 Streamlit 服务...
echo 启动后请在浏览器访问: http://localhost:8501
echo.
echo 按 Ctrl+C 停止服务
echo.
echo ====================================
echo.

streamlit run web_app.py --server.port 8501

pause
