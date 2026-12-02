@echo off
cd /d C:\rb\launch-survival
"C:\rb\launch-survival\.venv\Scripts\python.exe" -m survival hourly >> logs\hourly.log 2>&1

