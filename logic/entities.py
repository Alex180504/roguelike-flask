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
    
    def is_target_in_range(self, my_pos: List[int], target_pos: List[int]) -> bool:
        """Check if target is within aggro range using Manhattan distance"""
        dist = abs(my_pos[0] - target_pos[0]) + abs(my_pos[1] - target_pos[1])
        return dist <= self.aggro_range

    def to_dict(self) -> Dict:
        return {
            "damage": self.damage,
            "defense": self.defense,
            "in_combat": self.in_combat,
            "combat_target": self.combat_target,
            "aggro_range": self.aggro_range
        }

    def to_json(self) -> Dict:
        return {
            "damage": self.damage,
            "defense": self.defense,
            "in_combat": self.in_combat,
            "combat_target": self.combat_target,
            "aggro_range": self.aggro_range
        }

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
            "possible_drops": self.possible_drops,
            "items": [item.id if item else None for item in self.items]
        }

    def to_json(self) -> Dict:
        return {
            "capacity": self.capacity,
            "possible_drops": self.possible_drops,
            "items": [item.id if item else None for item in (self.items or [])]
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
        self.xp_value = 0
        self.score_value = 0
        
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
            
            self.name = entity_data.get('name', self.id.title())
            self.char = entity_data.get('char', self.char)
            self.color = entity_data.get('color', self.color)
            self.hp = entity_data['hp']
            self.max_hp = entity_data['max_hp']
            self.stamina = entity_data['stamina']
            self.max_stamina = entity_data['max_stamina']
            self.xp_value = entity_data.get('xp_value', 25)
            self.score_value = entity_data.get('score_value', 30)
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
        print(f"Checking move to {new_pos}") # Debug
        if not game_map:
            print("Error: game_map not set")
            return False
            
        # Check map bounds
        if not (0 <= new_pos[0] < len(game_map) and 
                0 <= new_pos[1] < len(game_map[0])):
            print(f"Error: Position {new_pos} out of bounds")
            return False

        # Check base tile walkability
        if not game_map[new_pos[0]][new_pos[1]].get('is_walkable', False):
            print(f"Error: Position {new_pos} is not walkable")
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
            "name": self.name,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "stamina": self.stamina,
            "max_stamina": self.max_stamina,
            "xp_value": self.xp_value,
            "score_value": self.score_value,
            "modules": self.modules
        }
        if self.combat:
            data["combat"] = self.combat.to_dict()
        if self.inventory:
            data["inventory"] = self.inventory.to_dict()
        return data

    def to_json(self) -> Dict:
        """Convert entity to JSON-serializable dict"""
        data = {
            "id": self.id,
            "char": self.char,
            "color": self.color,
            "position": self.position,
            "name": self.name,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "stamina": self.stamina,
            "max_stamina": self.max_stamina,
            "xp_value": self.xp_value,
            "score_value": self.score_value,
            "modules": self.modules
        }
        if self.combat:
            data["combat"] = self.combat.to_dict()
        if self.inventory:
            data["inventory"] = self.inventory.to_dict()
        # Reset navigation state on save
        self.path_cache = {}
        self.nav_graph = {}
        self.current_path = None
        return data

    @classmethod 
    def from_json(cls, data: Dict) -> 'Entity':
        """Create entity from JSON data"""
        entity = cls(
            id=data['id'],
            char=data['char'],
            color=data['color'], 
            position=data['position'],
            modules=data['modules']
        )
        
        # Restore stats
        entity.hp = data['hp']
        entity.max_hp = data['max_hp']
        entity.stamina = data['stamina']
        entity.max_stamina = data['max_stamina']
        
        # Force navigation rebuild on load
        entity.nav_graph = {} # Ensure empty to trigger rebuild
        entity.path_cache = {} # Clear path cache
        entity.current_path = None # Clear current path

        # Restore components
        if 'combat' in data:
            combat_data = data['combat']
            entity.combat = MeleeCombatComponent(
                damage=combat_data['damage'],
                defense=combat_data['defense'],
                aggro_range=combat_data.get('aggro_range', 5)
            )
            # Reset combat state
            entity.combat.in_combat = False
            entity.combat.combat_target = None
            
        if 'inventory' in data:
            inventory_data = data['inventory']
            entity.inventory = InventoryComponent(
                capacity=inventory_data['capacity'],
                possible_drops=inventory_data['possible_drops']
            )
            # Restore inventory items
            if 'items' in inventory_data:
                entity.inventory.items = [
                    Item.from_json(item) if item else None 
                    for item in inventory_data['items']
                ]
                
        return entity

    def update(self, player_pos: List[int], dungeon: 'dungeonGenerator') -> None:
        if not self.combat:
            return
            
        # Force rebuild nav graph if empty
        if not self.nav_graph:
            self.construct_nav_graph(dungeon)
            
        # Check combat state
        if self.combat.in_combat:
            # Allow movement if not in attack range
            if not self.combat.can_attack(self.position, player_pos):
                self.combat.in_combat = False
                self.combat.combat_target = None
                # Continue with movement logic instead of returning
            else:
                return # Only return if can attack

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
            next_pos = self.current_path[1]
            # Convert from (x,y) path coords to [y,x] position
            move_pos = [next_pos[1], next_pos[0]]  
            
            if self.can_move_to(move_pos):
                dx = next_pos[0] - self.current_path[0][0]
                dy = next_pos[1] - self.current_path[0][1]
                # Use y,x order consistently for direction calculation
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
        """Get entity display data"""
        data = {
            "char": self.char,
            "color": self.color,
            "position": self.position,
        }
        return data

    def construct_nav_graph(self, dungeon: 'dungeonGenerator'):
        """Build navigation graph for pathfinding"""
        self.nav_graph.clear()
        walkable = [FLOOR, CORRIDOR, DOOR, CAVE]
        
        # First pass - identify walkable tiles
        walkable_tiles = set()
        for x in range(dungeon.width):  # Changed order to match dungeon grid
            for y in range(dungeon.height):
                if dungeon.grid[x][y] in walkable:
                    walkable_tiles.add((x, y))  # Keep consistent x,y order
                    
        # Build graph with adjacent walkable tiles
        for pos in walkable_tiles:
            x, y = pos
            self.nav_graph[pos] = []
            # Check all 4 directions
            for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                nx, ny = x + dx, y + dy
                if (nx, ny) in walkable_tiles:
                    self.nav_graph[pos].append((nx, ny))

    def find_path(self, target_pos: List[int]) -> Optional[List[Tuple[int, int]]]:
        """A* pathfinding with Manhattan distance heuristic"""
        # Convert from [y,x] position to (x,y) for pathfinding
        start = (self.position[1], self.position[0])  
        end = (target_pos[1], target_pos[0])
        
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