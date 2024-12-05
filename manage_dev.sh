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
    
    ./deploy_dev.sh
    echo "Server started"
}

function stop() {
    if [ -f flask.pid ]; then
        sudo kill $(cat flask.pid)
        rm flask.pid
        echo "Server stopped"
    else
        echo "No server running"
    fi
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