@echo off
echo Starting 11-GA Driver's License Processing Pipeline...
cd dl_processing
python run_all.py
cd ..
echo.
echo Press any key to exit...
pause > nul 