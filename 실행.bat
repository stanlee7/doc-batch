@echo off
chcp 65001 >nul
set OLLAMA_MODELS=C:\ProgramData\LocalDocAI\models
cd /d "%~dp0"
python app.py
if errorlevel 1 pause
