from flask import Flask, render_template, redirect, url_for, request, session, g, flash, abort, make_response, jsonify
from flask_socketio import SocketIO, emit
import sqlite3
import bcrypt
import re
from datetime import timedelta
from logic.generator import Generator
from logic.game import GameSession


app = Flask(__name__)
app.secret_key = 'your_secret_key'
db_location = 'var/sqlite3.db'
socketio = SocketIO(app)

# Hardcoded map with colors
# game_map = [
#     [{"char": "#", "color": "white"} for _ in range(20)],
#     [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(17)] + [{"char": "@", "color": "yellow"}] + [{"char": "#", "color": "white"}],
#     [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
#     [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
#     [{"char": "#", "color": "white"}] + [{"char": ".", "color": "white"} for _ in range(18)] + [{"char": "#", "color": "white"}],
#     [{"char": "#", "color": "white"} for _ in range(20)]
# ]
# Store active game sessions
active_sessions: dict[int, GameSession] = {}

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
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    # Create new game session
    game_session = GameSession(user_id)
    active_sessions[user_id] = game_session
    
    # Pass initial state to template
    return render_template("play.html",
        enemy_name="None",
        enemy_hp=0,
        enemy_max_hp=0,
        enemy_stamina=0,
        enemy_max_stamina=0,
        player_hp=game_session.hp,
        player_max_hp=game_session.max_hp,
        player_stamina=game_session.stamina,
        player_max_stamina=game_session.max_stamina,
        xp=game_session.xp,
        xp_to_next_level=100,
        character_level=game_session.level,
        dungeon_level=game_session.dungeon_level
    )

@socketio.on('connect', namespace='/play')
def handle_connect():
    if 'user_id' not in session:
        return False
    emit('response', {'message': 'Connected to game'})
    # Send initial game state
    user_id = session['user_id']
    if user_id in active_sessions:
        game_session = active_sessions[user_id]
        emit('update', {
            "game_display": game_session.get_visible_map(80, 24), # Default size
            "event_log": "Game started",
            "inventory": "Empty",
            "enemy_name": "None",
            "enemy_hp": 0,
            "enemy_max_hp": 0,
            "enemy_stamina": 0, 
            "enemy_max_stamina": 0,
            "player_hp": game_session.hp,
            "player_max_hp": game_session.max_hp,
            "player_stamina": game_session.stamina,
            "player_max_stamina": game_session.max_stamina,
            "xp": game_session.xp,
            "xp_to_next_level": 100,
            "character_level": game_session.level,
            "dungeon_level": game_session.dungeon_level
        })

@socketio.on('disconnect', namespace='/play')
def handle_disconnect():
    if 'user_id' in session:
        user_id = session['user_id']
        if user_id in active_sessions:
            del active_sessions[user_id]

@socketio.on('move', namespace='/play')
def handle_move(data):
    if 'user_id' not in session:
        return
    
    user_id = session['user_id']
    if user_id not in active_sessions:
        return
        
    game_session = active_sessions[user_id]
    direction = data.get('direction')
    width = data.get('width') // 10  # Convert pixels to characters
    height = data.get('height') // 20
    
    if game_session.move(direction):
        visible_map = game_session.get_visible_map(width, height)
        emit('update', {
            "game_display": visible_map,
            "event_log": "Player moved " + direction,
            "inventory": "Inventory items",
            "enemy_name": "None",
            "enemy_hp": 0,
            "enemy_max_hp": 0,
            "enemy_stamina": 0,
            "enemy_max_stamina": 0,
            "player_hp": game_session.hp,
            "player_max_hp": game_session.max_hp,
            "player_stamina": game_session.stamina,
            "player_max_stamina": game_session.max_stamina,
            "xp": game_session.xp,
            "xp_to_next_level": 100,
            "character_level": game_session.level,
            "dungeon_level": game_session.dungeon_level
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