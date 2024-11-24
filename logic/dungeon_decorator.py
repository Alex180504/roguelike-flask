from typing import List, Tuple, Optional, Dict
from random import choice, randint
from logic.dungeonGenerator import dungeonGenerator, FLOOR, CORRIDOR
from logic.tiles import tiles
from logic.entities import Entity

class DungeonDecorator:
    def __init__(self, generator: dungeonGenerator):
        self.generator = generator
        self.floor_tiles: List[Tuple[int, int]] = []
        self.room_tiles: List[Tuple[int, int]] = []
        self._collect_valid_tiles()

    def _collect_valid_tiles(self):
        """Collect valid floor and room tiles for placement"""
        for x in range(self.generator.width):
            for y in range(self.generator.height):
                if self.generator.grid[x][y] == FLOOR:
                    self.room_tiles.append((x, y))
                    self.floor_tiles.append((x, y))
                elif self.generator.grid[x][y] == CORRIDOR:
                    self.floor_tiles.append((x, y))

    def find_player_start(self) -> Tuple[int, int]:
        """Find valid player starting position, preferably in a room"""
        if self.room_tiles:
            return choice(self.room_tiles)
        return choice(self.floor_tiles)

    def place_containers(self, 
                        game_map: List[List[Dict]],
                        num_chests: int = 3,
                        num_barrels: int = 5,
                        min_distance: int = 5) -> List[Tuple[int, int]]:
        """Place treasure chests and barrels with minimum spacing"""
        container_positions = []
        positions_to_try = self.room_tiles.copy()

        def is_valid_position(pos: Tuple[int, int]) -> bool:
            return all(abs(pos[0] - p[0]) + abs(pos[1] - p[1]) >= min_distance 
                      for p in container_positions)

        # Place chests
        for _ in range(num_chests):
            valid_positions = [pos for pos in positions_to_try if is_valid_position(pos)]
            if not valid_positions:
                break
                
            pos = choice(valid_positions)
            container_positions.append(pos)
            
            # Add chest to game map
            chest = tiles.get("chest")
            game_map[pos[1]][pos[0]] = {  # Swap to use [y][x] indexing
                "char": chest.char,
                "color": chest.colour,
                "is_walkable": chest.is_walkable,
                "modules": chest.modules,
                "breakable": {
                    "hits_to_break": chest.breakable.hits_to_break,
                    "current_hits": 0
                } if chest.breakable else None,
                "container": {
                    "capacity": chest.container.capacity,
                    "loot": chest.container.loot
                } if chest.container else None
            }

        # Place barrels
        for _ in range(num_barrels):
            valid_positions = [pos for pos in positions_to_try if is_valid_position(pos)]
            if not valid_positions:
                break
                
            pos = choice(valid_positions)
            container_positions.append(pos)
            
            # Add barrel to game map
            barrel = tiles.get("barrel")
            game_map[pos[1]][pos[0]] = {  # Swap to use [y][x] indexing
                "char": barrel.char,
                "color": barrel.colour,
                "is_walkable": barrel.is_walkable,
                "modules": barrel.modules,
                "breakable": {
                    "hits_to_break": barrel.breakable.hits_to_break,
                    "current_hits": 0
                } if barrel.breakable else None,
                "container": {
                    "capacity": barrel.container.capacity,
                    "loot": barrel.container.loot
                } if barrel.container else None
            }

        return container_positions

    def place_enemies(self, num_enemies: int = 20, min_distance: int = 8, enemy_types: List[str] = ["goblin"], dungeon_level: int = 1) -> List[Entity]:
        enemy_positions = []
        enemies = []
        # Use room_tiles instead of floor_tiles to ensure enemies only spawn in rooms
        positions_to_try = self.room_tiles.copy() 

        def is_valid_position(pos: Tuple[int, int]) -> bool:
            # Check minimum distance from other enemies
            return all(abs(pos[0] - p[0]) + abs(pos[1] - p[1]) >= min_distance 
                      for p in enemy_positions)

        for _ in range(num_enemies):
            valid_positions = [pos for pos in positions_to_try if is_valid_position(pos)]
            if not valid_positions:
                break
                
            pos = choice(valid_positions)
            enemy_positions.append(pos)
            
            # Create enemy entity
            enemy_type = choice(enemy_types)
            enemy = Entity(
                enemy_type,
                "g",  # Character representation 
                "#00ff00",  # Color
                [pos[0], pos[1]],
                ["combat", "inventory"]  # Modules
            )
            
            # Apply level-based stat scaling
            level_boost = (dungeon_level - 1) * 0.2  # 20% boost per level
            
            # Scale enemy stats
            enemy.combat.damage = int(enemy.combat.damage * (1 + level_boost))
            enemy.combat.defense = int(enemy.combat.defense * (1 + level_boost))
            enemy.hp = int(enemy.hp * (1 + level_boost))
            enemy.max_hp = enemy.hp
            
            # Set XP reward (scales with dungeon level)
            enemy.xp_value = 25 * (1 + (dungeon_level - 1) * 0.3)
            
            enemy.construct_nav_graph(self.generator)
            enemies.append(enemy)

        return enemies

    def place_stairs(self) -> Tuple[int, int]:
        """Place stairs down in a random room"""
        if not self.room_tiles:
            return None
        
        stairs_pos = choice(self.room_tiles)
        self.generator.grid[stairs_pos[0]][stairs_pos[1]] = ">"
        return stairs_pos