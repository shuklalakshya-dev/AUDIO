@echo off
echo Starting Audio Language Detection Tool...

echo Starting Backend...
start "Backend Server" cmd /k "cd backend && pip install -r requirements.txt && python -m uvicorn main:app --reload --port 8000"

echo Starting Frontend...
start "Frontend Server" cmd /k "cd frontend && npm install && npm run dev"

echo.
echo Servers are starting in separate windows.
echo Please wait for the Backend to finish installing dependencies (PyTorch/SpeechBrain) if this is the first run.
echo.
echo Once started, open: http://localhost:5173
pause
