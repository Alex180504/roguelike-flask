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

class Item:
    def to_json(self) -> Dict:
        """Convert item to JSON-serializable dict"""
        data = {
            "id": self.id,
            "name": self.name,
            "modules": self.modules,
            "color": self.color,
            "char": self.char
        }
        if self.weapon:
            data["weapon"] = self.weapon.to_dict()
        if self.armor:
            data["armor"] = self.armor.to_dict()
        return data

    @classmethod
    def from_json(cls, data: Union[str, Dict]) -> 'Item':
        """Create item from JSON data or item ID"""
        if isinstance(data, str):
            # Existing from_json implementation for loading from ID
            return cls._from_id(data)
        
        # Create from serialized data
        item = cls(
            id=data['id'],
            name=data['name'],
            modules=data['modules'],
            color=data.get('color', '#ffffff'),
            char=data['char']
        )
        
        if 'weapon' in data:
            item.weapon = WeaponComponent(**data['weapon'])
        if 'armor' in data:
            item.armor = ArmorComponent(**data['armor'])
            
        return item

    @staticmethod
    def _from_id(item_id: str) -> 'Item':
        """Load item from JSON file by ID"""
        # Move existing from_json implementation here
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