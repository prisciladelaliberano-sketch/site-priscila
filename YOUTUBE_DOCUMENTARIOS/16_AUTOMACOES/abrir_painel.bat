@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (.venv\Scripts\python.exe produtora.py painel) else (python produtora.py painel)
pause
