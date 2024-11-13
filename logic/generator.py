# logic/generator.py
import random
from typing import List, Tuple, Set
from logic.tiles import tiles, tile_ids

class Generator:
    def __init__(self, width: int, height: int, room_tries: int, corridor_density: float):
        self.width = width
        self.height = height
        self.room_tries = room_tries
        # Initialize with walls
        self.tiles = [[tile_ids['wall'] for _ in range(width)] for _ in range(height)]
        self.rooms = []
        # Track cells visited during maze generation
        self.visited: Set[Tuple[int, int]] = set()
        
    def generate(self) -> List[List[int]]:
        # First generate perfect maze everywhere
        self._generate_maze(1, 1)
        
        # Then place rooms, destroying maze corridors
        self._place_rooms()
        
        # Finally add doors
        self._place_doors()
        return self.tiles

    def _generate_maze(self, x: int, y: int):
        self.visited.add((x, y))
        self.tiles[y][x] = tile_ids['floor']
        
        # Define possible directions to move (x, y)
        directions = [(0, -2), (2, 0), (0, 2), (-2, 0)]
        random.shuffle(directions)
        
        for dx, dy in directions:
            new_x, new_y = x + dx, y + dy
            if (0 < new_x < self.width-1 and 
                0 < new_y < self.height-1 and 
                (new_x, new_y) not in self.visited):
                # Carve passage by making middle cell a floor
                self.tiles[y + dy//2][x + dx//2] = tile_ids['floor']
                self._generate_maze(new_x, new_y)

    def _place_rooms(self):
        for _ in range(self.room_tries):
            room_width = random.randint(4, 10) | 1  # Make odd
            room_height = random.randint(4, 10) | 1
            x = random.randint(1, self.width - room_width - 1) 
            y = random.randint(1, self.height - room_height - 1)

            # Place room
            self.rooms.append((x, y, room_width, room_height))
            for room_y in range(y, y + room_height):
                for room_x in range(x, x + room_width):
                    self.tiles[room_y][room_x] = tile_ids['floor']

    def _place_doors(self):
        for y in range(1, self.height - 1):
            for x in range(1, self.width - 1):
                if self.tiles[y][x] == tile_ids['floor']:
                    # Check for door placement conditions
                    if ((self.tiles[y-1][x] == tile_ids['wall'] and 
                         self.tiles[y+1][x] == tile_ids['wall'] and
                         self.tiles[y][x-1] == tile_ids['floor'] and
                         self.tiles[y][x+1] == tile_ids['floor']) or
                        (self.tiles[y][x-1] == tile_ids['wall'] and
                         self.tiles[y][x+1] == tile_ids['wall'] and
                         self.tiles[y-1][x] == tile_ids['floor'] and
                         self.tiles[y+1][x] == tile_ids['floor'])):
                        if random.random() < 0.2:
                            self.tiles[y][x] = tile_ids['door_closed']

    def to_game_map(self) -> List[List[dict]]:
        """Convert tile IDs to game map format"""
        game_map = []
        for row in self.tiles:
            game_row = []
            for tile_id in row:
                tile = tiles[tile_id]
                game_row.append({
                    "char": tile.char,
                    "color": tile.colour
                })
            game_map.append(game_row)
        return game_map