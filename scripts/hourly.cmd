@echo off
cd /d C:\rb\launch-survival
"C:\rb\launch-survival\.venv\Scripts\python.exe" -m survival hourly >> logs\hourly.log 2>&1
rem Publish the refreshed dashboard (Cloudflare Pages project launch-survival).
rem A scheduled task cannot refresh wrangler's browser login, so it needs CLOUDFLARE_API_TOKEN
rem (Pages: Edit) in .env, which wrangler reads from this folder. The account id is not a secret.
set CLOUDFLARE_ACCOUNT_ID=26896a3610c2b073dbfb6c4bb2e625dd
call "C:\Program Files\nodejs\npx.cmd" wrangler pages deploy web --project-name launch-survival --branch main --commit-dirty=true >> logs\deploy.log 2>&1
