from flask import Flask
import sqlite3
import bcrypt

app = Flask(__name__)

@app.route("/")
def root():
    return "Welcome page"

@app.route("/login/")
def login():
    return "Login Page"

@app.route("/register/")
def login():
    return "Registration Page"

@app.route("/newgame/")
def login():
    return "New game"

@app.route("/play/")
def play():
    return "Game"

@app.route("/savedgames/")
def savedgames():
    return "Saved games"

@app.route("/achievements/")
def achievements():
    return "Player log"

@app.route("/leaderboard/")
def leaderboard():
    return "Leaderboard"

@app.route("/tutorial/")
def tutorial():
    return "Tutorial"

@app.route("/account/")
def account():
    return "Account management"

if __name__ == "__main__": 
    app.run(host='0.0.0.0', debug=True)