@echo off
setlocal
pushd "%~dp0" || exit /b 2
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" sandbox.py --api ambas
) else (
    where py.exe >nul 2>&1
    if errorlevel 1 (
        python sandbox.py --api ambas
    ) else (
        py -3 sandbox.py --api ambas
    )
)
set "resultado=%errorlevel%"
popd
pause
exit /b %resultado%
