@echo off
chcp 65001 >nul
if not exist "%~dp0install\install.ps1" (
  echo Giải nén cả file zip ra một thư mục trước, rồi bấm Cai-dat trong thư mục đó.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install\install.ps1" %*
pause
