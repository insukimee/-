@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% -m reply_bot --export 답글기록.csv
echo 답글기록.csv 로 저장했습니다.
pause
