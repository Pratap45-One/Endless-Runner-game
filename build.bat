@echo off
REM Build executable with PyInstaller (Windows)
REM Requires PyInstaller installed: pip install pyinstaller
pyinstaller --onefile --add-data "assets;assets" main.py
echo Build finished. Check dist\main.exe
pause
