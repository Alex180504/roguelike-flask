# items.py
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Union

@dataclass
class WeaponComponent:
    weapon_type: str    # Unused for now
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
    armor_type: str    # Unused for now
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
    hp_mod: int = 0
    defense_mod: int = 0
    damage_mod: int = 0
    crit_rate_mod: int = 0
    stamina_mod: int = 0
    duration: int = 0  # Number of turns effect lasts (0 = permanent)
    
    def to_dict(self) -> Dict:
        return {
            "hp_mod": self.hp_mod,
            "defense_mod": self.defense_mod,
            "damage_mod": self.damage_mod,
            "crit_rate_mod": self.crit_rate_mod,
            "stamina_mod": self.stamina_mod,
            "duration": self.duration
        }

@dataclass
class AmuletComponent:
    name: str
    hp_mult: float = 1.0
    stamina_mult: float = 1.0
    damage_mult: float = 1.0
    defense_mult: float = 1.0
    crit_chance_mult: float = 1.0
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "hp_mult": self.hp_mult,
            "stamina_mult": self.stamina_mult,
            "damage_mult": self.damage_mult,
            "defense_mult": self.defense_mult,
            "crit_chance_mult": self.crit_chance_mult
        }

class Item:
    def __init__(self, id: str, name: str, modules: List[str], color: str = "#ffffff", char: str = "?"):
        self.id = id
        self.name = name 
        self.modules = modules
        self.weapon: Optional[WeaponComponent] = None
        self.armor: Optional[ArmorComponent] = None
        self.consumable: Optional[ConsumableComponent] = None
        self.amulet: Optional[AmuletComponent] = None
        self.color = color
        self.char = char
        
        self._init_from_json()
        
    def _init_from_json(self):
        """Load item data from JSON"""
        with open("data/items.json") as f:
            data = json.load(f)
            if self.id not in data:
                return
                
            item_data = data[self.id]
            self.name = item_data.get('name', self.name)
            self.color = item_data.get('color', self.color)
            self.char = item_data.get('char', self.char)
            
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
                
            if 'consumable' in self.modules:
                consumable_data = item_data['consumable']
                self.consumable = ConsumableComponent(
                    hp_mod=consumable_data.get('hp_mod', 0),
                    defense_mod=consumable_data.get('defense_mod', 0),
                    damage_mod=consumable_data.get('damage_mod', 0),
                    crit_rate_mod=consumable_data.get('crit_rate_mod', 0),
                    stamina_mod=consumable_data.get('stamina_mod', 0),
                    duration=consumable_data.get('duration', 0)
                )

            if 'amulet' in self.modules:
                amulet_data = item_data['amulet']
                self.amulet = AmuletComponent(
                    name=amulet_data['name'],
                    hp_mult=amulet_data.get('hp_mult', 1.0),
                    stamina_mult=amulet_data.get('stamina_mult', 1.0),
                    damage_mult=amulet_data.get('damage_mult', 1.0),
                    defense_mult=amulet_data.get('defense_mult', 1.0),
                    crit_chance_mult=amulet_data.get('crit_chance_mult', 1.0)
                )

    def to_dict(self) -> Dict:
        """Convert item to dictionary for serialization"""
        data = {
            "id": self.id,
            "name": self.name,
            "color": self.color,
            "char": self.char,
            "modules": self.modules
        }
        
        if self.weapon:
            data["weapon"] = self.weapon.to_dict()
        if self.armor:
            data["armor"] = self.armor.to_dict()
        if self.consumable:
            data["consumable"] = self.consumable.to_dict()
        if self.amulet:
            data["amulet"] = self.amulet.to_dict()
            
        return data
    
    def to_json(self) -> Dict:
        """Convert item to JSON-serializable dict"""
        data = {
            "id": self.id,
            "name": self.name,
            "color": self.color, 
            "char": self.char,
            "modules": self.modules
        }
        
        if self.weapon:
            data["weapon"] = self.weapon.to_dict()
        if self.armor:
            data["armor"] = self.armor.to_dict()
        if self.consumable:
            data["consumable"] = self.consumable.to_dict()
        if self.amulet:
            data["amulet"] = self.amulet.to_dict()
            
        return data

    @classmethod
    def from_json(cls, id: str) -> 'Item':
        """Create an item from JSON data"""
        with open("data/items.json") as f:
            data = json.load(f)
            if id not in data:
                return cls(id=id, name="", modules=[])
                
            item_data = data[id]
            # Create item with core attributes
            item = cls(
                id=id,
                name=item_data.get('name', id),
                modules=item_data.get('modules', []),
                color=item_data.get('color', '#ffffff'),
                char=item_data.get('char', '?')
            )
            
            # Initialize components based on modules
            if 'weapon' in item.modules and 'weapon' in item_data:
                weapon_data = item_data['weapon']
                item.weapon = WeaponComponent(
                    weapon_type=weapon_data['type'],
                    damage=weapon_data['damage'],
                    crit_damage=weapon_data['crit_damage'],
                    crit_chance=weapon_data['crit_chance']
                )
                
            if 'armor' in item.modules and 'armor' in item_data:
                armor_data = item_data['armor']
                item.armor = ArmorComponent(
                    armor_type=armor_data['type'],
                    defense=armor_data['defense'],
                    durability=armor_data['durability']
                )
                
            if 'consumable' in item.modules and 'consumable' in item_data:
                consumable_data = item_data['consumable']
                item.consumable = ConsumableComponent(
                    hp_mod=consumable_data.get('hp_mod', 0),
                    defense_mod=consumable_data.get('defense_mod', 0),
                    damage_mod=consumable_data.get('damage_mod', 0),
                    crit_rate_mod=consumable_data.get('crit_rate_mod', 0),
                    stamina_mod=consumable_data.get('stamina_mod', 0),
                    duration=consumable_data.get('duration', 0)
                )
                
            if 'amulet' in item.modules and 'amulet' in item_data:
                amulet_data = item_data['amulet']
                item.amulet = AmuletComponent(
                    name=amulet_data['name'],
                    hp_mult=amulet_data.get('hp_mult', 1.0),
                    stamina_mult=amulet_data.get('stamina_mult', 1.0),
                    damage_mult=amulet_data.get('damage_mult', 1.0),
                    defense_mult=amulet_data.get('defense_mult', 1.0),
                    crit_chance_mult=amulet_data.get('crit_chance_mult', 1.0)
                )
                
            return item

    def get_description(self) -> List[Dict]:
        """Return colored item description including modifiers"""
        parts = [
            {"text": self.name, "color": self.color}
        ]
        
        # Add weapon stats
        if self.weapon:
            parts.append({"text": f" - DMG: {self.weapon.damage}", "color": "red"})
            if self.weapon.crit_chance > 0:
                parts.append({"text": f", CRIT: {self.weapon.crit_chance}%", "color": "#ffff00"})
        
        # Add armor stats        
        if self.armor:
            parts.append({"text": f" - DEF: {self.armor.defense}", "color": "#00ffff"})
        
        # Add consumable effects
        if self.consumable:
            effects = []
            if self.consumable.hp_mod:
                effects.append({"text": f"HP: +{self.consumable.hp_mod}", "color": "#00ff00"})
            if self.consumable.stamina_mod:
                effects.append({"text": f"STA: +{self.consumable.stamina_mod}", "color": "orange"})
            if self.consumable.defense_mod:
                effects.append({"text": f"DEF: +{self.consumable.defense_mod}", "color": "#00ffff"})
            if self.consumable.damage_mod:
                effects.append({"text": f"DMG: +{self.consumable.damage_mod}", "color": "red"})
            if self.consumable.crit_rate_mod:
                effects.append({"text": f"CRIT: +{self.consumable.crit_rate_mod}%", "color": "#ffff00"})
            
            if effects:
                parts.append({"text": " - ", "color": "#ffffff"})
                for i, effect in enumerate(effects):
                    if i > 0:
                        parts.append({"text": ", ", "color": "#ffffff"})
                    parts.append(effect)
                    
            if self.consumable.duration:
                parts.append({"text": f" ({self.consumable.duration} turns)", "color": "#808080"})
                
        # Add amulet modifiers
        if self.amulet:
            modifiers = []
            if self.amulet.hp_mult > 1:
                modifiers.append({"text": f"HP: +{int((self.amulet.hp_mult-1)*100)}%", "color": "#00ff00"})
            if self.amulet.stamina_mult > 1:
                modifiers.append({"text": f"STA: +{int((self.amulet.stamina_mult-1)*100)}%", "color": "orange"})
            if self.amulet.damage_mult > 1:
                modifiers.append({"text": f"DMG: +{int((self.amulet.damage_mult-1)*100)}%", "color": "red"})
            if self.amulet.defense_mult > 1:
                modifiers.append({"text": f"DEF: +{int((self.amulet.defense_mult-1)*100)}%", "color": "#00ffff"})
                
            if modifiers:
                parts.append({"text": " - ", "color": "#ffffff"})
                for i, modifier in enumerate(modifiers):
                    if i > 0:
                        parts.append({"text": ", ", "color": "#ffffff"})
                    parts.append(modifier)
                    
        return parts