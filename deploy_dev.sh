#!/bin/bash

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create required directories
mkdir -p var

# Initialize database
python init_db.py

# Start Flask development server in background
sudo FLASK_APP=app.py FLASK_ENV=development FLASK_DEBUG=1 \
flask run --host=0.0.0.0 --port=80 --with-threads > flask.log 2>&1 &

# Store PID for later management
echo $! > flask.pid