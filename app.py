from flask import Flask, render_template, redirect, url_for, request, session, g, flash, abort, make_response
import sqlite3
import bcrypt
import re
from datetime import timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key'
db_location = 'var/sqlite3.db'

def get_db():
    db = getattr(g, 'db', None)
    if db is None:
        db = g.db = sqlite3.connect(db_location)
        g.db = db
    return db

@app.teardown_appcontext
def close_db_connection(exception):
    db = getattr(g, 'db', None)
    if db is not None:
        db.close()

@app.errorhandler(400)
def bad_request(error):
    return render_template('error.html', error=error), 400

def is_strong_password(password):
    if len(password) < 8:
        return False
    if not re.search(r"[A-Z]", password):
        return False
    if not re.search(r"[a-z]", password):
        return False
    if not re.search(r"[0-9]", password):
        return False
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False
    return True

def is_valid_email(email):
    email_regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(email_regex, email) is not None

@app.route("/")
def root():
    # if 'user_id' in session:
    #     return redirect(url_for('play'))
    if request.cookies.get('remember_me') == 'true':
        session.permanent = True
        app.permanent_session_lifetime = timedelta(days=7)
    return redirect(url_for('login'))

@app.route("/login/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        remember_me = 'remember_me' in request.form

        if not username or not password:
            flash("All fields are required.", "error")
            return redirect(url_for('login'))

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT user_id, password_hash FROM User WHERE username = :username", {"username": username})
        user = cursor.fetchone()
        if user and bcrypt.checkpw(password.encode('utf-8'), user[1].encode('utf-8')):
            session['user_id'] = user[0]
            session['username'] = username
            flash("Login successful.", "success")

            response = make_response(redirect(url_for('play')))
            if remember_me:
                session.permanent = True
                app.permanent_session_lifetime = timedelta(days=7)
                response.set_cookie('remember_me', 'true', max_age=7*24*60*60)
            else:
                session.permanent = False
                response.set_cookie('remember_me', 'false', max_age=0)

            return response
        else:
            flash("Invalid username or password", "error")
    return render_template("login.html")

@app.route("/register/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for('register'))

        if not is_valid_email(email):
            flash("Invalid email address.", "error")
            return redirect(url_for('register'))

        if not is_strong_password(password):
            flash("Password must be at least 8 characters long and include an uppercase letter, a lowercase letter, a number, and a special character.", "error")
            return redirect(url_for('register'))

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT user_id FROM User WHERE username = :username", {"username": username})
        if cursor.fetchone():
            flash("Username already exists.", "error")
            return redirect(url_for('register'))

        cursor.execute("SELECT user_id FROM User WHERE email = :email", {"email": email})
        if cursor.fetchone():
            flash("Email already exists.", "error")
            return redirect(url_for('register'))

        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cursor.execute("INSERT INTO User (username, email, password_hash) VALUES (:username, :email, :password_hash)",
                       {"username": username, "email": email, "password_hash": password_hash.decode('utf-8')})
        db.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for('login'))
    return render_template("register.html")

@app.route("/newgame/")
def newgame():
    return "New game"

@app.route("/play/")
def play():
    if 'user_id' not in session:
        return redirect(url_for('login'))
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

@app.route("/logout/")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(host='0.0.0.0', debug=True)