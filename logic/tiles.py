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
    score: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "capacity": self.capacity,
            "loot": self.loot,
            "score": self.score
        }

@dataclass 
class BreakableComponent:
    hits_to_break: int
    current_hits: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "hits_to_break": self.hits_to_break,
            "current_hits": self.current_hits
        }

@dataclass
class InteractibleComponent:
    type: str = ''  # Type of interaction (stairs_up, stairs_down, etc)
    transforms_to: str = ''  # ID of tile to transform into
    
    def to_dict(self) -> Dict:
        return {
            "type": self.type,
            "transforms_to": self.transforms_to
        }

class Tile:
    def __init__(self, id: str, char: str, colour: str, modules: List[str]):
        self.id = id
        self.char = char
        self.colour = colour
        self.modules = modules
        
        # Optional components
        self.container: Optional[ContainerComponent] = None
        self.breakable: Optional[BreakableComponent] = None
        self.interactible: Optional[InteractibleComponent] = None

        
        # Properties initialized from JSON
        self.is_walkable = False
        self.is_transparent = True
        
        self._init_from_json()  # Todo: merge init with from_json
        
    @staticmethod
    def from_json(tile_id: str) -> "Tile":
        """Load tile from JSON by ID with all attributes"""
        with open("data/tiles.json") as f:
            data = json.load(f)
            tile_data = data[tile_id]
            
            # Create tile with basic attributes
            tile = Tile(
                id=tile_id,
                char=tile_data['char'],
                colour=tile_data['colour'],
                modules=tile_data.get('modules', [])
            )
            
            # Core properties
            tile.is_walkable = tile_data['is_walkable']
            tile.is_transparent = tile_data['is_transparent']
            
            # Optional components
            if 'breakable' in tile.modules and 'breakable' in tile_data:
                breakable_data = tile_data['breakable']
                tile.breakable = BreakableComponent(
                    hits_to_break=breakable_data['hits_to_break']
                )
                
            if 'container' in tile.modules:
                container_data = tile_data['container']
                tile.container = ContainerComponent(
                    capacity=container_data['capacity'],
                    loot=container_data['loot'],
                    score=container_data.get('score', 0)
                )
            
            if 'interactible' in tile.modules and 'interactible' in tile_data:
                interactible_data = tile_data['interactible']
                tile.interactible = InteractibleComponent(
                    type=interactible_data.get('type', ''),
                    transforms_to=interactible_data['transforms_to']
                )
                
            return tile

    def _init_from_json(self):
        with open("data/tiles.json", encoding='utf-8') as f:
            data = json.load(f)
            tile_data = data[self.id]
            
            # Core properties
            self.is_walkable = tile_data['is_walkable']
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
                    loot=container_data['loot'],
                    score=container_data.get('score', 0)
                )

            if 'interactible' in self.modules and 'interactible' in tile_data:
                interactible_data = tile_data['interactible']
                self.interactible = InteractibleComponent(
                    type=interactible_data.get('type', ''),
                    transforms_to=interactible_data.get('transforms_to', '')
                )
    
    def __str__(self):
        return f"Tile(id={self.id}, char='{self.char}')"

    def to_dict(self) -> Dict:
        """Convert tile to dictionary representation"""
        tile_dict = {
            "char": self.char,
            "color": self.colour,
            "is_walkable": self.is_walkable,
            "is_transparent": self.is_transparent,
            "modules": self.modules
        }
        
        # Add components
        if self.interactible:
            tile_dict["interactible"] = self.interactible.to_dict()
        if self.breakable:
            tile_dict["breakable"] = self.breakable.to_dict()
        if self.container:
            tile_dict["container"] = self.container.to_dict()
            
        return tile_dict

def init_tiles():
    """Initialize tile registry from tiles.json"""
    global tiles, tile_ids
    tiles.clear()
    tile_ids.clear()
    
    with open("data/tiles.json", encoding='utf-8') as f:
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