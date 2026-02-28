@echo off
chcp 65001 >nul
echo ====================================
echo   向僵尸开炮 - 依赖安装脚本
echo ====================================
echo.

cd /d "%~dp0"

echo 正在安装依赖...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [错误] 安装失败，请检查网络连接或尝试手动安装:
    echo pip install -r requirements.txt
) else (
    echo.
    echo [成功] 依赖安装完成!
    echo 现在可以运行 run.bat 启动程序
)

pause
