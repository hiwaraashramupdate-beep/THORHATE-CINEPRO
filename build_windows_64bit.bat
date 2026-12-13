@echo off
setlocal
echo ==========================================
echo       THORHATE CINEPRO - Windows 64-bit
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install 64-bit Python 3.10+ first.
  pause
  exit /b 1
)
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --windowed --name THORHATECINEPRO main.py
if errorlevel 1 (
  echo Build failed. Check the error messages above.
  pause
  exit /b 1
)
echo.
echo Build complete. Find the app in the dist\THORHATECINEPRO folder.
pause
