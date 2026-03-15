#!/bin/bash

echo "🚀 Starting AGSE Real-Time Simulation System"
echo "=============================================="
echo ""

# Check if PostgreSQL is running
if ! pg_isready -q; then
    echo "⚠️  PostgreSQL is not running. Starting..."
    brew services start postgresql@15
    sleep 2
fi

echo "✅ PostgreSQL is running"
echo ""

# Start backend in background
echo "🔧 Starting FastAPI backend..."
cd backend
python main.py &
BACKEND_PID=$!
echo "✅ Backend started (PID: $BACKEND_PID)"
cd ..
sleep 3

# Start input dashboard
echo "🎮 Starting Input Dashboard..."
cd frontend/input-dashboard
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi
npm start &
INPUT_PID=$!
echo "✅ Input Dashboard started (PID: $INPUT_PID)"
cd ../..

echo ""
echo "=============================================="
echo "✅ System Started Successfully!"
echo "=============================================="
echo ""
echo "📍 Access Points:"
echo "   Backend API:      http://localhost:8000"
echo "   API Docs:         http://localhost:8000/docs"
echo "   Input Dashboard:  http://localhost:3000"
echo ""
echo "🛑 To stop: Press Ctrl+C or run:"
echo "   kill $BACKEND_PID $INPUT_PID"
echo ""
echo "📖 Documentation: REALTIME_SYSTEM_SETUP.md"
echo ""

# Wait for user interrupt
wait
