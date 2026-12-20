@echo off
title Radar de vagas (Gupy) - deixe aberto
cd /d %~dp0
set PYTHONUTF8=1
python coletar_gupy.py --loop 3
pause
