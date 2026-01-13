@echo off
echo Starting TX-3 Driver's License Processing Pipeline...
cd dl_processing
python run_all.py
cd ..
echo.
echo Press any key to exit...
pause > nul