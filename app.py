from flask import *
import sqlite3
import bcrypt

app = Flask(__name__)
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

def init_db():
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

@app.route("/")
def root():
    return redirect(url_for('login'))

@app.route("/login/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Handle login logic here
        pass
    return render_template("login.html")

@app.route("/register/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        # Handle registration logic here
        pass
    return render_template("register.html")

@app.route("/newgame/")
def newgame():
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