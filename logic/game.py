from typing import Dict, List, Tuple
from logic.dungeonGenerator import dungeonGenerator, FLOOR, WALL, DOOR, CORRIDOR, EMPTY
from logic.tiles import tiles, init_tiles, Tile
from logic.items import Item
from random import randint, choice
import json

class GameSession:
    def __init__(self, user_id: int, name: str = "Player", width: int = 800, height: int = 800):
        self.user_id = user_id
        self.player_name = name
        
        # Create dungeon with larger rooms
        init_tiles()
        tile_mapping = {
            FLOOR: tiles.get("floor").__dict__,
            WALL: tiles.get("wall").__dict__, 
            DOOR: tiles.get("door_closed").__dict__,
            CORRIDOR: tiles.get("floor").__dict__,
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
        """Temporary test code"""
        # Place test containers near player
        chest_pos = (self.player_position[0] + 1, self.player_position[1] + 1)
        barrel_pos = (self.player_position[0] + 1, self.player_position[1] + 2)
        
        # Add chest - convert to dict for JSON serialization 
        chest = tiles.get("chest")
        self.game_map[chest_pos[0]][chest_pos[1]] = {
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

        # Add barrel - using same dict structure
        barrel = tiles.get("barrel")
        self.game_map[barrel_pos[0]][barrel_pos[1]] = {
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

        # TODO: Add object break handler, loot transfer code
        """"/Temporary test code"""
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

        self.equipment_slots = {
            "weapon": None,
            "armor": None, 
            "amulet": None
        }

        self.inventory: List[Item] = []
        self.selected_slot = 0

        # TESTING ONLY
        # self.inventory: List[Item] = [
        #     Item("sword_basic", "Basic Sword", ["weapon"]),
        #     Item("sword_basic", "Basic Sword", ["weapon"]),
        #     Item("plate_armor", "Plate Armor", ["armor"])
        # ]
        self.selected_slot = 0

    def handle_key(self, key: str) -> dict:
        """Process a keypress and return updated game state"""
        self.event_log = []
        
        match key:
            # Movement
            case 'up' | 'down' | 'left' | 'right':
                if self.move(key):
                    self.event_log.append([
                        {"text": f"{self.player_name} ", "color": "#ffffff"},
                        {"text": "moved ", "color": "#ffff00"}, 
                        {"text": key, "color": "#00ff00"}
                    ])
            
            # Inventory navigation
            case 'z':
                self.selected_slot = (self.selected_slot - 1) if self.selected_slot > 0 else max(len(self.inventory) - 1, 0)
                self.event_log.append([
                    {"text": "Selected inventory slot ", "color": "#ffffff"},
                    {"text": str(self.selected_slot), "color": "#00ff00"}
                ])
                
            case 'x':
                self.selected_slot = (self.selected_slot + 1) if self.selected_slot < len(self.inventory) - 1 else 0
                self.event_log.append([
                    {"text": "Selected inventory slot ", "color": "#ffffff"},
                    {"text": str(self.selected_slot), "color": "#00ff00"}
                ])
                
            # Item usage
            case 'f':
                if 0 <= self.selected_slot < len(self.inventory):
                    self.use_item(self.selected_slot)

            # Quick unequip
            case '1' | '2' | '3' as slot_key:
                slot_mapping = {
                    '1': 'weapon',
                    '2': 'armor', 
                    '3': 'amulet'
                }
                slot_name = slot_mapping[slot_key]
                if self.equipment_slots[slot_name]:
                    item = self.equipment_slots[slot_name]
                    self.equipment_slots[slot_name] = None
                    self.event_log.append([
                        {"text": f"Unequipped {item.name} from {slot_name} slot", "color": "#ffff00"}
                    ])
        
        return self.get_state()

    def get_state(self) -> dict:
        """Return complete game state"""
        return {
            "event_log": self.event_log,
            "inventory_lines": self.get_inventory_display(),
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
        if (0 <= new_position[0] < len(self.game_map) and 
            0 <= new_position[1] < len(self.game_map[0])):
            
            target_tile = self.game_map[new_position[0]][new_position[1]]
            
            # Try to break tile
            if 'breakable' in target_tile.get('modules', []):
                self.tile_hit(new_position[1], new_position[0])
                return False

            # Handle movement
            if target_tile.get('is_walkable', False):
                # Normal movement
                self.game_map[self.player_position[0]][self.player_position[1]] = {
                    "char": ".", "color": "white", "is_walkable": True
                }
                self.player_position = new_position
                self.game_map[self.player_position[0]][self.player_position[1]] = {
                    "char": "@", "color": "yellow", "is_walkable": True
                }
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

    def use_item(self, slot: int):
        item = self.inventory[slot]
        
        if item.weapon and "weapon" in self.equipment_slots:
            # Handle weapon equip/unequip
            if self.equipment_slots["weapon"] == item:
                self.equipment_slots["weapon"] = None
                self.event_log.append([{"text": f"Unequipped {item.name}", "color": "#ffff00"}])
            else:
                self.equipment_slots["weapon"] = item
                self.event_log.append([{"text": f"Equipped {item.name}", "color": "#00ff00"}])
                
        elif item.armor and "armor" in self.equipment_slots:
            # Handle armor equip/unequip
            if self.equipment_slots["armor"] == item:
                self.equipment_slots["armor"] = None 
                self.event_log.append([{"text": f"Unequipped {item.name}", "color": "#ffff00"}])
            else:
                self.equipment_slots["armor"] = item
                self.event_log.append([{"text": f"Equipped {item.name}", "color": "#00ff00"}])

    def get_inventory_display(self) -> List[Dict]:
        """Return formatted inventory display with colors"""
        lines = []
        
        # Equipment header
        lines.append([{"text": "=== Equipment ===\n", "color": "#ffff00"}])
        
        # Equipment slots with numbers
        slot_numbers = {'weapon': '1', 'armor': '2', 'amulet': '3'}
        for slot, item in self.equipment_slots.items():
            slot_text = [
                {"text": f"[{slot_numbers[slot]}] ", "color": "#00ff00"},
                {"text": f"{slot}: ", "color": "#ffffff"},
            ]
            if item:
                slot_text.append({"text": item.name, "color": item.color})
            else:
                slot_text.append({"text": "empty", "color": "#666666"})
            lines.append(slot_text)
        
        # Inventory header
        lines.append([{"text": "\n=== Inventory ===\n", "color": "#ffff00"}])
        
        # Inventory items
        for i, item in enumerate(self.inventory):
            prefix = ">" if i == self.selected_slot else " "
            item_parts = [
                {"text": prefix, "color": "#00ff00" if i == self.selected_slot else "#ffffff"},
                {"text": " " + item.name, "color": item.color}
            ]
            if item.weapon:
                item_parts.append({"text": f" - DMG: {item.weapon.damage}", "color": "#ff0000"})
            if item.armor:
                item_parts.append({"text": f" - DEF: {item.armor.defense}", "color": "#00ffff"})
            lines.append(item_parts)
        
        return lines
    
    def break_container(self, x: int, y: int, tile: Tile):
        """Handle breaking a container tile"""
        if not tile.container:
            return
            
        # Generate random loot from container
        num_items = randint(1, tile.container.capacity)
        for _ in range(num_items):
            item_id = choice(tile.container.loot)
            item = Item(item_id, name="", modules=[])
            self.inventory.append(item)
            
            self.event_log.append([
                {"text": f"Found {item.name} in {tile.id}!", "color": "#00ff00"}
            ])

        # Remove container tile
        self.game_map[y][x] = tiles.get("tile_floor").__dict__

    def tile_hit(self, x: int, y: int) -> bool:
        """Handle hitting a breakable tile
        Returns True if tile was destroyed"""
        tile = self.game_map[y][x]
        
        if not tile.get('breakable'):
            return False
            
        breakable = tile['breakable']
        breakable['current_hits'] += 1
        
        # Show progress with player name
        self.event_log.append([
            {"text": f"{self.player_name} punches ", "color": "#ffffff"},
            {"text": f"{tile['char']}", "color": tile['color']}
        ])
        
        if breakable['current_hits'] >= breakable['hits_to_break']:
            self.event_log.append([
                {"text": f"{self.player_name} breaks ", "color": "#ffffff"},
                {"text": f"{tile['char']}", "color": tile['color']}
            ])
            if 'container' in tile.get('modules', []):
                self.container_open(x, y)
            # Replace with floor
            self.game_map[y][x] = tiles.get("floor").__dict__
            return True
        
        return False

    def container_open(self, x: int, y: int):
        """Handle opening a container and transferring loot"""
        tile = self.game_map[y][x]
        if not tile.get('container'):
            return
            
        container = tile['container']
        num_items = randint(1, container['capacity'])
        
        for _ in range(num_items):
            item_id = choice(container['loot'])
            item = Item.from_json(item_id)  # Use factory method
            self.inventory.append(item)
            self.event_log.append([
                {"text": "Found ", "color": "#00ff00"},
                {"text": f"{item.name} ", "color": item.color},
                {"text": "!", "color": "#ffffff"}
            ])