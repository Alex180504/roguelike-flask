from typing import Dict, List, Tuple
from logic.dungeonGenerator import dungeonGenerator, FLOOR, WALL, DOOR, CORRIDOR, EMPTY
from logic.tiles import tiles, init_tiles

class GameSession:
    def __init__(self, user_id: int, width: int = 800, height: int = 800):
        self.user_id = user_id
        
        # Create dungeon with larger rooms
        init_tiles()
        tile_mapping = {
            FLOOR: tiles.get("tile_floor").__dict__,
            WALL: tiles.get("tile_wall").__dict__,
            DOOR: tiles.get("tile_door_closed").__dict__,
            CORRIDOR: tiles.get("tile_floor").__dict__,
            EMPTY: {"char": " ", "color": "black", "is_walkable": False}
        }

        generator = dungeonGenerator(height, width)
        
        # Parameters for large rooms:
        # - minRoomSize: 8 (minimum room dimension)
        # - maxRoomSize: 15 (maximum room dimension) 
        # - roomStep: 1 (allow all sizes)
        # - margin: 0 (allow rooms to be adjacent)
        # - attempts: 1000 (more attempts to place rooms)

        generator.placeRoom(startX=1, startY=1, roomWidth=50, roomHeight=50, ignoreOverlap = False)
        
        #generator.placeRandomRooms(8, 40, roomStep=1, margin=0, attempts=1000)
        
        # Generate corridors between rooms
        #generator.generateCorridors('f')  # Use 'f' mode for longer straight corridors
        
        # Connect rooms with doors
        #generator.connectAllRooms(extraDoorChance=25)  # 25% chance for extra doors
        
        # Add walls around open areas
        generator.placeWalls()
        
        # Remove some dead ends
        #generator.pruneDeadends(2)
        
        # Convert tiles to game map format
        self.game_map = []
        for y in range(height):
            row = []
            for x in range(width):
                tile = generator.grid[x][y]
                row.append(tile_mapping.get(tile, {"char": " ", "color": "black", "is_walkable": False}))
            self.game_map.append(row)

        # Rest of initialization remains same as before
        first_room = generator.rooms[0]
        self.player_position = [first_room.y + 1, first_room.x + 1]
        self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow"}
        
        self.hp = 20
        self.max_hp = 20
        self.stamina = 10
        self.max_stamina = 10
        self.xp = 0
        self.level = 1
        self.dungeon_level = 1

        self.event_log = []
        self.enemy = {
            "name": "None",
            "hp": 0,
            "max_hp": 0,
            "stamina": 0, 
            "max_stamina": 0
        }

    def handle_key(self, key: str) -> dict:
        """Process a keypress and return updated game state"""
        
        # Clear previous event log
        self.event_log = []
        
        if key in ['up', 'down', 'left', 'right']:
            # Handle movement
            if self.move(key):
                self.event_log.append([
                    {"text": "Player ", "color": "#ffffff"},
                    {"text": "moved ", "color": "#ffff00"}, 
                    {"text": key, "color": "#00ff00"}
                ])
                
        # Add other key handlers here (combat etc)
                
        return self.get_state()

    def get_state(self) -> dict:
        """Return complete game state"""
        return {
            "event_log": self.event_log,
            "inventory": "Inventory items", 
            "enemy_name": self.enemy["name"],
            "enemy_hp": self.enemy["hp"],
            "enemy_max_hp": self.enemy["max_hp"],
            "enemy_stamina": self.enemy["stamina"],
            "enemy_max_stamina": self.enemy["max_stamina"],
            "player_hp": self.hp,
            "player_max_hp": self.max_hp,
            "player_stamina": self.stamina, 
            "player_max_stamina": self.max_stamina,
            "xp": self.xp,
            "xp_to_next_level": 100,
            "character_level": self.level,
            "dungeon_level": self.dungeon_level
        }
        
    def move(self, direction: str) -> bool:
        new_position = self.player_position.copy()
        if direction == 'up':
            new_position[0] -= 1
        elif direction == 'down':
            new_position[0] += 1
        elif direction == 'left':
            new_position[1] -= 1
        elif direction == 'right':
            new_position[1] += 1

        # Check if movement is valid
        if (0 <= new_position[0] < len(self.game_map) and 0 <= new_position[1] < len(self.game_map[0]) and self.game_map[new_position[0]][new_position[1]]['is_walkable'] != False):
            # Update map
            self.game_map[self.player_position[0]][self.player_position[1]] = {"char": ".", "color": "white", "is_walkable": True}
            self.player_position = new_position
            self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow", "is_walkable": True}
            return True
        return False

    def get_visible_map(self, width: int, height: int) -> List[List[Dict]]:
        half_width = width // 2
        half_height = height // 2
        visible_map = []

        for y in range(self.player_position[0] - half_height, 
                      self.player_position[0] + half_height + 1):
            row = []
            for x in range(self.player_position[1] - half_width,
                         self.player_position[1] + half_width + 1):
                if 0 <= y < len(self.game_map) and 0 <= x < len(self.game_map[0]):
                    row.append(self.game_map[y][x])
                else:
                    row.append({"char": " ", "color": "black"})
            visible_map.append(row)
        return visible_map