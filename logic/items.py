import json

class Item:
    def __init__(self, id, name):
        self.id = id
        self.name = name

    def _init_from_json(self, id):
        with open("data/misc_items.json") as f:
            data = json.load(f)
            self.id = id
            self.name = data['name']

    def __str__(self):
        return f"{self.name}"

class Weapon(Item):
    def __init__(self, id, name, damage, crit_damage, crit_chance):
        super().__init__(id, name, damage)
        self.id = id
        self.name = name
        self.damage = damage
        self.crit_damage = crit_damage
        self.crit_chance = crit_chance

    def _init_from_json(self, id):
        with open("data/weapons.json") as f:
            data = json.load(f)
            self.id = id
            self.name = data['name']
            self.damage = data['damage']
            self.crit_damage = data['crit_damage']
            self.crit_chance = data['crit_chance']

    def __str__(self):
        return f"{self.name} - Damage: {self.damage}, Crit Damage: {self.crit_damage}, Crit Chance: {self.crit_chance}%"