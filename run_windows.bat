@echo off
title KHOJ ORIGIN AI STUDIO
cd /d "%~dp0"
if not exist .venv (
  py -3.11 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
if not exist credentials mkdir credentials
if not exist output\videos mkdir output\videos
if not exist output\thumbnails mkdir output\thumbnails
echo.
echo Starting KHOJ ORIGIN AI STUDIO...
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
