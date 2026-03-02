@echo off
chcp 65001 >nul
echo 启动叉烧项目...
echo.

cd /d "%~dp0"

echo 清理端口...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do taskkill /PID %%a /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173') do taskkill /PID %%a /F >nul 2>&1
timeout /t 1 /nobreak >nul

echo.
echo 启动后端...
start "后端服务" powershell -NoProfile -Command "cd '%~dp0backend'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo 启动前端...
start "前端服务" powershell -NoProfile -Command "cd '%~dp0web'; npm run dev"

echo.
echo 服务启动完成！
echo 后端: http://localhost:8000
echo 前端: http://localhost:5173
echo 按任意键关闭此窗口...
timeout /t 5 >nul
