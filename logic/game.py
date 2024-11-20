from typing import Dict, List, Tuple, Optional
from logic.dungeonGenerator import dungeonGenerator, FLOOR, WALL, DOOR, CORRIDOR, EMPTY, CAVE, OBSTACLE, DEADEND
from logic.tiles import tiles, init_tiles, Tile
from logic.items import Item
from random import randint, choice
import json
from logic.entities import Entity, set_game_map, Player

class GameSession:
    def __init__(self, user_id: int, name: str = "Player", width: int = 300, height: int = 300):
        self.user_id = user_id
        self.player_name = name
        
        # Create dungeon with larger rooms
        init_tiles()
        tile_mapping = {
            FLOOR: tiles.get("floor").to_dict(),
            WALL: tiles.get("wall").__dict__.copy(),
            DOOR: tiles.get("door_closed").to_dict(),
            CORRIDOR: tiles.get("floor").to_dict(),
            EMPTY: {"char": " ", "color": "black", "is_walkable": False},
            CAVE: tiles.get("floor").to_dict(),
            OBSTACLE: tiles.get("wall").to_dict(),
            DEADEND: tiles.get("wall").to_dict()
        }

        # Store tile under player to restore later
        self.tile_under_player = None

        self.generator = dungeonGenerator(height, width)
        
        # Parameters for large rooms:
        # - minRoomSize: 8 (minimum room dimension)
        # - maxRoomSize: 15 (maximum room dimension) 
        # - roomStep: 1 (allow all sizes)
        # - margin: 0 (allow rooms to be adjacent)
        # - attempts: 1000 (more attempts to place rooms)

        self.generator.placeRoom(startX=1, startY=1, roomWidth=50, roomHeight=50, ignoreOverlap = False)
        # self.generator.generateCaves(30, 3)
        # # clear away small islands
        # unconnected = self.generator.findUnconnectedAreas()
        # for area in unconnected:
        #     if len(area) < 100:
        #         for x, y in area:
        #             self.generator.grid[x][y] = EMPTY
        # generate rooms and corridors
        self.generator.placeRandomRooms(10, 60, 1, 1, 1000)

        x, y = self.generator.findEmptySpace(3)
        while x:
            self.generator.generateCorridors('r', x, y)
            x, y = self.generator.findEmptySpace(3)

        #self.generator.generateCorridors('l', x, y)

        self.generator.connectAllRooms(40)
        unconnected = self.generator.findUnconnectedAreas()
        self.generator.joinUnconnectedAreas(unconnected)
        self.generator.pruneDeadends(70)

        
        # Generate corridors between rooms
        #generator.generateCorridors('m') 
        
        # Connect rooms with doors
        #generator.connectAllRooms(extraDoorChance=25)  # 25% chance for extra doors
        
        # Add walls around open areas
        self.generator.placeWalls()
        
        # Remove some dead ends
        #generator.pruneDeadends(2)
        
        # Create floor tile template
        self.floor_tile = tiles.get("floor").to_dict()
        
        # Convert tiles to game map format - FIX DIMENSIONS
        self.game_map = []
        for y in range(height):
            row = []
            for x in range(width):
                tile = self.generator.grid[x][y]
                if tile == FLOOR:
                    row.append(self.floor_tile.copy())
                else:
                    row.append(tile_mapping.get(tile, {"char": " ", "color": "black", "is_walkable": False}).copy())
            self.game_map.append(row)

        # Initialize player position
        first_room = self.generator.rooms[0]
        self.player_position = [first_room.y + 1, first_room.x + 1]
        
        print(f"Initial position: {self.player_position}")
        print(f"Map dimensions: {len(self.game_map)}x{len(self.game_map[0])}")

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

        # Create player entity
        self.player = Player(name, self.player_position)
        
        # Entity management
        self.entities: List[Entity] = []
        set_game_map(self.game_map)  # Give entities access to map
        
        # Add test goblin with correct starting position and modules
        goblin = Entity(
            "goblin",  # This will load stats from entities.json
            "g", 
            "#00ff00", 
            [self.player_position[0]+3, self.player_position[1]], 
            ["combat", "inventory"]  # All modules must be specified
        )
        # Initialize pathfinding for goblin
        goblin.construct_nav_graph(self.generator)
        self.entities.append(goblin)

        #generator.constructNavGraph()  # Initialize pathfinding graph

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

    def find_nearest_enemy(self) -> Optional[Entity]:
        """Find the closest enemy to the player"""
        if not self.entities:
            return None
            
        nearest = None
        min_dist = float('inf')
        
        for entity in self.entities:
            dist = abs(entity.position[0] - self.player_position[0]) + \
                   abs(entity.position[1] - self.player_position[1])
            if dist < min_dist:
                min_dist = dist
                nearest = entity
                
        return nearest

    def get_state(self) -> dict:
        """Return complete game state"""
        # Find nearest enemy for stats display
        nearest = self.find_nearest_enemy()
        
        state = {
            "event_log": self.event_log,
            "inventory_lines": self.get_inventory_display(),
            "enemy_name": nearest.char if nearest else "None",
            "enemy_hp": nearest.hp if nearest else 0,
            "enemy_max_hp": nearest.max_hp if nearest else 0,
            "enemy_stamina": nearest.stamina if nearest else 0,
            "enemy_max_stamina": nearest.max_stamina if nearest else 0,
            "player_hp": self.hp,
            "player_max_hp": self.max_hp,
            "player_stamina": self.stamina,
            "player_max_stamina": self.max_stamina,
            "xp": self.xp,
            "xp_to_next_level": 100,
            "character_level": self.level,
            "dungeon_level": self.dungeon_level
        }
        
        self.event_log = []  # Clear log after sending
        return state
        
    def move(self, direction: str) -> bool:
        """Handle player movement"""
        # Store old position for enemy pathfinding
        old_position = self.player_position.copy()
        
        # Calculate new position
        new_position = old_position.copy()
        if direction == 'up':
            new_position[0] -= 1
        elif direction == 'down':
            new_position[0] += 1
        elif direction == 'left':
            new_position[1] -= 1
        elif direction == 'right':
            new_position[1] += 1

        print(f"Attempting move {direction}: {old_position} -> {new_position}")

        # Check map bounds
        if not (0 <= new_position[0] < len(self.game_map) and 
                0 <= new_position[1] < len(self.game_map[0])):
            print("Out of bounds")
            return False

        # Get target tile
        target_tile = self.game_map[new_position[0]][new_position[1]]
        print(f"Target tile: {target_tile}")

        # Update entities using old position
        self.update_entities(old_position)

        # Check for combat at new position
        for entity in self.entities:
            if entity.position == new_position and entity.combat:
                # Start combat with this entity
                entity.combat.in_combat = True
                entity.combat.combat_target = tuple(new_position)
                self.resolve_combat(entity)
                return False

        # Handle breakable tiles
        if 'breakable' in target_tile.get('modules', []):
            self.tile_hit(new_position[1], new_position[0])
            return False
        
        # Check for interactible tiles
        if 'interactible' in target_tile.get('modules', []):
            self.handle_interaction(new_position[1], new_position[0])
            return False

        # Check walkability
        if not target_tile.get('is_walkable', False):
            print("Tile not walkable")
            return False

        # Restore the original tile at old position with its original walkability
        if self.tile_under_player:
            restored_tile = self.tile_under_player.copy()
            # Ensure original walkability is preserved
            restored_tile['is_walkable'] = self.tile_under_player.get('is_walkable', False)
            self.game_map[old_position[0]][old_position[1]] = restored_tile
        else:
            self.game_map[old_position[0]][old_position[1]] = self.floor_tile.copy()

        # Store the tile we're moving onto BEFORE overwriting it
        self.tile_under_player = self.game_map[new_position[0]][new_position[1]].copy()

        # Update player position
        self.player_position = new_position

        # Update new position with player tile
        self.game_map[new_position[0]][new_position[1]] = {
            "char": "@",
            "color": "yellow", 
            "is_walkable": True,
            "modules": []
        }
        print(f"Move successful, new position: {new_position}")

        # Restore stamina if no combat this turn
        self.restore_stamina()
        for entity in self.entities:
            if entity.combat and not entity.combat.in_combat:
                entity.stamina = min(entity.max_stamina, entity.stamina + 1)
    
        return True

    def restore_stamina(self):
        """Restore 1 stamina point if not in combat this turn"""
        in_combat = False
        for entity in self.entities:
            if entity.combat and entity.combat.in_combat:
                in_combat = True
                break
            
        if not in_combat:
            self.stamina = min(self.max_stamina, self.stamina + 1)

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
        
        # Add entities to visible area
        for entity in self.entities:
            y, x = entity.position[0], entity.position[1]
            if (self.player_position[0] - half_height <= y <= self.player_position[0] + half_height and
                self.player_position[1] - half_width <= x <= self.player_position[1] + half_width):
                
                # Convert to local coordinates
                local_y = y - (self.player_position[0] - half_height)
                local_x = x - (self.player_position[1] - half_width)
                
                display_info = entity.get_display_info()
                visible_map[local_y][local_x] = {
                    "char": display_info["char"],
                    "color": display_info["color"]
                }
                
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
                {"text": f"{tile['char']}", "color": tile["color"]}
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

    def update_entities(self, old_position):
        """Update all entities and resolve combat"""
        print("Updating entities...")
        
        # Create walkability grid first
        walkable_grid = [[1 if tile.get('is_walkable', False) else 0 
                          for tile in row] 
                          for row in self.game_map]
        
        # Block positions of entities and player
        walkable_grid[old_position[0]][old_position[1]] = 0
        for e in self.entities:
            walkable_grid[e.position[0]][e.position[1]] = 0
        
        # Process each entity
        for entity in self.entities:
            print(f"\nProcessing entity {entity.id} at {entity.position}")
            
            if not entity.combat:
                continue

            # Check if within aggro range first
            if not entity.combat.is_target_in_range(entity.position, self.player_position):
                print(f"Enemy not in aggro range ({entity.combat.aggro_range} tiles)")
                continue
                
            # Handle combat
            if entity.combat.in_combat:
                if entity.combat.can_attack(entity.position, self.player_position):
                    print("In combat range, attacking")
                    self.resolve_combat(entity)
                else:
                    print("Lost combat target")
                    entity.combat.in_combat = False
                    entity.combat.combat_target = None
                    
            # Try to enter combat
            elif entity.combat.can_attack(entity.position, self.player_position):
                print("Entering combat")
                entity.combat.in_combat = True
                entity.combat.combat_target = tuple(self.player_position)
                self.resolve_combat(entity)
                
            # Update movement using pathfinding
            else:
                print("Pathfinding to player")
                # Ensure nav graph is rebuilt with current walkability
                entity.construct_nav_graph(self.generator)
                # Update movement
                old_pos = entity.position.copy()
                entity.update(self.player_position, self.generator)
                
                # Update walkability if entity moved
                if old_pos != entity.position:
                    walkable_grid[old_pos[0]][old_pos[1]] = 1
                    walkable_grid[entity.position[0]][entity.position[1]] = 0
                    self.game_map[old_pos[0]][old_pos[1]]['is_walkable'] = True
                    self.game_map[entity.position[0]][entity.position[1]]['is_walkable'] = False

    def resolve_combat(self, entity: Entity):
        """Handle combat between player and entity"""
        weapon_damage = self.get_weapon_damage()
        armor_defense = self.get_armor_defense()
        
        # Entity attacks player
        if entity.stamina <= 0:
            damage, is_crit = self.calculate_attack_damage(entity.combat.damage, armor_defense)
            self.hp -= damage
            self.event_log.append([
                {"text": f"Exhausted {entity.char} ", "color": "#ff0000"},
                {"text": "CRITS " if is_crit else "hits ", "color": "#ff8800" if is_crit else "#ff0000"},
                {"text": f"you for {damage} damage!", "color": "#ff0000"}
            ])
        else:
            if randint(1, 100) > 50 and self.stamina > 0:
                self.stamina -= 1
                self.event_log.append([{"text": "You parry the attack!", "color": "#00ff00"}])
            else:
                damage, is_crit = self.calculate_attack_damage(entity.combat.damage, armor_defense)
                self.hp -= damage
                entity.stamina -= 1
                self.event_log.append([
                    {"text": f"{entity.char} ", "color": "#ff0000"},
                    {"text": "CRITS " if is_crit else "hits ", "color": "#ff8800" if is_crit else "#ff0000"},
                    {"text": f"you for {damage} damage!", "color": "#ff0000"}
                ])

        # Player attacks entity
        if self.stamina <= 0:
            self.event_log.append([{"text": "Too exhausted to fight!", "color": "#ff0000"}])
        else:
            if randint(1, 100) > 50 and entity.stamina > 0:
                entity.stamina -= 1
                self.event_log.append([
                    {"text": f"{entity.char} parries your attack!", "color": "#ff0000"}
                ])
            else:
                damage, is_crit = self.calculate_attack_damage(weapon_damage, entity.combat.defense)
                self.stamina -= 1
                entity.hp -= damage
                self.event_log.append([
                    {"text": "You ", "color": "#00ff00"},
                    {"text": "CRIT " if is_crit else "hit ", "color": "#ff8800" if is_crit else "#00ff00"},
                    {"text": f"{entity.char} for {damage}!", "color": "#00ff00"}
                ])

        # Handle death
        if entity.hp <= 0:
            # Mark position as walkable
            pos = entity.position
            self.game_map[pos[0]][pos[1]]['is_walkable'] = True
            
            # Handle loot drops if entity has inventory
            if entity.inventory:
                entity.inventory.generate_drops()  # Generate random drops
                for item in entity.inventory.items:
                    if item:  # Some slots may be empty
                        self.inventory.append(item)
                        self.event_log.append([
                            {"text": f"{entity.char} dropped ", "color": "#ffffff"},
                            {"text": item.name, "color": item.color},
                            {"text": "!", "color": "#ffffff"}
                        ])
            
            self.entities.remove(entity)
            self.event_log.append([{"text": f"{entity.char} is defeated!", "color": "#00ff00"}])
            
        if self.hp <= 0:
            self.event_log.append([{"text": "You have been defeated!", "color": "#ff0000"}])

    def get_weapon_damage(self) -> int:
        """Calculate total weapon damage from equipped weapon"""
        base_damage = 1  # Bare hands damage
        if self.equipment_slots["weapon"]:
            weapon = self.equipment_slots["weapon"]
            if weapon.weapon:  # Check for weapon component
                base_damage = weapon.weapon.damage
        return base_damage

    def get_armor_defense(self) -> int:
        """Calculate total armor defense from equipped armor"""
        base_defense = 0
        if self.equipment_slots["armor"]:
            armor = self.equipment_slots["armor"]
            if armor.armor:  # Check for armor component
                base_defense = armor.armor.defense
        return base_defense

    def calculate_attack_damage(self, attacker_damage: int, target_defense: int) -> Tuple[int, bool]:
        """Calculate final damage including crit chance"""
        from random import random
        
        # Base damage calculation
        base_damage = max(0, attacker_damage - target_defense)
        
        # 10% crit chance
        is_crit = random() < 0.10
        if is_crit:
            base_damage = int(base_damage * 2.5)  # 250% damage on crit
            
        return base_damage, is_crit

    def handle_interaction(self, x: int, y: int) -> bool:
        """Handle tile interaction. Returns True if interaction occurred."""
        tile = self.game_map[y][x]
        
        if 'interactible' not in tile.get('modules', []):
            return False
            
        # Get target tile type and convert to dictionary
        target_id = tile.get('interactible', {}).get('transforms_to')
        if not target_id:
            return False
            
        target_tile = tiles.get(target_id)
        if not target_tile:
            return False
            
        # Use tile's to_dict() method
        self.game_map[y][x] = target_tile.to_dict()
        
        # Log interaction
        self.event_log.append([
            {"text": "You interact with the ", "color": "#ffffff"},
            {"text": tile['char'], "color": tile['color']}
        ])
        
        return True