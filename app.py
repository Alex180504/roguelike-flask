from flask import Flask, render_template, redirect, url_for, request, session, g, flash, abort, make_response, jsonify
from flask_socketio import SocketIO, emit
import sqlite3
import bcrypt
import re
from datetime import timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key'
db_location = 'var/sqlite3.db'
socketio = SocketIO(app)

# Hardcoded map with colors
game_map = [
    [{"char": "#", "color": "white"} for _ in range(20)],
    [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(17)] + [{"char": "@", "color": "yellow"}] + [{"char": "#", "color": "white"}],
    [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
    [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
    [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
    [{"char": "#", "color": "white"} for _ in range(20)]
]

player_position = [1, 18]  # Initial position of the player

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
        with app.open_resource('db/schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

@app.errorhandler(400)
def bad_request(error):
    return render_template('error.html', error=error), 400

@app.before_request
def require_login():
    allowed_routes = ['login', 'register', 'static']
    if request.endpoint not in allowed_routes and 'user_id' not in session:
        if request.cookies.get('remember_me') == 'true':
            session.permanent = True
            app.permanent_session_lifetime = timedelta(days=7)
        else:
            return redirect(url_for('login'))

def is_valid_email(email):
    email_regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(email_regex, email) is not None

@app.route("/")
def root():
    # if 'user_id' in session:
    #     return redirect(url_for('play'))
    return "Welcome to the game!"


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

            response = make_response(redirect(url_for('root')))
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
    return render_template("login.html") #The connection should be upgraded to socketio only when opening /play/ route, and reverted to http when user leaves the /play/route

@app.route("/register/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        if not username or not email or not password:
            #flash("All fields are required.", "error")
            #return redirect(url_for('register'))
            abort(400, description="Bad request")

        if not is_valid_email(email):
            #flash("Invalid email address.", "error")
            #return redirect(url_for('register'))
            abort(400, description="Bad request")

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
    return render_template("play.html")

@socketio.on('connect', namespace='/play')
def handle_connect():
    emit('response', {'message': 'Connected to WebSocket'})

@socketio.on('disconnect', namespace='/play')
def handle_disconnect():
    print('Client disconnected')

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

@socketio.on('move', namespace='/play')
def handle_move(data):
    global player_position
    direction = data.get('direction')
    width = data.get('width')
    height = data.get('height')
    new_position = player_position.copy()

    if direction == 'up':
        new_position[0] -= 1
    elif direction == 'down':
        new_position[0] += 1
    elif direction == 'left':
        new_position[1] -= 1
    elif direction == 'right':
        new_position[1] += 1

    # Check if the new position is within bounds and not a wall
    if (0 <= new_position[0] < len(game_map) and
        0 <= new_position[1] < len(game_map[0]) and
        game_map[new_position[0]][new_position[1]]['char'] != '#'):
        # Update the map
        game_map[player_position[0]][player_position[1]]['char'] = '.'
        game_map[player_position[0]][player_position[1]]['color'] = 'white'
        player_position = new_position
        game_map[player_position[0]][player_position[1]]['char'] = '@'
        game_map[player_position[0]][player_position[1]]['color'] = 'yellow'

    # Convert width and height from pixels to character dimensions
    char_width = width // 10  # Assuming each character is 10px wide
    char_height = height // 20  # Assuming each character is 20px tall
    visible_map = get_visible_map(player_position, char_width, char_height)

    emit('update', {
        "game_display": visible_map,
        "event_log": "Player moved " + direction,
        "inventory": "Inventory items",
        "enemy_name": "Goblin",
        "enemy_hp": 10,
        "enemy_max_hp": 10,
        "enemy_stamina": 5,
        "enemy_max_stamina": 5,
        "player_hp": 20,
        "player_max_hp": 20,
        "player_stamina": 10,
        "player_max_stamina": 10,
        "xp": 0,
        "xp_to_next_level": 100,
        "character_level": 1,
        "dungeon_level": 1
    })

def get_visible_map(center, width, height):
    half_width = width // 2
    half_height = height // 2
    visible_map = []

    for y in range(center[0] - half_height, center[0] + half_height + 1):
        row = []
        for x in range(center[1] - half_width, center[1] + half_width + 1):
            if 0 <= y < len(game_map) and 0 <= x < len(game_map[0]):
                row.append(game_map[y][x])
            else:
                row.append({"char": " ", "color": "black"})
        visible_map.append(row)

    return visible_map

if __name__ == "__main__":
    #init_db()   # TESTING ONLY
    app.run(host='0.0.0.0', debug=True)