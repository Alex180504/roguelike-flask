#!/bin/bash

# Install Python and required packages if not present
if ! command -v python3.12 &> /dev/null; then
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt-get update
    sudo apt-get install -y python3.12 python3.12-venv python3.12-distutils
fi

# Create and activate virtual environment with explicit Python version
/usr/bin/python3.12 -m venv venv --clear
source venv/bin/activate

# Verify Python version
python --version

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || {
    echo "Failed to install requirements"
    exit 1
}

# Create required directories with proper permissions
sudo mkdir -p var
sudo chown -R $USER:$USER var
sudo chmod 755 var

# Initialize database
python init_db.py || {
    echo "Failed to initialize database"
    exit 1
}

# Start Flask development server in background using venv Python
sudo -E venv/bin/python -m flask run --host=0.0.0.0 --port=80 --with-threads > flask.log 2>&1 &

# Store PID for later management
echo $! > flask.pid