#!/usr/bin/env bash
set -e

echo "--------------------------------------------------------"
echo "  🚀 Personal Interview Command Center - Startup Script "
echo "--------------------------------------------------------"

# 1. Setup Virtual Environment if not present
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# 2. Activate virtual environment
source venv/Scripts/activate 2>/dev/null || source venv/bin/activate

# 3. Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# 4. Run automated test suite
echo "🧪 Running pytest test suite..."
pytest -v tests/

# 5. Seed database with realistic sample data if DB doesn't exist
if [ ! -f "interview_tracker.db" ]; then
    echo "🌱 Seeding initial sample data..."
    python seed.py
fi

# 6. Launch development server
echo "⚡ Launching Flask development server..."
python run.py
