import json

class Tile:
    def _init_(self, id, char, colour, is_walkable, is_interactable, is_transparent, is_breakable):
        self.id = id
        self.char = char
        self.colour = colour
        self.is_walkable = is_walkable
        self.is_interactable = is_interactable
        self.is_transparent = is_transparent
        self.is_breakable = is_breakable

    def _init_from_json(self, id):
        with open("data/tiles.json") as f:
            data = json.load(f)
            self.id = id
            self.char = data['char']
            self.colour = data['colour']
            self.is_walkable = data['is_walkable']
            self.is_interactable = data['is_interactable']
            self.is_transparent = data['is_transparent']
            self.is_breakable = data['is_breakable']