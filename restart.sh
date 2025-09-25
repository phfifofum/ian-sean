#!/bin/bash

echo "🔥 Killing all processes on ports 8000 and 3000..."

# Kill everything on port 8000
for pid in $(lsof -ti:8000 2>/dev/null); do
    echo "Killing PID $pid on port 8000"
    kill -9 $pid 2>/dev/null
done

# Kill everything on port 3000
for pid in $(lsof -ti:3000 2>/dev/null); do
    echo "Killing PID $pid on port 3000"
    kill -9 $pid 2>/dev/null
done

# Kill any remaining Python/Node processes from our project
pkill -f "python src/main.py" 2>/dev/null
pkill -f "npm run dev" 2>/dev/null
pkill -f "concurrently" 2>/dev/null

echo "⏳ Waiting 5 seconds for ports to clear..."
sleep 5

echo "🚀 Starting services..."
source .venv/bin/activate && python src/main.py &
npm run frontend &

echo "✅ Services started!"