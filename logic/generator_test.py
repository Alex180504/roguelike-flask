from logic.game import GameSession, tiles

def test_stair_descent():
    # Initialize game session
    game = GameSession(user_id=1, name="TestPlayer", width=50, height=50)
    
    # Get player starting position
    px, py = game.player_position
    
    # Place stairs next to player
    stair_pos = (px + 1, py)  # Place stairs one tile to the right
    game.game_map[stair_pos[0]][stair_pos[1]] = tiles.get("stairs_down").to_dict()
    
    # Calculate required XP (75% of total dungeon XP)
    required_xp = game.total_dungeon_xp * 0.75
    
    # Grant player enough XP to descend
    game.xp = required_xp + game.initial_xp
    
    # Verify player can descend
    assert game.can_descend() == True, "Player should be able to descend"
    
    # Test descent by simulating '>' key press
    result = game.handle_key('>')
    
    # Verify descent occurred
    assert game.dungeon_level == 2, "Player should be on level 2"
    
    print("Test passed: Player successfully descended stairs")
    print(f"Initial XP needed: {required_xp}")
    print(f"Current dungeon level: {game.dungeon_level}")

# Run the test
if __name__ == "__main__":
    test_stair_descent()