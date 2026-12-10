@echo off
REM One command to run the Bengaluru clean-air routing app: start.cmd
cd /d "%~dp0"
where py >nul 2>nul && (py -3 bangalore\launch.py %*) || (python bangalore\launch.py %*)
