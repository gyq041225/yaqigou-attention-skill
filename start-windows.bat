@echo off
chcp 65001 >nul
title Attention Skill - Local AI Server

echo.
echo ========================================
echo   Attention Skill - Visual Attention Analyzer
echo ========================================
echo.

cd /d "%~dp0"

if not exist "venv\Scripts\activate.bat" (
    echo [!] 检测到虚拟环境不存在,首次启动需要先初始化
    echo.
    echo 请先在 PowerShell 跑:
    echo   python -m venv venv
    echo   .\venv\Scripts\activate
    echo   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    echo.
    pause
    exit /b 1
)

echo [*] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [*] 启动服务...
echo.
echo --------------------------------------------------
echo  网页上传  → http://localhost:5005
echo  健康检查  → http://localhost:5005/health
echo --------------------------------------------------
echo  关闭服务  → 按 Ctrl+C 或直接关闭此窗口
echo --------------------------------------------------
echo.

python server.py

echo.
echo [*] 服务已停止
pause
