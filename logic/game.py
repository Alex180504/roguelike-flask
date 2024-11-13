from logic.generator import Generator
from typing import Dict, List, Tuple

class GameSession:
    def __init__(self, user_id: int, width: int = 50, height: int = 30):
        self.user_id = user_id
        # Generate initial dungeon
        generator = Generator(width=width, height=height, room_tries=20, corridor_density=0.5)
        generator.generate()
        self.game_map = generator.to_game_map()
        
        # Place player in first room
        first_room = generator.rooms[0]
        self.player_position = [first_room[1] + 1, first_room[0] + 1]
        self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow"}
        
        # Player stats
        self.hp = 20
        self.max_hp = 20
        self.stamina = 10
        self.max_stamina = 10
        self.xp = 0
        self.level = 1
        self.dungeon_level = 1
        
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
        if (0 <= new_position[0] < len(self.game_map) and
            0 <= new_position[1] < len(self.game_map[0]) and
            self.game_map[new_position[0]][new_position[1]]['char'] != '#'):
            
            # Update map
            self.game_map[self.player_position[0]][self.player_position[1]] = {"char": ".", "color": "white"}
            self.player_position = new_position
            self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow"}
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