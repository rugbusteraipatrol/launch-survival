@echo off
cd /d C:\rb\launch-survival
"C:\rb\launch-survival\.venv\Scripts\python.exe" -m survival hourly >> logs\hourly.log 2>&1
rem publish the refreshed dashboard data (Cloudflare Pages project launch-survival)
call "C:\Program Files\nodejs\npx.cmd" wrangler pages deploy web --project-name launch-survival --branch main --commit-dirty=true >> logs\deploy.log 2>&1
