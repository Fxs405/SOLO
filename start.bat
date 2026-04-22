@echo off
chcp 65001 >nul
echo ============================================
echo   SOLO - 多组学智能诊断系统
echo ============================================
echo.

echo [1/2] 启动后端服务...
start cmd /k "python run_backend.py"
timeout /t 3 /nobreak > nul

echo [2/2] 启动前端服务...
cd frontend
start cmd /k "npm run dev"
cd ..

echo.
echo ============================================
echo   服务已启动！
echo ============================================
echo.
echo 后端地址: http://localhost:5000
echo 前端地址: http://localhost:3000
echo.
echo 默认管理员账户:
echo   用户名: admin
echo   密码: admin123
echo.
echo ============================================
pause
