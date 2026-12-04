@echo off
cd /d C:\rb\launch-survival
set PYTHONPATH=.
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex meteora-dbc --fail-sample 100
.venv\Scripts\python.exe -X utf8 scripts\price_test.py --target 24 --dex pump-fun --skip-passers --fail-min-volume 300 --fail-sample 600 --seed 7
