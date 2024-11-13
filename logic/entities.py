class Player:
    def __init__(self, name, position):
        self.name = name
        self.position = position
        self.hp = 20
        self.max_hp = 20
        self.stamina = 5
        self.max_stamina = 5
        self.xp = 0
        self.inventory = {}
        self.equipment = {}

    def move(self, direction):
        if direction == 'up':
            self.position[0] -= 1
        elif direction == 'down':
            self.position[0] += 1
        elif direction == 'left':
            self.position[1] -= 1
        elif direction == 'right':
            self.position[1] += 1

    def __str__(self):
        return f"{self.name} is at {self.position}"