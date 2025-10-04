#!/bin/bash

# D&D AI Development Servers Startup Script

echo "🎲 Starting D&D AI Game Servers..."
echo ""

# Check if .env file exists in backend
if [ ! -f "backend/.env" ]; then
    echo "⚠️  Warning: backend/.env not found!"
    echo "   Please create backend/.env and add your GEMINI_API_KEY"
    echo "   Run: cp backend/.env.example backend/.env"
    exit 1
fi

# Check if .env.local exists in frontend
if [ ! -f "frontend/.env.local" ]; then
    echo "⚠️  Warning: frontend/.env.local not found!"
    echo "   Creating frontend/.env.local with default values..."
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/.env.local
    echo "NEXT_PUBLIC_WS_URL=ws://localhost:8000" >> frontend/.env.local
    echo "   ✅ Created frontend/.env.local"
fi

# Start backend in background
echo "🔧 Starting Backend (FastAPI)..."
cd backend
source .venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait a bit for backend to start
sleep 2

# Start frontend
echo "🎨 Starting Frontend (Next.js)..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Servers started!"
echo ""
echo "📍 Backend API: http://localhost:8000"
echo "📍 Frontend:    http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all servers"
echo ""

# Handle shutdown
trap "echo ''; echo '🛑 Stopping servers...'; kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM

# Wait for processes
wait
