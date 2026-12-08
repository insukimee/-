@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
set /p NAME=플랫폼 이름을 영어로 입력하세요 (예: naver): 
%PY% -m reply_bot --setup %NAME%
pause
