#!/bin/bash
lsof -ti:8000,5500 | xargs kill -9 2>/dev/null || true
cd /Users/basith/Desktop/mentor/Mentor_Mangement_System/backend
rm -f dev.db
source .venv/bin/activate
python create_users.py
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 > backend.log 2>&1 &
cd ../frontend
nohup python3 -m http.server 5500 > frontend.log 2>&1 &
echo "Servers started"
