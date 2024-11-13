# generator.py
import random
from typing import List, Tuple
from logic.tiles import tiles, tile_ids

class Generator:
    def __init__(self, width: int, height: int, room_tries: int, corridor_density: float):
        self.width = width
        self.height = height
        self.room_tries = room_tries
        self.corridor_density = corridor_density
        # Initialize with walls
        self.tiles = [[tile_ids['wall'] for _ in range(width)] for _ in range(height)]
        self.rooms = []

    def generate(self) -> List[List[int]]:
        self._place_rooms()
        self._place_corridors()
        self._place_doors()
        return self.tiles

    def _place_rooms(self):
        for _ in range(self.room_tries):
            # Random room size and position
            room_width = random.randint(3, 10)
            room_height = random.randint(3, 10)
            x = random.randint(1, self.width - room_width - 1)
            y = random.randint(1, self.height - room_height - 1)

            # Check if room overlaps
            can_place = True
            for check_y in range(y - 1, y + room_height + 1):
                for check_x in range(x - 1, x + room_width + 1):
                    if self.tiles[check_y][check_x] == tile_ids['floor']:
                        can_place = False
                        break

            if can_place:
                self.rooms.append((x, y, room_width, room_height))
                for room_y in range(y, y + room_height):
                    for room_x in range(x, x + room_width):
                        self.tiles[room_y][room_x] = tile_ids['floor']

    def _place_corridors(self):
        # Connect all rooms
        for i in range(len(self.rooms) - 1):
            start_x = self.rooms[i][0] + self.rooms[i][2] // 2
            start_y = self.rooms[i][1] + self.rooms[i][3] // 2
            end_x = self.rooms[i + 1][0] + self.rooms[i + 1][2] // 2
            end_y = self.rooms[i + 1][1] + self.rooms[i + 1][3] // 2

            # L-shaped corridor
            if random.random() < 0.5:
                self._h_corridor(start_x, end_x, start_y)
                self._v_corridor(start_y, end_y, end_x)
            else:
                self._v_corridor(start_y, end_y, start_x)
                self._h_corridor(start_x, end_x, end_y)

    def _h_corridor(self, x1: int, x2: int, y: int):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            self.tiles[y][x] = tile_ids['floor']

    def _v_corridor(self, y1: int, y2: int, x: int):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            self.tiles[y][x] = tile_ids['floor']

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
                        if random.random() < 0.2:  # 20% chance for door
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