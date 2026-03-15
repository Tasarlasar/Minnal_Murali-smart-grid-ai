#!/bin/bash
# AGSE Dashboard Startup Script

echo "========================================"
echo "  AGSE - Autonomous Grid Stability Engine"
echo "========================================"
echo ""
echo "Starting dashboard..."
echo "Dashboard will open at: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the dashboard"
echo "========================================"
echo ""

cd "$(dirname "$0")"
streamlit run dashboard/app.py
