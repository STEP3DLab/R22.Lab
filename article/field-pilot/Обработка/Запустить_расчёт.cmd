@echo off
chcp 65001 >nul
pushd "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "Расчёт.py"
goto end
:python
python "Расчёт.py"
:end
echo.
pause
popd
