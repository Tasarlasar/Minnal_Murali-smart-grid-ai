@echo off
echo ========================================
echo  RESTARTING AGSE BACKEND SERVER
echo ========================================
echo.

echo Stopping any running Python processes...
taskkill /F /IM python.exe 2>nul
timeout /t 2 /nobreak >nul

echo.
echo Starting backend server...
cd backend
python main.py

pause
