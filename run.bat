@echo off
chcp 65001 >nul
title 向僵尸开炮辅助工具
cd /d "%~dp0"
python start.py
pause
