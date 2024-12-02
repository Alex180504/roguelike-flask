# items.py
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Union

@dataclass
class WeaponComponent:
    weapon_type: str
    damage: int
    crit_damage: int
    crit_chance: float

    def to_dict(self) -> Dict:
        return {
            "type": self.weapon_type,
            "damage": self.damage,
            "crit_damage": self.crit_damage,
            "crit_chance": self.crit_chance
        }

@dataclass 
class ArmorComponent:
    armor_type: str
    defense: int
    durability: int

    def to_dict(self) -> Dict:
        return {
            "type": self.armor_type,
            "defense": self.defense,
            "durability": self.durability
        }

@dataclass
class ConsumableComponent:
    modifiers: Dict[str, int]  # Stats to modify: hp, def, crit_rate, stamina, damage
    duration: int = 0  # Number of turns effect lasts (0 = permanent)
    consumed: bool = False
    
    def to_dict(self) -> Dict:
        return {
            "modifiers": self.modifiers,
            "duration": self.duration
        }

class Item:
    def __init__(self, id: str, name: str, modules: List[str], color: str = "#ffffff", char: str = "?"):
        self.id = id
        self.name = name 
        self.modules = modules
        self.weapon: Optional[WeaponComponent] = None
        self.armor: Optional[ArmorComponent] = None
        self.consumable: Optional[ConsumableComponent] = None
        self.color = color
        self.char = char

    @staticmethod 
    def from_json(data: Union[str, Dict]) -> 'Item':
        """Load item from JSON data or item ID"""
        if isinstance(data, str):
            # If given a string ID, load from items.json
            with open("data/items.json") as f:
                items_data = json.load(f)
                if data not in items_data:
                    raise ValueError(f"No item data for ID: {data}")
                item_data = items_data[data]
                item_data['id'] = data  # Add ID to data
                return Item._from_data(item_data)
        else:
            # If given JSON data directly
            return Item._from_data(data)

    @staticmethod
    def _from_data(data: Dict) -> 'Item':
        """Create item from JSON data dictionary"""
        item = Item(
            id=data['id'],
            name=data['name'],
            modules=data['modules'],
            color=data.get('color', '#ffffff'),
            char=data['char']
        )
        
        # Initialize weapon component
        if 'weapon' in item.modules and 'weapon' in data:
            weapon_data = data['weapon']
            item.weapon = WeaponComponent(
                weapon_type=weapon_data['type'],
                damage=weapon_data['damage'],
                crit_damage=weapon_data['crit_damage'],
                crit_chance=weapon_data['crit_chance']
            )
            
        # Initialize armor component    
        if 'armor' in item.modules and 'armor' in data:
            armor_data = data['armor']
            item.armor = ArmorComponent(
                armor_type=armor_data['type'],
                defense=armor_data['defense'],
                durability=armor_data['durability']
            )

        # Initialize consumable component
        if 'consumable' in item.modules and 'consumable' in data:
            consumable_data = data['consumable']
            item.consumable = ConsumableComponent(
                modifiers=consumable_data['modifiers'],
                duration=consumable_data.get('duration', 0)
            )
            
        return item

    def to_json(self) -> Dict:
        """Convert item to JSON-serializable dict"""
        return {
            "id": self.id,
            "name": self.name,
            "modules": self.modules,
            "color": self.color,
            "char": self.char,
            "weapon": self.weapon.to_dict() if self.weapon else None,
            "armor": self.armor.to_dict() if self.armor else None,
            "consumable": self.consumable.to_dict() if self.consumable else None
        }

    def __str__(self) -> str:
        parts = [self.name]
        if self.weapon:
            parts.append(f"Type: {self.weapon.weapon_type}, Damage: {self.weapon.damage}")
        if self.armor:
            parts.append(f"Defense: {self.armor.defense}")
        return " - ".join(parts)