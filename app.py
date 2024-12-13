from flask import Flask, render_template, redirect, url_for, request, session, g, flash, abort, make_response, jsonify
from flask_socketio import SocketIO, emit
import sqlite3
import bcrypt
import re
from datetime import timedelta, datetime
from time import time
from logic.game import GameSession
import json
from flask_cors import CORS
import logging
from logging.handlers import RotatingFileHandler
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'
db_location = 'var/sqlite3.db'
socketio = SocketIO(app)

# Configure CORS for the game page websocket connection
CORS(app)
socketio = SocketIO(app, cors_allowed_origins=[
    "https://roguelike.crabdance.com",
    "http://localhost:5000",
    "http://127.0.0.1:5000"
])

# Set up logging
def setup_logging():
    log_dir = 'var/logs'
    os.makedirs(log_dir, exist_ok=True)
    
    # Create handlers
    file_handler = RotatingFileHandler(
        f'{log_dir}/app.log',
        maxBytes=100000,
        backupCount=10
    )
    console_handler = logging.StreamHandler()
    
    # Set format
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Configure Flask logger
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.INFO)
    
    # Configure werkzeug logger
    logging.getLogger('werkzeug').addHandler(file_handler)

setup_logging()

active_sessions: dict[int, GameSession] = {}    # Active game sessions

def get_db():
    db = getattr(g, 'db', None)
    if db is None:
        db = g.db = sqlite3.connect(db_location)
        db.execute("PRAGMA foreign_keys = ON")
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
    public_paths = [
        '/login/',
        '/register/',
        '/static/'
    ]
    
    # Check if current path is public
    if any(request.path.startswith(path) for path in public_paths):
        return
        
    # Enforce authentication for all other paths
    if 'user_id' not in session:
        # Handle cookie
        if request.cookies.get('remember_me') == 'true':
            session.permanent = True 
            app.permanent_session_lifetime = timedelta(days=7)
        else:
            #flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        
def is_valid_email(email):
    email_regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(email_regex, email) is not None

@app.route("/")
def root():
    return redirect(url_for('newgame'))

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
        # Compare password hashes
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
    return render_template("login.html")

@app.route("/register/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        # Additional server-side validation for required fields
        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for('register'))
            #abort(400, description="Bad request")
        if not is_valid_email(email):
            flash("Invalid email address.", "error")
            return redirect(url_for('register'))
            #abort(400, description="Bad request")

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

@app.route("/newgame/", methods=["GET", "POST"])
def newgame():
        
    if request.method == "POST":
        character_name = request.form.get('character_name', 'Player')
        # TODO: Implement game difficulty levels
        #difficulty = request.form.get('difficulty', 'medium')
        
        # Store character name in session
        session['character_name'] = character_name
        # session['difficulty'] = difficulty
        
        return redirect(url_for('play'))
        
    return render_template("newgame.html")

@app.route("/savedgames/", methods=["GET", "POST"])
def savedgames():
    if request.method == "POST":
        action = request.form.get('action')
        saved_game_id = request.form.get('saved_game_id')
        
        if not saved_game_id:
            flash("Invalid request", "error")
            return redirect(url_for('savedgames'))
            
        db = get_db()
        cursor = db.cursor()
        
        if action == "delete":  # Delete saved game
            cursor.execute("""
                DELETE FROM Saved_game 
                WHERE saved_game_id = ? AND user_id = ?
            """, (saved_game_id, session['user_id']))
            db.commit()
            flash("Game deleted successfully", "success")
            
        elif action == "load":  # Load saved game
            cursor.execute("""
                SELECT game_session 
                FROM Saved_game 
                WHERE saved_game_id = ? AND user_id = ?
            """, (saved_game_id, session['user_id']))
            saved_game = cursor.fetchone()
            
            if saved_game:
                session['load_game_id'] = saved_game_id
                return redirect(url_for('play'))
            else:
                flash("Save game not found", "error")
                
        return redirect(url_for('savedgames'))
        
    # Fetch save data
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT saved_game_id, datetime(date_saved) as date_saved, 
               character_name, score 
        FROM Saved_game 
        WHERE user_id = ? 
        ORDER BY date_saved DESC
    """, (session['user_id'],))
    
    saved_games = [{
        'saved_game_id': row[0],
        'date_saved': row[1].replace('T', ' '),  # Format datetime
        'character_name': row[2],
        'score': row[3]
    } for row in cursor.fetchall()]
    
    return render_template("savedgames.html", saved_games=saved_games)

@app.route("/playerlog/", methods=["GET", "DELETE"])
def playerlog():
    db = get_db()
    cursor = db.cursor()
    
    # Define allowed sort columns and validate input (SQL injection prevention)
    allowed_columns = {
        'character_name': 'character_name',
        'score': 'score',
        'levels_cleared': 'levels_cleared', 
        'enemies_killed': 'enemies_killed',
        'treasures_found': 'treasures_found',
        'duration': 'duration',
        'date_finished': 'date_finished'
    }
    
    # Get and validate sort parameters
    sort_by = request.args.get('sort', 'date_finished')
    if sort_by not in allowed_columns:
        sort_by = 'date_finished' 
    order = request.args.get('order', 'desc').upper()
    if order not in ['ASC', 'DESC']:
        order = 'DESC'
    
    # Delete log entry
    if request.method == "DELETE":
        game_id = request.get_json().get('game_id')
        if game_id:
            cursor.execute("""
                DELETE FROM Game 
                WHERE game_id = ? AND user_id = ?
            """, (game_id, session['user_id']))
            db.commit()
            return jsonify({'success': True})
    
    # Fetch game records with sorting
    cursor.execute("""
        SELECT game_id, character_name, CAST(duration AS INTEGER) as duration, score, 
               levels_cleared, enemies_killed, treasures_found,
               datetime(date_finished) as date_finished
        FROM Game 
        WHERE user_id = ? 
        ORDER BY {} {}
    """.format(allowed_columns[sort_by], order), (session['user_id'],))
    
    games = cursor.fetchall()
    
    # Convert to list of dicts with duration formatting
    games = [{
        'game_id': g[0],
        'character_name': g[1],
        'duration': '{:02d}:{:02d}:{:02d}'.format(
            int(g[2]) // 3600,           # hours
            (int(g[2]) % 3600) // 60,    # minutes
            int(g[2]) % 60               # seconds
        ),
        'score': g[3],
        'levels_cleared': g[4], 
        'enemies_killed': g[5],
        'treasures_found': g[6],
        'date_finished': g[7].replace('T', ' ')
    } for g in games]

    return render_template("playerlog.html", games=games, current_sort=sort_by, current_order=order)

@app.route("/leaderboard/")
def leaderboard():        
    db = get_db()
    cursor = db.cursor()
    
    # Get current day and month start
    cursor.execute("SELECT date('now', 'start of day')")
    day_start = cursor.fetchone()[0]
    cursor.execute("SELECT date('now', 'start of month')")
    month_start = cursor.fetchone()[0]
    
    # Get top 100 scores for each timeframe
    leaderboards = {}
    
    # Daily leaderboard
    cursor.execute("""
        SELECT g.game_id, u.username, g.character_name, g.score, 
               g.levels_cleared, g.enemies_killed, g.treasures_found,
               datetime(g.date_finished) as date_finished
        FROM Game g
        JOIN User u ON g.user_id = u.user_id
        WHERE date(g.date_finished) >= ?
        AND u.is_tester = 0
        ORDER BY g.score DESC
        LIMIT 100
    """, (day_start,))
    leaderboards['daily'] = cursor.fetchall()
    
    # Monthly leaderboard
    cursor.execute("""
        SELECT g.game_id, u.username, g.character_name, g.score, 
               g.levels_cleared, g.enemies_killed, g.treasures_found,
               datetime(g.date_finished) as date_finished
        FROM Game g
        JOIN User u ON g.user_id = u.user_id
        WHERE date(g.date_finished) >= ?
        AND u.is_tester = 0
        ORDER BY g.score DESC
        LIMIT 100
    """, (month_start,))
    leaderboards['monthly'] = cursor.fetchall()
    
    # All-time leaderboard
    cursor.execute("""
        SELECT g.game_id, u.username, g.character_name, g.score, 
               g.levels_cleared, g.enemies_killed, g.treasures_found,
               datetime(g.date_finished) as date_finished
        FROM Game g
        JOIN User u ON g.user_id = u.user_id
        WHERE u.is_tester = 0
        ORDER BY g.score DESC
        LIMIT 100
    """)
    leaderboards['all_time'] = cursor.fetchall()
    
    # Convert results to list of dicts
    for timeframe in leaderboards:
        leaderboards[timeframe] = [{
            'rank': idx + 1,
            'username': g[1],
            'character_name': g[2],
            'score': g[3],
            'levels_cleared': g[4],
            'enemies_killed': g[5],
            'treasures_found': g[6],
            'date_finished': g[7].replace('T', ' ')
        } for idx, g in enumerate(leaderboards[timeframe])]
    
    return render_template("leaderboard.html", leaderboards=leaderboards)

@app.route("/account/", methods=["GET", "POST"])
def account():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT is_tester FROM User WHERE user_id = ?", (session['user_id'],))
    is_tester = cursor.fetchone()[0]
    
    if request.method == "POST":
        action = request.form.get('action')
        # Change password
        if action == 'change_password':
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            
            db = get_db()
            cursor = db.cursor()
            # Verify current password
            cursor.execute("SELECT password_hash FROM User WHERE user_id = ?", (session['user_id'],))
            stored_hash = cursor.fetchone()[0]
            
            if bcrypt.checkpw(current_password.encode('utf-8'), stored_hash.encode('utf-8')):
                # Update password
                new_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute("UPDATE User SET password_hash = ? WHERE user_id = ?", 
                             (new_hash.decode('utf-8'), session['user_id']))
                db.commit()
                flash("Password updated successfully", "success")
            else:
                flash("Current password is incorrect", "error")

        # Set tester status
        elif action == 'set_tester':
            db = get_db()
            cursor = db.cursor()
            cursor.execute("UPDATE User SET is_tester = 1 WHERE user_id = ?", (session['user_id'],))
            db.commit()
            return redirect(url_for('account'))
        
        # Delete account
        elif action == 'delete_account':
            db = get_db()
            cursor = db.cursor()
            cursor.execute("DELETE FROM User WHERE user_id = ?", (session['user_id'],))
            db.commit()
            session.clear()
            return redirect(url_for('login'))
            
    return render_template("account.html", is_tester=is_tester)

@app.route("/tutorial/")
def tutorial():
    return render_template("tutorial.html")

@app.route("/logout/")
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route("/play")
def play():
    return render_template("play.html")

@socketio.on('connect', namespace='/play')
def handle_connect():        
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()

    # Get user's testing status
    cursor.execute("SELECT is_tester FROM User WHERE user_id = ?", (user_id,))
    is_tester = cursor.fetchone()[0]

    # Case 1: load specific saved game if load_game_id is specified
    if 'load_game_id' in session and 'character_name' not in session:
        print("Loading specific save game, game_id:", session.get('load_game_id'))
        cursor.execute("""
            SELECT game_session 
            FROM Saved_game 
            WHERE saved_game_id = ? AND user_id = ?
        """, (session['load_game_id'], user_id))
        saved_game = cursor.fetchone()
        
        if saved_game:
            try:
                game_data = json.loads(saved_game[0])
                game_session = GameSession.from_json(game_data)
                active_sessions[user_id] = game_session
                session.pop('load_game_id', None)
                emit('init_complete')
                return
            except Exception as e:
                print(f"Error loading saved game: {e}")
                session.pop('load_game_id', None)
    
    # Case 2: create a new game if no load_game_id and the character_name is specified by the newgame page
    if 'character_name' in session:
        print("Creating new game")
        character_name = session.pop('character_name')
        cursor.execute("""
            INSERT INTO Saved_game 
            (user_id, date_saved, character_name, score, game_session)
            VALUES (?, datetime('now'), ?, 0, '{}')
        """, (user_id, character_name))
        db.commit()
        game_id = cursor.lastrowid
        game_session = GameSession(user_id, game_id=game_id, name=character_name)
        game_session.is_tester = is_tester
        active_sessions[user_id] = game_session
        save_game_session(game_session, is_autosave=True)
        emit('init_complete')
        return

    # Case 3: load last (auto)save if no load_game_id and no character_name
    print("Loading latest autosave")
    cursor.execute("""
        SELECT game_session 
        FROM Saved_game 
        WHERE user_id = ? 
        ORDER BY date_saved DESC 
        LIMIT 1""", (user_id,))
    saved_game = cursor.fetchone()
    if saved_game:
        try:
            game_data = json.loads(saved_game[0])
            game_session = GameSession.from_json(game_data)
            active_sessions[user_id] = game_session
            emit('init_complete')
            return
        except Exception as e:
            print(f"Error loading autosave: {e}")
            flash("Error loading autosave", "error")
        return redirect(url_for('newgame'))

# Handle game initialization and initial update to display the game
@socketio.on('init', namespace='/play')
def handle_init(data):
    user_id = session['user_id']
    if user_id in active_sessions:
        game_session = active_sessions[user_id]
        width = data.get('width')
        height = data.get('height')
        
        state = game_session.get_state()
        state["game_display"] = game_session.get_visible_map(width, height)
        emit('update', state)

def calculate_initial_dimensions():
    return {'width': 80, 'height': 24}  # Default terminal size

# Autosave on disconnect
@socketio.on('disconnect', namespace='/play')
def handle_disconnect():
    if 'user_id' in session:
        user_id = session['user_id']
        if user_id in active_sessions:
            game_session = active_sessions[user_id]
            try:
                save_game_session(game_session, is_autosave=True)
                session.pop('load_game_id', None)
                session.pop('character_name', None)
            except Exception as e:
                print(f"Autosave failed: {e}")
            finally:
                del active_sessions[user_id]

# Save game on manual save
@app.route("/save", methods=["POST"])
def save_game():
    try:
        data = request.get_json()
        client_timestamp = data.get('timestamp')
        game_session = active_sessions.get(session['user_id'])
        
        if game_session:
            save_game_session(game_session, is_autosave=True, timestamp=client_timestamp)
            return jsonify({'success': True}), 200
        else:
            return jsonify({'error': 'No active game session'}), 400
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Save game session to database
def save_game_session(game_session, is_autosave=True, timestamp=None):
    db = get_db()
    cursor = db.cursor()
    
    # Convert game session to JSON
    game_data = json.dumps(game_session.to_json())

    # Use client timestamp if provided, else use server time
    date_saved = timestamp if timestamp else datetime.utcnow().isoformat()

    # Check for existing save
    cursor.execute("""
        SELECT saved_game_id 
        FROM Saved_game 
        WHERE user_id = ? AND saved_game_id = ?
        ORDER BY date_saved DESC 
        LIMIT 1""", (game_session.user_id, game_session.game_id))
    existing_save = cursor.fetchone()

    if existing_save:
        # Update existing save
        cursor.execute("""
            UPDATE Saved_game 
            SET date_saved = ?, 
                character_name = ?, 
                score = ?, 
                game_session = ?
            WHERE saved_game_id = ?
        """, (date_saved, game_session.player_name, 
              game_session.score, game_data, existing_save[0]))
    else:
        # Create new save
        cursor.execute("""
            INSERT INTO Saved_game 
            (user_id, date_saved, character_name, score, game_session)
            VALUES (?, ?, ?, ?, ?)
        """, (game_session.user_id, date_saved, 
              game_session.player_name, game_session.score, game_data))
    
    db.commit()
    session.pop('load_game_id', None)
    session.pop('character_name', None)

# Handle player input (new turn)
@socketio.on('input', namespace='/play')
def handle_input(data):
    user_id = session['user_id']
    if user_id not in active_sessions:
        return
        
    game_session = active_sessions[user_id]
    key = data.get('action')
    width = data.get('width')
    height = data.get('height')

    # Process input and get game state
    state = game_session.handle_key(key)

    state["game_display"] = game_session.get_visible_map(width, height)
    
    # Check for player death after processing turn
    if state.get("player_hp", 1) <= 0:
        handle_player_death(game_session)
        return
    
    emit('update', state)

# Handle game conclusion, save to player log and delete save
# TODO: refactor game_session.start_time to repreresent client-side timestamp instead of server time
def conclude_game(game_session, reason="finished"):
    db = get_db()
    cursor = db.cursor()

    # Record final game stats
    cursor.execute("""
        INSERT INTO Game 
        (user_id, character_name, duration, score, levels_cleared, 
         enemies_killed, treasures_found, date_finished)
        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
    """, (
        game_session.user_id,
        game_session.player_name,
        int(time() - game_session.start_time),
        game_session.score,
        game_session.levels_cleared,
        game_session.enemies_killed,
        game_session.items_found
    ))

    # Delete the save game
    cursor.execute("""
        DELETE FROM Saved_game
        WHERE user_id = ? AND saved_game_id = ?
    """, (game_session.user_id, game_session.game_id))

    db.commit()

    # Remove from active sessions
    if game_session.user_id in active_sessions:
        del active_sessions[game_session.user_id]

    return {
        "conclusion": reason,
        "stats": {
            "score": game_session.score,
            "levels": game_session.levels_cleared,
            "enemies": game_session.enemies_killed,
            "items": game_session.items_found,
            "time": int(time() - game_session.start_time)
        }
    }

# Handle manual game finish ("finish game" button)
@app.route("/finish", methods=["POST"])
def finish_game():
    user_id = session['user_id']
    if user_id not in active_sessions:
        return jsonify({'error': 'No active game'}), 400

    game_session = active_sessions[user_id]
    result = conclude_game(game_session, "finished")
    return jsonify(result)

def handle_player_death(game_session):
    """Handle player death"""
    result = conclude_game(game_session, "died")
    emit('game_over', result)

if __name__ == "__main__":
    #init_db()   # TESTING ONLY
    app.run(host='0.0.0.0', debug=False)