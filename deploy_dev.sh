#!/bin/bash

# Install Python and required packages if not present
if ! command -v python3.12 &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip python3-venv
fi

# Create and activate virtual environment
python3.12 -m venv venv
source venv/bin/activate

# Upgrade pip and install dependencies
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt || {
    echo "Failed to install requirements"
    exit 1
}

# Create required directories
mkdir -p var

# Initialize database
python3 init_db.py || {
    echo "Failed to initialize database"
    exit 1
}

# Start Flask development server in background 
sudo -E FLASK_APP=app.py FLASK_ENV=development FLASK_DEBUG=1 \
venv/bin/flask run --host=0.0.0.0 --port=80 --with-threads > flask.log 2>&1 &

# Store PID for later management
echo $! > flask.pid