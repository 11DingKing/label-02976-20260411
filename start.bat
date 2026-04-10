@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

:: =====================================================
:: 版本要求配置
:: =====================================================
set REQUIRED_PYTHON_VERSION=3.11
set TARGET_PYTHON_VERSION=3.12.0
set APP_NAME=RemoteForge
set VENV_DIR=backend-app\.venv
:: =====================================================

echo ============================================
echo   %APP_NAME% - 一键启动脚本
echo   版本管理 + 自动升级
echo ============================================
echo.

:: =====================================================
:: Step 1: 检测 Python
:: =====================================================
echo [1/3] 检测 Python 环境...

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo   ✗ Python 未安装
    goto :install_python
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_CURRENT=%%v
for /f "tokens=1,2 delims=." %%a in ("%PY_CURRENT%") do set PY_MAJOR=%%a.%%b

if "%PY_MAJOR%" LSS "%REQUIRED_PYTHON_VERSION%" (
    echo   ⚠ Python %PY_CURRENT% 版本过低（需要 ^>= %REQUIRED_PYTHON_VERSION%）
    goto :install_python
)

echo   ✓ Python %PY_CURRENT% 已安装
goto :setup_venv

:install_python
echo   → 正在安装 Python %TARGET_PYTHON_VERSION%...
where winget >nul 2>&1
if %errorlevel% equ 0 (
    winget install Python.Python.3.12 --silent --accept-source-agreements --accept-package-agreements
) else (
    where choco >nul 2>&1
    if %errorlevel% equ 0 (
        choco install python --version=%TARGET_PYTHON_VERSION% -y
    ) else (
        echo   → 正在打开 Python 下载页面...
        start https://www.python.org/downloads/
        echo   请安装 Python %TARGET_PYTHON_VERSION% 后重新运行此脚本
        pause
        exit /b 1
    )
)
call refreshenv 2>nul

:: =====================================================
:: 创建/激活虚拟环境
:: =====================================================
:setup_venv
echo.
echo      配置 Python 虚拟环境...

if not exist "%VENV_DIR%" (
    echo   → 创建虚拟环境: %VENV_DIR%
    python -m venv "%VENV_DIR%"
    if %errorlevel% neq 0 (
        echo   ❌ 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo   ✓ 虚拟环境创建完成
) else (
    echo   ✓ 虚拟环境已存在: %VENV_DIR%
)

echo   → 激活虚拟环境...
call "%VENV_DIR%\Scripts\activate.bat"
echo   ✓ 虚拟环境已激活

:: 升级 pip
echo   → 升级 pip...
"%VENV_DIR%\Scripts\pip.exe" install --upgrade pip -q
echo   ✓ pip 已就绪

:: =====================================================
:: Step 2: 安装项目依赖
:: =====================================================
echo.
echo [2/3] 安装项目依赖...

if exist "backend-app\requirements.txt" (
    "%VENV_DIR%\Scripts\pip.exe" install -r backend-app\requirements.txt -q
    echo   ✓ 依赖安装完成
)

:: =====================================================
:: Step 3: 启动应用
:: =====================================================
echo.
echo [3/3] 启动应用...
echo.
echo ==========================================
echo   请选择要启动的组件:
echo   1) 被控端 (Server)
echo   2) 控制端 (Client)
echo   3) 同时启动两端 (开发调试)
echo ==========================================
echo.
set /p choice=请输入选项 (1/2/3):

set PY_BIN=..\%VENV_DIR%\Scripts\python.exe
cd backend-app

if "%choice%"=="1" (
    echo.
    echo 正在启动被控端...
    "%PY_BIN%" run_server.py
) else if "%choice%"=="2" (
    echo.
    echo 正在启动控制端...
    "%PY_BIN%" run_client.py
) else if "%choice%"=="3" (
    echo.
    echo 正在同时启动两端...
    start "" "%PY_BIN%" run_server.py
    timeout /t 2 /nobreak >nul
    "%PY_BIN%" run_client.py
) else (
    echo 默认启动控制端...
    "%PY_BIN%" run_client.py
)

pause
exit /b 0
