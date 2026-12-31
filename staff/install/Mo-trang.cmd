@echo off
chcp 65001 >nul
title Video của tôi
cd /d "%~dp0"
python -B -m desk || pause
