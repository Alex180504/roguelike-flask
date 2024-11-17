# items.py
import json
from dataclasses import dataclass
from typing import Dict, List, Optional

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

class Item:
    @staticmethod
    def from_json(item_id: str) -> "Item":
        """Load item from JSON by ID with all attributes"""
        with open("data/items.json") as f:
            data = json.load(f)
            item_data = data[item_id]
            
            # Create item with basic attributes
            item = Item(
                id=item_id,
                name=item_data['name'],
                modules=item_data['modules'],
                color=item_data.get('color', '#ffffff'),
                char=item_data['char']
            )
            
            # Initialize components
            if 'weapon' in item.modules:
                weapon_data = item_data['weapon']
                item.weapon = WeaponComponent(
                    weapon_type=weapon_data['type'],
                    damage=weapon_data['damage'],
                    crit_damage=weapon_data['crit_damage'],
                    crit_chance=weapon_data['crit_chance']
                )
                
            if 'armor' in item.modules:
                armor_data = item_data['armor']
                item.armor = ArmorComponent(
                    armor_type=armor_data['type'],
                    defense=armor_data['defense'],
                    durability=armor_data['durability']
                )
                
            return item
        
    def __init__(self, id: str, name: str, modules: List[str], color: str = "#ffffff", char: str = "?"):
        self.id = id
        self.name = name
        self.modules = modules
        self.weapon: Optional[WeaponComponent] = None
        self.armor: Optional[ArmorComponent] = None
        self.color = color
        self.char = char

    def __str__(self) -> str:
        parts = [self.name]
        if self.weapon:
            parts.append(f"Type: {self.weapon.weapon_type}, Damage: {self.weapon.damage}")
        if self.armor:
            parts.append(f"Defense: {self.armor.defense}")
        return " - ".join(parts)