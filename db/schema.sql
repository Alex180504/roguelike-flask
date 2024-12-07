DROP TABLE IF EXISTS User;
DROP TABLE IF EXISTS Game;
DROP TABLE IF EXISTS Saved_game;
PRAGMA foreign_keys = ON;

-- Create the User table
CREATE TABLE User (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_tester BOOLEAN DEFAULT 0
);

-- Create the Game table
CREATE TABLE Game (
    game_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    character_name TEXT,
    duration TEXT,
    score INTEGER,
    levels_cleared INTEGER,
    enemies_killed INTEGER,
    treasures_found INTEGER,
    date_finished TEXT,
    FOREIGN KEY (user_id) REFERENCES User (user_id) ON DELETE CASCADE
);

-- Create the Saved_game table
CREATE TABLE Saved_game (
    saved_game_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    date_saved TEXT,
    character_name TEXT,
    score INTEGER,
    game_session BLOB,
    FOREIGN KEY (user_id) REFERENCES User (user_id) ON DELETE CASCADE
);

CREATE INDEX idx_score ON Game (score);