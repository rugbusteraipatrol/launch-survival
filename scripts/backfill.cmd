@echo off
rem Backfill run 2026-12-02: capture2 stopped at 94h (15:43 UTC), capture3 never ran.
rem pump.fun gap = births 2026-11-26T14 .. 2026-11-28T17 (ages ~96-149h now); other pads 24-168h.
cd /d C:\rb\launch-survival
.venv\Scripts\python.exe -m survival capture --dexes pump-fun --from-hours 95 --to-hours 152 --step 1
.venv\Scripts\python.exe -m survival capture --dexes raydium-launchlab,meteora-dbc,bags-fm,letsbonk-fun,moonit --from-hours 24 --to-hours 168 --step 2
