#!/bin/bash
# 叉烧 (Char Siu) 启动脚本 - Docker部署用
cd /app/charsiu-demo/backend
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
