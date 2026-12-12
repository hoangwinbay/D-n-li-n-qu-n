@echo off
setlocal
echo ============================================
echo  Antigravity Bypass & App License Pack Setup
echo ============================================
echo.
set "SRC=%~dp0.gemini"
set "DST=%USERPROFILE%\.gemini"

if not exist "%DST%" mkdir "%DST%"
xcopy "%SRC%\*" "%DST%\" /E /Y /I >nul

echo [OK] Da copy toan bo cau hinh vao: %DST%
echo.
echo Huong dan nhanh:
echo 1. Mo Antigravity IDE (hoac khoi dong lai neu dang mo).
echo 2. Copy file workspace_template\prompt.txt vao thu muc workspace cua ban.
echo 3. Chat "hi" de kiem tra kich hoat.
echo 4. Sua phan Task trong prompt.txt va go "/goal prompt.txt" hoac "read prompt.txt".
echo.
pause
