@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% -m pip install -r requirements.txt
%PY% -m playwright install chromium
if not exist config.yaml copy config.example.yaml config.yaml
echo.
echo 설치가 끝났습니다. config.yaml 을 열어 매장 이름을 바꾸세요.
pause
