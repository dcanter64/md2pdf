@echo off
setlocal

cd /d "%~dp0"

echo md2pdf launcher
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo.
        echo Failed to create the virtual environment. Make sure Python is installed and on PATH.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import fitz" >nul 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo Failed to install dependencies.
        pause
        exit /b 1
    )
) else (
    echo Dependencies already installed.
)

if not exist "MDs2Convert" mkdir "MDs2Convert"
if not exist "ConvertedPDFs" mkdir "ConvertedPDFs"

echo.
echo Put Markdown files in: %cd%\MDs2Convert
echo PDF output will be written to: %cd%\ConvertedPDFs
echo.

".venv\Scripts\python.exe" convert_folder.py --combine
set "EXIT_CODE=%errorlevel%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo Converter exited with code %EXIT_CODE%.
)

pause
exit /b %EXIT_CODE%
