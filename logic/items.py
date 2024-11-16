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

@dataclass 
class ArmorComponent:
    armor_type: str
    defense: int
    durability: int

class Item:
    def __init__(self, id: str, name: str, modules: List[str]):
        self.id = id
        self.name = name
        self.modules = modules
        self.weapon: Optional[WeaponComponent] = None
        self.armor: Optional[ArmorComponent] = None
        self.color = "#ffffff"  # Default white
        self._init_from_json()
        
    def _init_from_json(self):
        with open("data/items.json") as f:
            data = json.load(f)
            item_data = data[self.id]
            self.name = item_data['name']
            self.char = item_data['char']
            #self.color = item_data['color']
            self.color = item_data.get('color', '#ffffff')
            
            # Initialize components based on modules
            if 'weapon' in self.modules:
                weapon_data = item_data['weapon']
                self.weapon = WeaponComponent(
                    weapon_type=weapon_data['type'],
                    damage=weapon_data['damage'],
                    crit_damage=weapon_data['crit_damage'],
                    crit_chance=weapon_data['crit_chance']
                )
                
            if 'armor' in self.modules:
                armor_data = item_data['armor']
                self.armor = ArmorComponent(
                    armor_type=armor_data['type'],
                    defense=armor_data['defense'],
                    durability=armor_data['durability']
                )

    def __str__(self) -> str:
        parts = [self.name]
        if self.weapon:
            parts.append(f"Type: {self.weapon.weapon_type}, Damage: {self.weapon.damage}")
        if self.armor:
            parts.append(f"Defense: {self.armor.defense}")
        return " - ".join(parts)