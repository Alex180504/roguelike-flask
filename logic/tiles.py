import json

# Global tile registry
tiles = {}  # ID -> Tile object mapping
tile_ids = {}  # Name -> ID mapping

def init_tiles():
    """Initialize tile registry from tiles.json"""
    global tiles, tile_ids
    tiles.clear
    tile_ids.clear
    with open("data/tiles.json") as f:
        data = json.load(f)
        for tile_name, tile_data in data.items():
            # Create new Tile object
            tile = Tile(
                id=tile_data['id'],
                char=tile_data['char'],
                colour=tile_data['colour'],
                is_walkable=tile_data['is_walkable'],
                is_interactable=tile_data['is_interactable'],
                is_transparent=tile_data['is_transparent'],
                is_breakable=tile_data['is_breakable']
            )
            # Store in both registries
            tiles[tile_data['id']] = tile
            tile_ids[tile_name] = tile_data['id']

class Tile:
    def __init__(self, id, char, colour, is_walkable, is_interactable, is_transparent, is_breakable):
        self.id = id
        self.char = char 
        self.colour = colour
        self.is_walkable = is_walkable
        self.is_interactable = is_interactable
        self.is_transparent = is_transparent
        self.is_breakable = is_breakable
    
    def __str__(self):
        return f"Tile(id={self.id}, char='{self.char}')"

# Initialize tiles on module import
init_tiles()