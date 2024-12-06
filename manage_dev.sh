#!/bin/bash

function start() {
    if [ -f flask.pid ]; then
        echo "Server already running"
        return
    fi

    # Add user to sudo group if needed 
    if ! groups | grep -q sudo; then
        sudo usermod -aG sudo $USER
    fi

    # Start SQLite service (ensure directory exists)
    sudo mkdir -p var
    sudo chown -R $USER:$USER var
    sudo chmod 755 var

    # Configure and start nginx
    sudo cp nginx_dev.conf /etc/nginx/sites-available/rogue
    sudo ln -sf /etc/nginx/sites-available/rogue /etc/nginx/sites-enabled/default
    sudo nginx -t && sudo systemctl restart nginx

    # Start Flask server
    ./deploy_dev.sh
    echo "Server started"
}

function stop() {
    if [ -f flask.pid ]; then
        sudo kill $(cat flask.pid)
        rm flask.pid
    fi

    # Stop nginx
    sudo systemctl stop nginx

    echo "Server stopped"
}

function restart() {
    stop
    sleep 2
    start
}

case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    *)
        echo "Usage: $0 {start|stop|restart}"
        exit 1
esac