@echo off
where python.exe >nul 2>nul
if not errorlevel 1 goto python
where py.exe >nul 2>nul
if not errorlevel 1 goto launcher
echo CStart needs Python 3 on PATH. Install it and reopen your terminal. 1>&2
exit /b 1

:python
python "%~dp0cstart.py" %*
exit /b %errorlevel%

:launcher
py -3 "%~dp0cstart.py" %*
exit /b %errorlevel%
