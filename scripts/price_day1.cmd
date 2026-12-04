@echo off
cd /d C:\rb\launch-survival
set PYTHONPATH=.
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex pump-fun --fail-sample 300
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex meteora-dbc --fail-sample 100
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex letsbonk-fun --fail-sample 100
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex raydium-launchlab --fail-sample 100
