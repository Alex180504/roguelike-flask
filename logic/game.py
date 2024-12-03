from time import time
from typing import Dict, List, Tuple, Optional
from logic.dungeonGenerator import dungeonGenerator, FLOOR, WALL, DOOR, CORRIDOR, EMPTY, CAVE, OBSTACLE, DEADEND
from logic.tiles import tiles, init_tiles, Tile
from logic.items import Item
from random import randint, choice
import json
from logic.entities import Entity, set_game_map, Player
from logic.dungeon_decorator import DungeonDecorator
from logic.fov import *

class GameSession:
    def __init__(self, user_id: int, game_id: int, name: str = "Player", width: int = 300, height: int = 300):
        self.user_id = user_id
        self.game_id = game_id
        self.player_name = name
        self.dungeon_level = 1  # Initialize before dungeon generation
        
        # Add XP multiplier based on dungeon level
        self.xp_multiplier = 1 + (self.dungeon_level - 1) * 0.3
        
        # Initialize floor tile reference
        init_tiles()  # Ensure tiles are initialized
        self.floor_tile = tiles.get("floor").to_dict()

        self.generator, self.game_map, self.entities, self.player_position, self.total_dungeon_xp = generate_dungeon(
            width, height, 
            dungeon_level=self.dungeon_level
        )

        # Initialize player position
        self.tile_under_player = None
        self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow"}
        print(f"Initial position: {self.player_position}")
        print(f"Map dimensions: {len(self.game_map)}x{len(self.game_map[0])}")

        # Initialize player stats
        self.hp = 20
        self.max_hp = 20
        self.stamina = 10
        self.max_stamina = 10
        self.xp = 0
        self.level = 1
        self.dungeon_level = 1
        self.xp_for_next_level = 100
        self.level_up_pattern = "stamina"  # Alternates between "stamina" and "hp"
        
        # Track dungeon XP
        self.initial_xp = 0  # XP when entering level
        self.total_dungeon_xp = 0  # Total possible XP in current dungeon
        
        # Initialize other game state
        self.event_log = []
        self.enemy = {"name": "None", "hp": 0, "max_hp": 0, "stamina": 0, "max_stamina": 0}
        self.equipment_slots = {"weapon": None, "armor": None, "amulet": None}
        self.inventory: List[Item] = []
        self.selected_slot = 0

        # Create player entity
        self.player = Player(name, self.player_position)
        set_game_map(self.game_map)

        # Add to existing init
        self.score = 0

        # Game statistics
        self.start_time = time()
        self.play_time = 0
        self.turns = 0
        self.levels_cleared = 0
        self.enemies_killed = 0
        self.items_found = 0

        # Add visibility tracking
        self.visible_tiles = set() # Currently visible tiles
        self.discovered_tiles = set() # Previously seen tiles
        self.los_range = 20 # Vision range in tiles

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
                    print(f"Using item in slot {self.selected_slot}")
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
                    self.inventory.append(item)
                    self.event_log.append([
                        {"text": f"Unequipped {item.name} from {slot_name} slot", "color": "#ffff00"}
                    ])
                    
            # DEBUG COMMANDS
            case 'h':  
                self.debug_spawn_stairs()
            case 'j':  
                self.debug_grant_xp()
            case 'l':
                self.debug_spawn_entity()
            case 't':
                self.debug_spawn_chest()
            #---------------


        # Calculate XP details for UI
        state = self.get_state()
        # state.update({
        #     "xp": self.xp,
        #     "xp_to_next_level": self.xp_for_next_level,
        #     "character_level": self.level,
        #     "dungeon_level": self.dungeon_level,
        #     "score": self.score,
        # })
        
        return state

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
        # Get weapon and armor stats including buffs
        weapon_damage = self.get_weapon_damage()
        if hasattr(self, 'temp_damage'):
            weapon_damage += self.temp_damage
            
        armor_defense = self.get_armor_defense() 
        if hasattr(self, 'temp_defense'):
            armor_defense += self.temp_defense

        # Get nearest visible enemy stats
        nearest = self.find_nearest_enemy()
        enemy_visible = nearest and tuple(nearest.position[::-1]) in self.visible_tiles

        # print("Player defense:", armor_defense)
        # print("Player damage:", weapon_damage)
        # print("Enemy damage:", nearest.combat.damage if enemy_visible else 0)
        # print("Enemy defense:", nearest.combat.defense if enemy_visible else 0)
        
        state = {
            "event_log": self.event_log,
            "inventory_lines": self.get_inventory_display(),
            "enemy_visible": enemy_visible,
            "enemy_name": nearest.name if enemy_visible else "None",
            "enemy_hp": nearest.hp if enemy_visible else 0,
            "enemy_max_hp": nearest.max_hp if enemy_visible else 0,
            "enemy_stamina": nearest.stamina if enemy_visible else 0, 
            "enemy_max_stamina": nearest.max_stamina if enemy_visible else 0,
            "enemy_defense": nearest.combat.defense if enemy_visible and nearest.combat else 0,
            "enemy_damage": nearest.combat.damage if enemy_visible and nearest.combat else 0,
            "player_hp": self.hp,
            "player_max_hp": self.max_hp,
            "player_stamina": self.stamina,
            "player_max_stamina": self.max_stamina,
            "player_damage": weapon_damage,
            "player_defense": armor_defense,
            "xp": self.xp,
            "xp_to_next_level": self.xp_for_next_level,
            "character_level": self.level,
            "dungeon_level": self.dungeon_level,
            "score": self.score
        }
        return state

    def move(self, direction: str) -> bool:
        """Handle player movement"""
        # Decrement temp effect durations
        # TODO: Rework into a modular buff/debuff system, allowing multiple concurrent effects with independent duration timers
        if hasattr(self, 'temp_defense_turns'):
            self.temp_defense_turns -= 1
            if self.temp_defense_turns <= 0:
                self.temp_defense = 0
                delattr(self, 'temp_defense_turns')
                self.event_log.append([{"text": "Defense boost wore off!", "color": "#ff0000"}])
                
        if hasattr(self, 'temp_damage_turns'):
            self.temp_damage_turns -= 1
            if self.temp_damage_turns <= 0:
                self.temp_damage = 0
                delattr(self, 'temp_damage_turns')
                self.event_log.append([{"text": "Strength boost wore off!", "color": "#ff0000"}])
                
        if hasattr(self, 'temp_crit_turns'):
            self.temp_crit_turns -= 1
            if self.temp_crit_turns <= 0:
                self.temp_crit = 0
                delattr(self, 'temp_crit_turns')
                self.event_log.append([{"text": "Crit rate boost wore off!", "color": "#ff0000"}])

        self.turns += 1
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
                #entity.combat.in_combat = True
                #entity.combat.combat_target = tuple(new_position)
                #self.resolve_combat(entity)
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
        """Modify visible map to handle fog of war"""
        # Update FOV first
        self.compute_los()
        
        half_width = width // 2  
        half_height = height // 2
        visible_map = []

        for y in range(self.player_position[0] - half_height,
                      self.player_position[0] + half_height + 1):
            row = []
            for x in range(self.player_position[1] - half_width,
                          self.player_position[1] + half_width + 1):
                
                if 0 <= y < len(self.game_map) and 0 <= x < len(self.game_map[0]):
                    tile = self.game_map[y][x].copy()
                
                    # Handle visibility
                    if (x,y) in self.visible_tiles:
                        # Tile is currently visible
                        row.append(tile)
                    elif (x,y) in self.discovered_tiles:
                        # Tile was previously discovered but not currently visible
                        tile['color'] = '#4d4d4d'
                        row.append(tile)
                    else:
                        # Completely unexplored - show as black
                        row.append({"char": " ", "color": "black", "is_walkable": False})
                else:
                    row.append({"char": " ", "color": "black", "is_walkable": False})
                
            visible_map.append(row)

        # Only show entities in visible tiles
        for entity in self.entities:
            y, x = entity.position[0], entity.position[1]
            if ((self.player_position[0] - half_height <= y <= self.player_position[0] + half_height) and
                (self.player_position[1] - half_width <= x <= self.player_position[1] + half_width)):
            
                if (x,y) in self.visible_tiles:  # Only show if in LOS
                    local_y = y - (self.player_position[0] - half_height) 
                    local_x = x - (self.player_position[1] - half_width)
                    display_info = entity.get_display_info()
                    visible_map[local_y][local_x] = display_info

        return visible_map

    def use_item(self, slot: int):
        """Handle equipping/unequipping/consuming items"""
        if slot >= len(self.inventory):
            print("Invalid slot")
            return
            
        item = self.inventory[slot]
        
        # Handle consumable items first
        if "consumable" in item.modules and item.consumable:
            # Check for overlapping effects
            if item.consumable.defense_mod and hasattr(self, 'temp_defense_turns'):
                self.event_log.append([
                    {"text": "A defense boost is already active!", "color": "#ff0000"}
                ])
                return
                
            if item.consumable.damage_mod and hasattr(self, 'temp_damage_turns'):
                self.event_log.append([
                    {"text": "A damage boost is already active!", "color": "#ff0000"}
                ])
                return
                
            if item.consumable.crit_rate_mod and hasattr(self, 'temp_crit_turns'):
                self.event_log.append([
                    {"text": "A critical hit boost is already active!", "color": "#ff0000"}
                ])
                return

            # Apply effects since no conflicts exist
            if item.consumable.hp_mod:
                self.hp = min(self.hp + item.consumable.hp_mod, self.max_hp)
            if item.consumable.stamina_mod:
                self.stamina = min(self.stamina + item.consumable.stamina_mod, self.max_stamina)
            if item.consumable.defense_mod:
                self.temp_defense = item.consumable.defense_mod
                self.temp_defense_turns = item.consumable.duration
                self.event_log.append([
                    {"text": f"Defense boosted by {item.consumable.defense_mod} for {item.consumable.duration} turns!", "color": "#00ff00"}
                ])
            if item.consumable.damage_mod:
                self.temp_damage = item.consumable.damage_mod
                self.temp_damage_turns = item.consumable.duration
                self.event_log.append([
                    {"text": f"Damage boosted by {item.consumable.damage_mod} for {item.consumable.duration} turns!", "color": "#00ff00"}
                ])
            if item.consumable.crit_rate_mod:
                self.temp_crit = item.consumable.crit_rate_mod
                self.temp_crit_turns = item.consumable.duration
                self.event_log.append([
                    {"text": f"Critical hit chance boosted by {item.consumable.crit_rate_mod}% for {item.consumable.duration} turns!", "color": "#00ff00"}
                ])

            self.event_log.append([
                {"text": f"Used {item.name}!", "color": "#00ff00"}
            ])
            self.inventory.pop(slot)
            return

        # Rest of method for handling equipment...

        # Handle equipment - check modules first
        if "amulet" in item.modules and item.amulet:
            if self.equipment_slots["amulet"] == item:
                # Unequip - move item back to inventory
                self.equipment_slots["amulet"] = None
                self.inventory[slot] = item  # Keep item in same slot
                self.event_log.append([{"text": f"Unequipped {item.name}", "color": "#ffff00"}])
            else:
                # Swap items
                if self.equipment_slots["amulet"]:
                    old_item = self.equipment_slots["amulet"]
                    self.inventory[slot] = old_item
                    self.event_log.append([{"text": f"Unequipped {old_item.name}", "color": "#ffff00"}])
                else:
                    self.inventory.pop(slot)
                self.equipment_slots["amulet"] = item
                self.event_log.append([{"text": f"Equipped {item.name}", "color": "#00ff00"}])
            return

        if "weapon" in item.modules and item.weapon:
            if self.equipment_slots["weapon"] == item:
                # Unequip
                self.equipment_slots["weapon"] = None 
                self.event_log.append([{"text": f"Unequipped {item.name}", "color": "#ffff00"}])
            else:
                # Equip new
                self.inventory.pop(slot)
                if self.equipment_slots["weapon"]:
                    old_item = self.equipment_slots["weapon"]
                    self.inventory.append(old_item)
                    self.event_log.append([{"text": f"Unequipped {old_item.name}", "color": "#ffff00"}])
                self.equipment_slots["weapon"] = item
                self.event_log.append([{"text": f"Equipped {item.name}", "color": "#00ff00"}])
            return

        if "armor" in item.modules and item.armor:
            if self.equipment_slots["armor"] == item:
                # Unequip
                self.equipment_slots["armor"] = None
                self.event_log.append([{"text": f"Unequipped {item.name}", "color": "#ffff00"}])
            else:
                # Equip new
                self.inventory.pop(slot)
                if self.equipment_slots["armor"]:
                    old_item = self.equipment_slots["armor"]
                    self.inventory.append(old_item)
                    self.event_log.append([{"text": f"Unequipped {old_item.name}", "color": "#ffff00"}])
                self.equipment_slots["armor"] = item
                self.event_log.append([{"text": f"Equipped {item.name}", "color": "#00ff00"}])
            return

    def get_inventory_display(self) -> List[Dict]:
        """Return formatted inventory display with colors and stack counts"""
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
                # Get item description with stats
                slot_text.extend(item.get_description())
            else:
                slot_text.append({"text": "empty", "color": "#666666"})
            lines.append(slot_text)

        # Inventory header 
        lines.append([{"text": "\n=== Inventory ===\n", "color": "#ffff00"}])
        
        # Display each inventory item with stats
        for i, item in enumerate(self.inventory):
            prefix = ">" if i == self.selected_slot else " "
            
            item_parts = [
                {"text": prefix, "color": "#00ff00" if i == self.selected_slot else "#ffffff"},
                {"text": " ", "color": "#ffffff"}
            ]
            item_parts.extend(item.get_description())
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
            item = Item.from_json(item_id)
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
        self.score += container.get('score')
        num_items = randint(1, container['capacity'])
        
        # Award XP based on container type
        xp_gain = 50 if "chest" in tile.get('modules', []) else 20  # Base XP values
        xp_gain = int(xp_gain * self.xp_multiplier)  # Apply level multiplier
        self.xp += xp_gain
        
        # Log XP gain
        self.event_log.append([
            {"text": "Gained ", "color": "#ffff00"},
            {"text": str(xp_gain), "color": "#00ff00"},
            {"text": " XP!", "color": "#ffff00"}
        ])
        
        # Handle potential level up
        if self.check_level_up():
            self.event_log.append([
                {"text": f"Level up! You are now level {self.level}!", "color": "#00ffff"}
            ])
        
        # Handle loot
        for _ in range(num_items):
            item_id = choice(container['loot'])
            item = Item.from_json(item_id)
            self.inventory.append(item)
            self.event_log.append([
                {"text": "Found ", "color": "#00ff00"},
                {"text": f"{item.name} ", "color": item.color},
                {"text": "!", "color": "#ffffff"}
            ])
        self.items_found += 1

    def update_entities(self, old_position):
        walkable_grid = [[1 if tile.get('is_walkable', False) else 0 
                          for tile in row] 
                          for row in self.game_map]
        
        # Block positions
        walkable_grid[old_position[0]][old_position[1]] = 0
        for e in self.entities:
            walkable_grid[e.position[0]][e.position[1]] = 0
        
        for entity in self.entities:
            if not entity.combat:
                continue

            # Only update if entity is visible
            if tuple(entity.position[::-1]) not in self.visible_tiles:
                continue

            # Handle combat first  
            if entity.combat.can_attack(entity.position, self.player_position):
                entity.combat.in_combat = True
                entity.combat.combat_target = tuple(self.player_position)
                self.resolve_combat(entity)
                continue

            # Always try to move if not in attack range
            old_pos = entity.position.copy()
            entity.update(self.player_position, self.generator)
            
            # Update walkability if moved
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
                {"text": f"Exhausted {entity.name} ", "color": "#ff0000"},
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
                    {"text": f"{entity.name} ", "color": "#ff0000"},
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
                    {"text": f"{entity.name} parries your attack!", "color": "#ff0000"}
                ])
            else:
                damage, is_crit = self.calculate_attack_damage(weapon_damage, entity.combat.defense)
                self.stamina -= 1
                entity.hp -= damage
                self.event_log.append([
                    {"text": "You ", "color": "#00ff00"},
                    {"text": "CRIT " if is_crit else "hit ", "color": "#ff8800" if is_crit else "#00ff00"},
                    {"text": f"{entity.name} for {damage}!", "color": "#00ff00"}
                ])

        # Handle death and XP award
        if entity.hp <= 0:
            # Get XP value (with fallback)
            gained_xp = getattr(entity, 'xp_value')
            
            # Award XP
            self.xp += gained_xp
            print(f"Awarded {gained_xp} XP")
            
            self.event_log.append([
                {"text": "Gained ", "color": "#ffff00"},
                {"text": str(gained_xp), "color": "#00ff00"},
                {"text": " XP!", "color": "#ffff00"}
            ])

            # Check for level up
            if self.check_level_up():
                self.event_log.append([
                    {"text": f"Level up! You are now level {self.level}!", "color": "#00ffff"}
                ])

            # Mark position as walkable
            pos = entity.position
            self.game_map[pos[0]][pos[1]]['is_walkable'] = True
            
            # Handle loot drops
            if entity.inventory:
                entity.inventory.generate_drops()
                for item in entity.inventory.items:
                    if item:
                        self.inventory.append(item)
                        self.event_log.append([
                            {"text": f"{entity.char} dropped ", "color": "#ffffff"},
                            {"text": item.name, "color": item.color},
                            {"text": "!", "color": "#ffffff"}
                        ])
            
            self.entities.remove(entity)
            self.event_log.append([
                {"text": f"{entity.char} is defeated!", "color": "#00ff00"}
            ])
            
            # Add score for defeating enemy
            self.score += entity.score_value
            self.enemies_killed += 1
            
        if self.hp <= 0:
            self.event_log.append([{"text": "You have been defeated!", "color": "#ff0000"}])
            return "player_died"  # Add return value for death

    def get_weapon_damage(self) -> int:
        """Calculate total weapon damage including amulet modifiers"""
        base_damage = 1  # Bare hands damage
        if self.equipment_slots["weapon"]:
            weapon = self.equipment_slots["weapon"]
            if weapon.weapon:
                base_damage = weapon.weapon.damage
                
        # Apply amulet modifiers
        if self.equipment_slots["amulet"]:
            amulet = self.equipment_slots["amulet"]
            if amulet.amulet:
                base_damage = int(base_damage * amulet.amulet.damage_mult)
                
        return base_damage

    def get_armor_defense(self) -> int:
        """Calculate total armor defense including amulet modifiers"""
        base_defense = 0
        if self.equipment_slots["armor"]:
            armor = self.equipment_slots["armor"]
            if armor.armor:
                base_defense = armor.armor.defense
                
        # Apply amulet modifiers
        if self.equipment_slots["amulet"]:
            amulet = self.equipment_slots["amulet"]
            if amulet.amulet:
                base_defense = int(base_defense * amulet.amulet.defense_mult)
                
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
        
         # Handle stairs descent
        if tile.get('interactible', {}).get('type') == 'stairs_down':
            if self.can_descend():
                self.descend()
                return True
            else:
                # Not enough XP to descend
                self.event_log.append([
                    {"text": "You need to gain ", "color": "#ffffff"},
                    {"text": f"{int(self.total_dungeon_xp * 0.75 - (self.xp - self.initial_xp))} more XP", "color": "#ffff00"},
                    {"text": " before descending!", "color": "#ffffff"}
                ])
                return True
            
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

    def get_xp_requirement(self, level: int) -> int:
        """Calculate XP needed for given level"""
        if level == 2:
            return 100
        return 100 + 50 * (level - 2)

    def check_level_up(self) -> bool:
        """Check and process level up if applicable"""
        if self.xp >= self.xp_for_next_level:
            self.level += 1
            # Add score for level up
            self.score += 300
            if self.level_up_pattern == "stamina":
                self.max_stamina += 1
                self.stamina = self.max_stamina
                self.level_up_pattern = "hp"
            else:
                self.max_hp += 5
                self.hp = self.max_hp
                self.level_up_pattern = "stamina"
            self.xp_for_next_level = self.get_xp_requirement(self.level + 1)
            return True
        return False

    def can_descend(self) -> bool:
        """Check if player can descend to next level"""
        available_xp = self.xp - self.initial_xp
        required_xp = self.total_dungeon_xp * 0.75
        return available_xp >= required_xp
    
    def descend(self):
        """Handle descent to next dungeon level"""
        # Add score for clearing level
        self.score += 1000
        # Generate new dungeon with increased difficulty
        self.event_log.append([
            {"text": "You descend deeper into the dungeon...", "color": "#00ffff"}
        ])
        

        old_width = len(self.game_map[0])
        old_height = len(self.game_map)
        
        self.dungeon_level += 1
        self.initial_xp = self.xp

        # Generate new dungeon
        self.generator, self.game_map, self.entities, self.player_position, self.total_dungeon_xp = generate_dungeon(
            width=old_width,
            height=old_height,
            dungeon_level=self.dungeon_level
        )

        # Place player
        self.tile_under_player = self.game_map[self.player_position[0]][self.player_position[1]].copy()
        self.game_map[self.player_position[0]][self.player_position[1]] = {"char": "@", "color": "yellow"}
        self.levels_cleared += 1
        return True
    
    # DEBUG FUNCTIONS-----------------------------------------

    def debug_spawn_stairs(self) -> bool:
        """Debug: Spawn stairs down near player"""
        # Find valid position near player
        for dy in [-1, 0, 1]:
            for dx in [-1, 0, 1]:
                y = self.player_position[0] + dy
                x = self.player_position[1] + dx
                
                # Skip player's own position
                if dx == 0 and dy == 0:
                    continue
                    
                # Check bounds
                if not (0 <= y < len(self.game_map) and 0 <= x < len(self.game_map[0])):
                    continue

                # Create stairs tile
                stairs_tile = tiles.get("stairs_down").to_dict()
                stairs_tile["is_walkable"] = True
                stairs_tile["is_transparent"] = True
                stairs_tile["modules"] = ["interactible"]
                
                # Place stairs
                self.game_map[y][x] = stairs_tile
                self.event_log.append([
                    {"text": "DEBUG: ", "color": "#ff00ff"},
                    {"text": "Spawned stairs at ", "color": "#ffffff"},
                    {"text": f"({x}, {y})", "color": "#00ff00"}
                ])
                return True
        return False

    def debug_grant_xp(self) -> None:
        """Debug: Grant XP needed for descent"""
        needed_xp = 1000
        if needed_xp > 0:
            self.xp += needed_xp
            self.event_log.append([
                {"text": "DEBUG: ", "color": "#ff00ff"},
                {"text": "Granted ", "color": "#ffffff"},
                {"text": str(needed_xp), "color": "#00ff00"},
                {"text": " XP", "color": "#ffffff"}
            ])
            # Check for level ups
            while self.check_level_up():
                pass

    def debug_spawn_entity(self) -> bool:
        """Debug: Spawn random entity near player"""
        # Get random entity type
        entity_types = ["goblin", "guard", "knight"]
        entity_type = choice(entity_types)
        
        # Find valid position near player
        for dy in [-1, 0, 1]:
            for dx in [-1, 0, 1]:
                y = self.player_position[0] + dy
                x = self.player_position[1] + dx
                
                # Skip player's own position
                if dx == 0 and dy == 0:
                    continue
                    
                # Check bounds
                if not (0 <= y < len(self.game_map) and 
                    0 <= x < len(self.game_map[0])):
                    continue
                    
                # Check if position is walkable
                if not self.game_map[y][x].get('is_walkable', False):
                    continue
                    
                # Create and add entity
                entity = Entity(
                    id=entity_type,
                    char="?",  # Will be overridden by JSON
                    color="white",  # Will be overridden by JSON 
                    position=[y, x],
                    modules=["combat", "inventory"]
                )
                
                self.entities.append(entity)
                
                # Update walkability
                self.game_map[y][x]['is_walkable'] = False
                
                self.event_log.append([
                    {"text": "DEBUG: ", "color": "#ff00ff"},
                    {"text": "Spawned ", "color": "#ffffff"},
                    {"text": entity_type, "color": "#00ff00"},
                    {"text": f" at ({x}, {y})", "color": "#ffffff"}
                ])
                return True
                
        return False
    
    def debug_spawn_chest(self) -> bool:
        """Debug: Spawn chest near player"""
        # Find valid position near player
        for dy in [-1, 0, 1]:
            for dx in [-1, 0, 1]:
                y = self.player_position[0] + dy
                x = self.player_position[1] + dx
                
                # Skip player's own position
                if dx == 0 and dy == 0:
                    continue
                    
                # Check bounds
                if not (0 <= y < len(self.game_map) and 
                    0 <= x < len(self.game_map[0])):
                    continue
                    
                # Check if position is walkable
                if not self.game_map[y][x].get('is_walkable', False):
                    continue

                # Create chest tile
                chest = tiles.get("chest")
                self.game_map[y][x] = {
                    "char": chest.char,
                    "color": chest.colour,
                    "is_walkable": False,
                    "modules": chest.modules,
                    "breakable": {
                        "hits_to_break": chest.breakable.hits_to_break,
                        "current_hits": 0
                    },
                    "container": {
                        "capacity": chest.container.capacity,
                        "loot": chest.container.loot,
                        "score": chest.container.score
                    }
                }

                self.event_log.append([
                    {"text": "DEBUG: ", "color": "#ff00ff"},
                    {"text": "Spawned chest at ", "color": "#ffffff"},
                    {"text": f"({x}, {y})", "color": "#00ff00"}
                ])
                return True
        return False

    #---------------------------------------------------------

    def to_json(self) -> dict:
        return {
            'user_id': self.user_id,
            'game_id': self.game_id,  # Include game_id in serialization
            'player_name': self.player_name,
            'dungeon_level': self.dungeon_level,
            'player_position': self.player_position,
            'player_stats': {
                'hp': self.hp,
                'max_hp': self.max_hp,
                'stamina': self.stamina, 
                'max_stamina': self.max_stamina,
                'xp': self.xp,
                'level': self.level
            },
            'game_stats': {
                'play_time': time() - self.start_time,
                'turns': self.turns,
                'levels_cleared': self.levels_cleared,
                'enemies_killed': self.enemies_killed,
                'items_found': self.items_found,
                'score': self.score
            },
            'inventory': [item.to_json() for item in self.inventory],
            'equipment': {
                slot: item.to_json() if item is not None else None 
                for slot, item in self.equipment_slots.items()
            },
            'game_map': self.game_map,
            'entities': [entity.to_json() for entity in self.entities]
        }

    @classmethod 
    def from_json(cls, data: dict) -> 'GameSession':
        session = cls(data['user_id'], data['game_id'], data['player_name'])
        
        # Restore game map and rebuild dungeon generator state
        session.game_map = data['game_map']
        
        # Reconstruct dungeon generator's internal grid from game map
        for y in range(len(session.game_map)):
            for x in range(len(session.game_map[0])):
                tile = session.game_map[y][x]
                if tile.get('is_walkable', False):
                    session.generator.grid[x][y] = FLOOR
                else:
                    session.generator.grid[x][y] = WALL
                    
        # Now restore entities with proper navigation
        session.entities = [Entity.from_json(entity) for entity in data['entities']]
        
        # Rebuild navigation graphs with reconstructed generator
        for entity in session.entities:
            if entity.combat:
                entity.construct_nav_graph(session.generator)
                entity.path_cache.clear() # Clear any stale paths
                
        # Mark entity positions as unwalkable
        for entity in session.entities:
            if entity.position:
                y, x = entity.position
                session.game_map[y][x]['is_walkable'] = False
        
        # Restore stats
        session.dungeon_level = data['dungeon_level']
        session.player_position = data['player_position']
        
        player_stats = data['player_stats']
        session.hp = player_stats['hp']
        session.max_hp = player_stats['max_hp'] 
        session.stamina = player_stats['stamina']
        session.max_stamina = player_stats['max_stamina']
        session.xp = player_stats['xp']
        session.level = player_stats['level']
        
        # Restore game statistics
        game_stats = data['game_stats']
        session.start_time = time() - game_stats['play_time']
        session.turns = game_stats['turns']
        session.levels_cleared = game_stats['levels_cleared']
        session.enemies_killed = game_stats['enemies_killed']
        session.items_found = game_stats['items_found']
        session.score = game_stats['score']
        
        # Restore inventory and equipment
        session.inventory = [Item.from_json(item["id"]) for item in data['inventory']]
        session.equipment_slots = {
            slot: Item.from_json(item["id"]) if item is not None else None
            for slot, item in data['equipment'].items()
        }
        
        # Restore map and entities
        session.game_map = data['game_map']
        session.entities = [Entity.from_json(entity) for entity in data['entities']]
        
        # Rebuild navigation graphs for all entities
        for entity in session.entities:
            if entity.combat:  # Only rebuild for combat entities
                entity.construct_nav_graph(session.generator)

        return session

    def compute_los(self):
        """Compute what tiles are visible from player position using symmetric shadowcasting"""
        self.visible_tiles.clear()
        
        def blocks_light(x: int, y: int) -> bool:
            if not (0 <= x < len(self.game_map[0]) and 0 <= y < len(self.game_map)):
                return True
            # Check inner wall squares for more accurate visibility
            tile = self.game_map[y][x]
            return not tile.get('is_transparent', True)
        
        def set_visible(x: int, y: int):
            if not (0 <= x < len(self.game_map[0]) and 0 <= y < len(self.game_map)):
                return
            self.visible_tiles.add((x,y))
            self.discovered_tiles.add((x,y))
            
        def get_distance(x: int, y: int) -> int:
            # Use Euclidean distance for circular FOV
            return int((x * x + y * y) ** 0.5)

        px, py = self.player_position[1], self.player_position[0]
        set_visible(px, py)

        for octant in range(8):
            cast_light(px, py, 1, 1.0, 0.0, self.los_range,
                      blocks_light, set_visible, get_distance, octant)

def cast_light(cx: int, cy: int, row: int, start: float, end: float, radius: int, blocks_light, set_visible, get_distance, octant: int):
    """Cast light in an octant using symmetric shadow casting with wall beveling"""
    if start < end:
        return

    radius_squared = radius * radius
    for j in range(row, radius + 1):
        dx, dy = -j - 1, -j
        blocked = False
        
        while dx <= 0:
            dx += 1
            
            # Translate coordinates to map space
            mapx, mapy = cx, cy
            match octant:
                case 0: mapx, mapy = cx + dx, cy - dy
                case 1: mapx, mapy = cx + dy, cy - dx 
                case 2: mapx, mapy = cx + dy, cy + dx
                case 3: mapx, mapy = cx + dx, cy + dy
                case 4: mapx, mapy = cx - dx, cy + dy
                case 5: mapx, mapy = cx - dy, cy + dx
                case 6: mapx, mapy = cx - dy, cy - dx
                case 7: mapx, mapy = cx - dx, cy - dy

            # Calculate slopes
            left_slope = (dx - 0.5) / (dy + 0.5)
            right_slope = (dx + 0.5) / (dy - 0.5)
            
            if start < right_slope:
                continue
            elif end > left_slope:
                break
            else:
                # Check if point is within radius
                if dx*dx + dy*dy < radius_squared:
                    is_opaque = blocks_light(mapx, mapy)
                    set_visible(mapx, mapy)

                if blocked:
                    if blocks_light(mapx, mapy):
                        new_start = right_slope
                        continue
                    else:
                        blocked = False
                        start = new_start
                else:
                    if blocks_light(mapx, mapy) and j < radius:
                        blocked = True
                        cast_light(cx, cy, j + 1, start, left_slope, radius,
                                 blocks_light, set_visible, get_distance, octant)
                        new_start = right_slope

        if blocked:
            break

def generate_dungeon(width: int, height: int, dungeon_level: int = 1, params: dict = None) -> Tuple[dungeonGenerator, List[List[Dict]], List[Entity], Tuple[int, int], float]:
    """
    Generate a dungeon with rooms, corridors, loot containers and enemies.
    
    Args:
        width: Dungeon width
        height: Dungeon height
        dungeon_level: Current depth level of dungeon (affects difficulty)
        params: Optional dictionary of generation parameters:
            - min_room_size: Minimum room dimension 
            - max_room_size: Maximum room dimension 
            - max_large_room_size: Maximum large room dimension
            - room_step: Room size increment 
            - room_margin: Space between rooms 
            - room_attempts: Number of room placement attempts 
            - large_room_attempts: Attempts for large rooms 
            - corridor_mode: Corridor generation mode 
            - door_chance: Extra door chance % 
            - prune_amount: % of dead ends to remove 
            - num_chests: Number of chests to place 
            - num_barrels: Number of barrels to place 
            - container_spacing: Minimum tiles between containers 
            - num_enemies: Number of enemies to place 
            - enemy_spacing: Minimum tiles between enemies 
            - enemy_types: List of enemy types to spawn

    Returns:
        Tuple containing:
        - dungeonGenerator instance
        - Decorated game map
        - List of placed entities
        - Player starting position (y, x)
    """
    # Set default parameters
    default_params = {
        "min_room_size": 10,
        "max_room_size": 26,
        "max_large_room_size": 60,
        "room_step": 1,
        "room_margin": 1,
        "room_attempts": 80,
        "large_room_attempts": 1000,
        "corridor_mode": 'r',
        "door_chance": 40,
        "prune_amount": 70,
        "num_chests": 20,
        "num_barrels": 40,
        "container_spacing": 5,
        "num_enemies": 5 + dungeon_level * 2,  # More enemies per level
        "enemy_spacing": 8,
        "enemy_types": ["goblin", "guard", "knight"],
        "xp_multiplier": 1 + (dungeon_level - 1) * 0.3  # 30% more XP per level #TODO: CHECK THIS
    }
    
    if params:
        default_params.update(params)
    p = default_params

    # Initialize tile mapping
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

    # Create dungeon generator
    generator = dungeonGenerator(height, width)

    # Generate rooms
    generator.placeRandomRooms(p["min_room_size"], p["max_room_size"], 
                             p["room_step"], p["room_margin"], p["room_attempts"])
    generator.placeRandomRooms(p["min_room_size"], p["max_large_room_size"], 
                             p["room_step"], p["room_margin"], p["large_room_attempts"])

    # Generate corridors
    x, y = generator.findEmptySpace(3)
    while x:
        generator.generateCorridors(p["corridor_mode"], x, y)
        x, y = generator.findEmptySpace(3)

    # Connect rooms and handle isolated areas
    generator.connectAllRooms(p["door_chance"])
    unconnected = generator.findUnconnectedAreas()
    generator.joinUnconnectedAreas(unconnected)
    generator.pruneDeadends(p["prune_amount"])
    generator.placeWalls()

    # Convert to game map format
    game_map = []
    floor_tile = tiles.get("floor").to_dict()
    for y in range(height):
        row = []
        for x in range(width):
            tile = generator.grid[x][y]
            if tile == FLOOR:
                row.append(floor_tile.copy())
            else:
                row.append(tile_mapping.get(tile, {"char": " ", "color": "black", "is_walkable": False}).copy())
        game_map.append(row)

    # Set up dungeon decorator
    decorator = DungeonDecorator(generator)
    set_game_map(game_map)  # Give entities access to map

    # Place containers with XP values using p instead of params
    chest_xp = 50 * p["xp_multiplier"]
    barrel_xp = 20 * p["xp_multiplier"]
    decorator.place_containers(
        game_map,
        num_chests=p["num_chests"],
        num_barrels=p["num_barrels"],
        min_distance=p["container_spacing"]
    )

    # Place enemies
    entities = decorator.place_enemies(
        num_enemies=p["num_enemies"],
        min_distance=p["enemy_spacing"],
        enemy_types=p["enemy_types"],
        dungeon_level=dungeon_level  # Pass dungeon level
    )

    # Calculate total possible XP:
    total_xp = sum([e.xp_value for e in entities]) + (p["num_chests"] * chest_xp) + (p["num_barrels"] * barrel_xp * 0.3)  # 30% chance of XP from barrels

    # Determine player start position
    first_room = generator.rooms[0]
    player_pos = [first_room.y + 1, first_room.x + 1]

    return generator, game_map, entities, player_pos, total_xp