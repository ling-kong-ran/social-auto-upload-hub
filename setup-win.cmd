@echo off
chcp 65001 > nul
title social-auto-upload-hub 一键环境初始化
cd /d "%~dp0"

echo ==================================================
echo  social-auto-upload-hub Windows 一键初始化脚本
echo  所有运行依赖均安装在当前目录 (.venv / .runtime)，不占用 C 盘
echo ==================================================
echo.

where uv >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 uv，请先安装 uv：https://docs.astral.sh/uv/
    pause
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 Node.js / npm，请先安装 Node.js 18+
    pause
    exit /b 1
)

echo [1/5] 创建 Python 3.11 虚拟环境 (.venv)...
uv venv --python 3.11
if errorlevel 1 exit /b 1

echo [2/5] 安装后端与主线 CLI 依赖...
uv pip install --python .venv\Scripts\python.exe -e ".[web]" playwright xhs schedule pillow
if errorlevel 1 exit /b 1

echo [3/5] 下载 Chromium 浏览器到当前目录 (.runtime\ms-playwright)...
set "PLAYWRIGHT_BROWSERS_PATH=%~dp0.runtime\ms-playwright"
.venv\Scripts\patchright.exe install chromium

echo [4/5] 生成默认配置并初始化本地目录...
if not exist "conf.py" copy /y "conf.example.py" "conf.py" >nul
if not exist "videoFile" mkdir "videoFile"
if not exist "cookies" mkdir "cookies"
if not exist "cookiesFile" mkdir "cookiesFile"
pushd db
..\.venv\Scripts\python.exe createTable.py
popd

echo [5/5] 安装前端 Vue 依赖...
pushd sau_frontend
call npm install
popd

echo.
echo ==================================================
echo  初始化完成！请双击 start-local.cmd 启动 Web 界面
echo  访问地址：http://127.0.0.1:5173/
echo ==================================================
pause
