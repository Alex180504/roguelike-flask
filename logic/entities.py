from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple
from random import random, choice
from logic.items import Item
from logic.dungeonGenerator import dungeonGenerator, FLOOR, CORRIDOR, DOOR, CAVE
import json
import sys # Debug

# Will be injected from game.py
game_map = None

def set_game_map(map_ref):
    global game_map
    game_map = map_ref

@dataclass 
class MeleeCombatComponent:
    damage: int
    defense: int = 0
    in_combat: bool = False
    combat_target: Optional[Tuple[int, int]] = None
    aggro_range: int = 5  # Default aggro range
    
    def can_attack(self, attacker_pos: List[int], target_pos: List[int]) -> bool:
        """Check if target is in attack range (adjacent horizontally/vertically)"""
        dx = abs(attacker_pos[0] - target_pos[0])
        dy = abs(attacker_pos[1] - target_pos[1])
        return (dx == 1 and dy == 0) or (dx == 0 and dy == 1)
    
    def get_combat_symbol_pos(self, attacker_pos: List[int], target_pos: List[int]) -> Optional[Tuple[int, int]]:
        """Get position to display combat symbol between combatants"""
        if not self.in_combat:
            return None
            
        # Determine placement based on relative positions
        if attacker_pos[0] == target_pos[0]:  # Same row
            x = attacker_pos[0]
            y = (attacker_pos[1] + target_pos[1]) // 2
        else:  # Same column
            x = (attacker_pos[0] + target_pos[0]) // 2
            y = attacker_pos[1]
        return (x, y)
        
    def get_preferred_position(self, my_pos: List[int], target_pos: List[int]) -> Optional[Tuple[int, int]]:
        """Get best position to attack target from"""
        # Try positions in order: up, right, down, left
        directions = [(-1, 0), (0, 1), (1, 0), (0, -1)]
        
        for dx, dy in directions:
            new_x = target_pos[0] + dx
            new_y = target_pos[1] + dy
            
            # Verify position is valid
            if (0 <= new_x < len(game_map) and 
                0 <= new_y < len(game_map[0]) and
                game_map[new_x][new_y].get('is_walkable', False)):
                return (new_x, new_y)
                
        return None

    def to_dict(self) -> Dict:
        return {
            "damage": self.damage,
            "defense": self.defense,
            "in_combat": self.in_combat
        }

    def is_target_in_range(self, my_pos: List[int], target_pos: List[int]) -> bool:
        """Check if target is within aggro range using Manhattan distance"""
        dist = abs(my_pos[0] - target_pos[0]) + abs(my_pos[1] - target_pos[1])
        return dist <= self.aggro_range

@dataclass
class InventoryComponent:
    capacity: int
    possible_drops: Dict[str, float]
    items: List[Optional[Item]] = None

    def __post_init__(self):
        """Initialize items list"""
        print("\n=== Initializing InventoryComponent ===") # Debug
        self.items = []
        self.generate_drops()
        print(f"Generated {len(self.items)} items") # Debug
        
    def generate_drops(self):
        """Fill inventory with random items based on drop chances"""
        print("\n=== Generating Drops ===", file=sys.stderr) # Debug to stderr
        
        self.items.clear()
        num_items = 0
        
        # Try each possible drop
        for item_id, chance in self.possible_drops.items():
            if num_items >= self.capacity:
                break
                
            if random() < chance:  # Test drop chance
                try:
                    item = Item.from_json(item_id)
                    self.items.append(item)
                    num_items += 1
                    print(f"Generated item: {item_id}", file=sys.stderr) # Debug
                except Exception as e:
                    print(f"Error generating item {item_id}: {e}", file=sys.stderr)

    def to_dict(self) -> Dict:
        return {
            "capacity": self.capacity,
            "items": [item.id if item else None for item in self.items]
        }
    
class Entity:
    def __init__(self, id: str, char: str, color: str, position: List[int], modules: List[str]):
        self.id = id
        self.char = char  # Display character
        self.color = color  # Character color
        self.position = position
        self.modules = modules
        self.name = ""  # Add name property
        
        # Stats
        self.hp = 0
        self.max_hp = 0
        self.stamina = 0
        self.max_stamina = 0
        
        # Optional components
        self.combat: Optional[MeleeCombatComponent] = None
        self.inventory: Optional[InventoryComponent] = None
        
        # Navigation state
        self.path_cache = {}  # Cache recently calculated paths
        self.nav_graph = {}  # Local navigation graph 
        self.current_path = None # Current path being followed
        
        self._init_from_json()
        
        # Mark initial position as unwalkable
        if game_map:
            game_map[position[0]][position[1]]['is_walkable'] = False

    def _init_from_json(self):
        """Load entity data from JSON"""
        with open("data/entities.json") as f:
            data = json.load(f)
            if self.id not in data:
                print(f"Warning: No data for entity {self.id}", file=sys.stderr)
                return
                
            entity_data = data[self.id]
            
            # Add name initialization
            self.name = entity_data.get('name', self.id.title())
            
            # Core stats
            self.hp = entity_data['hp']
            self.max_hp = entity_data['max_hp']
            self.stamina = entity_data['stamina']
            self.max_stamina = entity_data['max_stamina']
            
            # Add xp_value loading
            self.xp_value = entity_data.get('xp_value', 25)  # Default 25 XP if not specified
            
            # Update modules from JSON
            self.modules = entity_data.get('modules', self.modules)
            
            # Optional components
            if 'combat' in self.modules and 'combat' in entity_data:
                combat_data = entity_data['combat']
                # Add debug print
                print(f"Combat data: {combat_data}", file=sys.stderr)
                self.combat = MeleeCombatComponent(
                    damage=combat_data['damage'],
                    defense=combat_data['defense'],
                    aggro_range=combat_data.get('aggro_range', 5)  # Use get() with default
                )

    def can_move_to(self, new_pos: List[int]) -> bool:
        """Check if entity can move to new position"""
        if not game_map:
            return False
            
        # Check map bounds
        if not (0 <= new_pos[0] < len(game_map) and 
                0 <= new_pos[1] < len(game_map[0])):
            return False

        # Check base tile walkability
        if not game_map[new_pos[0]][new_pos[1]].get('is_walkable', False):
            return False
            
        # Check for other entities (including player)
        return True  # Entity collision handled by move()

    def move(self, direction: str) -> bool:
        """Try to move entity in direction. Returns success"""
        new_pos = self.position.copy()
        
        if direction == 'up':
            new_pos[0] -= 1
        elif direction == 'down':
            new_pos[0] += 1
        elif direction == 'left':
            new_pos[1] -= 1
        elif direction == 'right':
            new_pos[1] += 1
            
        if self.can_move_to(new_pos):
            # Update position
            self.position = new_pos
            return True
        return False

        
    def to_dict(self) -> Dict:
        """Convert entity to dictionary for serialization"""
        data = {
            "id": self.id,
            "char": self.char,
            "color": self.color,
            "position": self.position,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "stamina": self.stamina,
            "max_stamina": self.max_stamina
        }
        if self.combat:
            data["combat"] = self.combat.to_dict()
        if self.inventory:
            data["inventory"] = self.inventory.to_dict()
        return data

    def update(self, player_pos: List[int], dungeon: 'dungeonGenerator') -> None:
        """Update entity state and position"""
        if not self.combat:
            return
            
        # Check if already in combat
        if self.combat.in_combat:
            if not self.combat.can_attack(self.position, player_pos):
                self.combat.in_combat = False
                self.combat.combat_target = None
            return
            
        # Try to enter combat if not in it
        if self.combat.can_attack(self.position, player_pos):
            self.combat.in_combat = True
            self.combat.combat_target = tuple(player_pos)
            return
        
        # Only path to player if within aggro range 
        if not self.combat.is_target_in_range(self.position, player_pos):
            self.current_path = None
            self.path_cache.clear()  # Clear cache when target leaves range
            return

        # First check if current path is still valid
        if self.current_path:
            next_pos = list(self.current_path[1]) if len(self.current_path) > 1 else None
            if not next_pos or not self.can_move_to(next_pos):
                self.current_path = None
                self.path_cache.clear()

        # Rebuild nav graph and get new path if needed
        if not self.current_path:
            self.construct_nav_graph(dungeon)
            self.current_path = self.find_path(player_pos)
        
        # Move along path if valid
        if self.current_path and len(self.current_path) > 1:
            next_pos = list(self.current_path[1])
            if self.can_move_to(next_pos):
                # Use y,x order consistently for direction calculation
                dy = next_pos[0] - self.position[0]  # y difference
                dx = next_pos[1] - self.position[1]  # x difference
                
                direction = None
                if dx > 0: direction = 'right'
                elif dx < 0: direction = 'left' 
                elif dy > 0: direction = 'down'
                elif dy < 0: direction = 'up'
                
                if direction:
                    moved = self.move(direction)
                    if moved:
                        self.current_path = self.current_path[1:]
                    else:
                        self.current_path = None
                        self.path_cache.clear()

    def get_display_info(self) -> Dict:
        """Get entity display data including combat effects"""
        data = {
            "char": self.char,
            "color": self.color,
            "position": self.position,
        }
        
        # Add combat symbol if in combat
        if self.combat and self.combat.in_combat and self.combat.combat_target:
            symbol_pos = self.combat.get_combat_symbol_pos(
                self.position, self.combat.combat_target
            )
            if symbol_pos:
                data["combat_symbol"] = {
                    "char": "x",
                    "color": "#ff0000",
                    "position": symbol_pos
                }
                
        return data

    def construct_nav_graph(self, dungeon: 'dungeonGenerator'):
        """Build navigation graph for pathfinding"""
        self.nav_graph.clear()
        walkable = [FLOOR, CORRIDOR, DOOR, CAVE]
        
        # First pass - identify walkable tiles using dungeon grid
        walkable_tiles = set()
        for y in range(dungeon.height):
            for x in range(dungeon.width):
                if dungeon.grid[x][y] in walkable:
                    walkable_tiles.add((y, x))
                    
        # Build graph with adjacent walkable tiles
        for pos in walkable_tiles:
            y, x = pos
            self.nav_graph[pos] = []
            # Check all 4 directions
            for dy, dx in [(-1,0), (1,0), (0,-1), (0,1)]:
                ny, nx = y + dy, x + dx
                if (ny, nx) in walkable_tiles:
                    self.nav_graph[pos].append((ny, nx))

    def find_path(self, target_pos: List[int]) -> Optional[List[Tuple[int, int]]]:
        """A* pathfinding with Manhattan distance heuristic"""
        start = tuple(self.position)
        end = tuple(target_pos)
        
        # Check cache first
        cache_key = (start, end)
        if cache_key in self.path_cache:
            return self.path_cache[cache_key]

        if start not in self.nav_graph or end not in self.nav_graph:
            return None

        frontier = [(0, start)]  # Priority queue with cost
        came_from = {start: None}
        cost_so_far = {start: 0}

        while frontier:
            frontier.sort(key=lambda x: x[0])  # Sort by priority
            current = frontier.pop(0)[1]

            if current == end:
                break

            for next_pos in self.nav_graph[current]:
                new_cost = cost_so_far[current] + 1
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    priority = new_cost + abs(end[0]-next_pos[0]) + abs(end[1]-next_pos[1])
                    frontier.append((priority, next_pos))
                    came_from[next_pos] = current

        if end not in came_from:
            return None

        # Reconstruct path
        path = []
        current = end
        while current != start:
            path.append(current)
            current = came_from[current]
        path.append(start)
        path.reverse()

        # Cache the result
        self.path_cache[cache_key] = path
        return path

class Player(Entity):
    def __init__(self, name: str, position: List[int]):
        super().__init__(
            id="player",
            char="@", 
            color="yellow",
            position=position,
            modules=["combat"]
        )
        self.name = name
        
        # Set player stats directly
        self.hp = 20
        self.max_hp = 20 
        self.stamina = 10
        self.max_stamina = 10
        
        # Create combat component
        self.combat = MeleeCombatComponent(
            damage=2,
            defense=0
        )
        
        # Player-specific inventory system
        self.inventory: List[Item] = []
        self.equipment_slots = {
            "weapon": None,
            "armor": None,
            "amulet": None
        }
        self.selected_slot = 0
        
    def _init_from_json(self):
        """Override to prevent loading from JSON"""
        pass

    def add_item(self, item: Item):
        """Add item to player inventory"""
        self.inventory.append(item)
        
    def remove_item(self, slot: int) -> Optional[Item]:
        """Remove and return item from inventory slot"""
        if 0 <= slot < len(self.inventory):
            return self.inventory.pop(slot)
        return None

    def __str__(self):
        return f"{self.name} is at {self.position}"