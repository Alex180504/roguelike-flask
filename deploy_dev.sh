#!/bin/bash

# Install Python and required packages
if ! command -v python3 &> /dev/null; then
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt-get update
    sudo apt-get install -y python3 python3-venv python3-distutils
fi

if ! command -v nginx &> /dev/null; then
    sudo apt-get install -y nginx
fi

# Configure nginx
sudo cp nginx_dev.conf /etc/nginx/sites-available/rogue
sudo ln -sf /etc/nginx/sites-available/rogue /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx

# Create and activate venv
/usr/bin/python3 -m venv venv --clear
source venv/bin/activate

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || {
    echo "Failed to install requirements"
    exit 1
}
# Create DB directory
sudo mkdir -p var
sudo chown -R $USER:$USER var
sudo chmod 755 var

# Init DB
python init_db.py || {
    echo "Failed to initialize database"
    exit 1
}

# Start Flask dev server
sudo -E venv/bin/python -m flask run --host=0.0.0.0 --port=5000 --with-threads > flask.log 2>&1 &

# Store PID
echo $! > flask.pid