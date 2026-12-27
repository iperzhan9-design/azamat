@echo off
chcp 65001 >nul
title Azamat
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor 3072; $w=New-Object Net.WebClient; $w.Encoding=[Text.Encoding]::UTF8; Invoke-Expression $w.DownloadString('https://raw.githubusercontent.com/iperzhan9-design/azamat/main/setup.ps1')"
timeout /t 15
