@echo off
set PATH=C:\Program Files (x86)\Lenovo\LegionZone\2.0.23.1161\SESDK\plugins\SEGameHL\SEGameHLEditor;%PATH%
cd /d "d:\Suzie_NJU\llm_app\charsiu_demo2.1\charsiu-demo\backend"
call .venv\Scripts\activate.bat
set PYTHONPATH=%cd%
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload