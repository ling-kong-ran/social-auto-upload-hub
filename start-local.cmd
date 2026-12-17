@echo off
chcp 65001 > nul
title social-auto-upload 一键启动
cd /d "%~dp0"
set "PLAYWRIGHT_BROWSERS_PATH=%~dp0.runtime\ms-playwright"

echo [1/2] 启动后端服务 (http://localhost:5409)...
start "SAU Backend" cmd /k ""%~dp0.venv\Scripts\python.exe" "%~dp0sau_backend.py""

echo [2/2] 启动前端 Web 界面 (http://localhost:5173)...
start "SAU Frontend" cmd /k "cd /d "%~dp0sau_frontend" && npm run dev -- --host 127.0.0.1"

echo.
echo 已在两个新窗口中启动服务，浏览器将自动打开 http://localhost:5173
echo 如需使用全 18 平台最新 CLI，请运行: .venv\Scripts\sau.exe --help
pause
