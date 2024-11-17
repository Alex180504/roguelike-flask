from dataclasses import dataclass
import json
from typing import List, Optional, Dict
from logic.items import Item

# Global tile registry
tiles = {}  # ID -> Tile object mapping
tile_ids = {}  # Name -> ID mapping

@dataclass
class ContainerComponent:
    capacity: int
    loot: List[str]

@dataclass 
class BreakableComponent:
    hits_to_break: int
    current_hits: int = 0

class Tile:
    def __init__(self, id: str, char: str, colour: str, modules: List[str]):
        self.id = id
        self.char = char
        self.colour = colour
        self.modules = modules
        
        # Optional components
        self.container: Optional[ContainerComponent] = None
        self.breakable: Optional[BreakableComponent] = None
        
        # Properties initialized from JSON
        self.is_walkable = False
        self.is_interactable = False
        self.is_transparent = True
        
        self._init_from_json()
        
    def _init_from_json(self):
        with open("data/tiles.json") as f:
            data = json.load(f)
            tile_data = data[self.id]
            
            # Core properties
            self.is_walkable = tile_data['is_walkable']
            self.is_interactable = tile_data['is_interactable']
            self.is_transparent = tile_data['is_transparent']
            
            # Optional components
            if 'breakable' in self.modules and 'breakable' in tile_data:
                breakable_data = tile_data['breakable']
                self.breakable = BreakableComponent(
                    hits_to_break=breakable_data['hits_to_break'],
                    current_hits=0
                )
                
            if 'container' in self.modules:
                container_data = tile_data['container']
                self.container = ContainerComponent(
                    capacity=container_data['capacity'],
                    loot=container_data['loot']
                )
    
    def __str__(self):
        return f"Tile(id={self.id}, char='{self.char}')"

def init_tiles():
    """Initialize tile registry from tiles.json"""
    global tiles, tile_ids
    tiles.clear()
    tile_ids.clear()
    
    with open("data/tiles.json") as f:
        data = json.load(f)
        for tile_name, tile_data in data.items():
            # Create new Tile object with name as ID
            tile = Tile(
                id=tile_name,  # Use tile_name instead of id field
                char=tile_data['char'],
                colour=tile_data['colour'],
                modules=tile_data.get('modules', [])
            )
            # Store in registries
            tiles[tile_name] = tile
            tile_ids[tile_name] = tile_name

# Initialize tiles on module import
init_tiles()