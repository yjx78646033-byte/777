@echo off
chcp 65001 >nul
echo ============================================
echo   InStock 融合版 - 启动检查工具
echo ============================================
echo.

:: 检查 Python
echo [1/4] 检查 Python...
python --version >nul 2>&1
if %errorlevel% equ 0 (
    python --version
    echo ✅ Python 已安装
) else (
    echo ❌ Python 未安装或不在 PATH 中
    echo 请安装 Python 3.8+ 或运行: path\to\python\python.exe server.py
)

:: 检查端口
echo.
echo [2/4] 检查端口 5000...
netstat -ano | findstr ":5000 " >nul 2>&1
if %errorlevel% equ 0 (
    echo ❌ 端口 5000 已被占用
    echo 请先关闭占用端口的程序
) else (
    echo ✅ 端口 5000 可用
)

:: 检查文件完整性
echo.
echo [3/4] 检查项目文件...
set MISSING=0
for %%f in (server.py instock_core.py adata_integration.py xueqiu_crawler.py lhfupan_crawler.py alpha_factors.py static\index.html cookies.json) do (
    if not exist "%%f" (
        echo ❌ 缺少: %%f
        set /a MISSING+=1
    )
)
if %MISSING% equ 0 echo ✅ 所有文件完整

:: 启动
echo.
echo [4/4] 启动服务器...
start http://localhost:5000
python server.py

pause
