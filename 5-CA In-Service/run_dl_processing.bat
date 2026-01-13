@echo off
echo Starting 5-CA Driver's License Processing Pipeline...
cd dl_processing
python run_all.py
cd ..
echo.
echo Press any key to exit...
pause > nul 