@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 安装依赖...
pip install -r requirements.txt -q
echo 启动服务器...
python server.py
pause
