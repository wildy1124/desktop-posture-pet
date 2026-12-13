@echo off
setlocal
cd /d "%~dp0"
echo Desktop Posture Pet - Windows x64 build
echo.
where py >nul 2>&1
if errorlevel 1 goto no_python
py -3.14 -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8 == 64 else 1)"
if errorlevel 1 goto bad_python
if not exist .build-venv\Scripts\python.exe (
  echo Creating build environment...
  py -3.14 -m venv .build-venv
  if errorlevel 1 goto failed
)
echo Installing build dependencies. Internet is required...
".build-venv\Scripts\python.exe" -m pip install "PySide6==6.12.0" "pynput==1.8.2" "pyinstaller==6.22.3"
if errorlevel 1 goto failed
echo Building executable. This may take several minutes...
".build-venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name DesktopPosturePet --add-data "assets\pet.png;assets" --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 main.py
if errorlevel 1 goto failed
echo.
echo Build complete: dist\DesktopPosturePet.exe
echo This is a test build. Please test camera and input detection.
pause
exit /b 0
:no_python
echo Python Launcher not found. Install 64-bit Python 3.14 with the Python Launcher.
pause
exit /b 1
:bad_python
echo Python 3.14 x64 not found. Install 64-bit Python 3.14 with the Python Launcher.
pause
exit /b 1
:failed
echo.
echo Build failed. Please take a screenshot of the error messages above.
pause
exit /b 1
