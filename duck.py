
import os
import sys
import time
import json
import random
import shutil
import select
import termios
import tty
from dataclasses import dataclass

# ==========================================
# WADDLE WORLD
# Wilderness Survival v1.0
# ==========================================

NAME = "WADDLE WORLD"
SAVE_FILE = "waddle_save.json"

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

COLORS = {
    "grass": "\033[38;5;71m",
    "darkgrass": "\033[38;5;22m",
    "water": "\033[38;5;39m",
    "deepwater": "\033[38;5;18m",
    "tree": "\033[38;5;34m",
    "trunk": "\033[38;5;94m",
    "mud": "\033[38;5;130m",
    "flower": "\033[38;5;213m",
    "gold": "\033[38;5;220m",
    "white": "\033[97m",
    "red": "\033[91m",
    "cyan": "\033[96m",
    "gray": "\033[90m",
}

WIDTH = 110
HEIGHT = 65

random.seed()

@dataclass
class Duck:
    x: int = 30
    y: int = 30
    hunger: int = 85
    thirst: int = 85
    energy: int = 100
    health: int = 100
    name: str = "Waddles"

@dataclass
class Animal:
    x: int
    y: int
    kind: str
    symbol: str
    color: str
    mood: int = 50

player = Duck()
animals = []
world = []
messages = []
game_minutes = 420
day = 1
running = True
camera_x = 0
camera_y = 0
inventory = {"berries": 0, "worms": 0, "seeds": 0}

def say(message):
    messages.append(message)
    if len(messages) > 4:
        messages.pop(0)

def generate_world():
    global world
    world = []

    for y in range(HEIGHT):
        row = []
        for x in range(WIDTH):
            edge = min(x, y, WIDTH - x - 1, HEIGHT - y - 1)

            if edge < 2:
                tile = "~"
            else:
                roll = random.random()

                if roll < 0.08:
                    tile = "~"
                elif roll < 0.11:
                    tile = "≈"
                elif roll < 0.19:
                    tile = "T"
                elif roll < 0.22:
                    tile = "♣"
                elif roll < 0.25:
                    tile = "."
                elif roll < 0.27:
                    tile = "*"
                elif roll < 0.30:
                    tile = ":"
                else:
                    tile = ","

            row.append(tile)
        world.append(row)

    # Create a large pond
    for y in range(24, 34):
        for x in range(65, 83):
            if random.random() > 0.12:
                world[y][x] = "≈" if random.random() > 0.5 else "~"

    # Create a forest
    for y in range(5, 19):
        for x in range(12, 34):
            if random.random() < 0.65:
                world[y][x] = "T"

    # Make starting area safe
    for y in range(26, 36):
        for x in range(24, 38):
            world[y][x] = ","

def color_tile(tile):
    if tile == "~":
        return COLORS["deepwater"] + "~" + RESET
    if tile == "≈":
        return COLORS["water"] + "≈" + RESET
    if tile == "T":
        return COLORS["tree"] + "♠" + RESET
    if tile == "♣":
        return COLORS["tree"] + "♣" + RESET
    if tile == ".":
        return COLORS["flower"] + "." + RESET
    if tile == "*":
        return COLORS["gold"] + "*" + RESET
    if tile == ":":
        return COLORS["mud"] + ":" + RESET
    return COLORS["grass"] + "," + RESET

def passable(x, y):
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    return world[y][x] not in ("~", "T", "♣")

def generate_animals():
    global animals
    animals = []

    for _ in range(18):
        x = random.randrange(WIDTH)
        y = random.randrange(HEIGHT)

        if not passable(x, y):
            continue

        kind = random.choice([
            ("Wild Duck", "d", "gold"),
            ("Rabbit", "r", "white"),
            ("Frog", "f", "cyan"),
            ("Fox", "x", "red"),
        ])

        animals.append(
            Animal(x, y, kind[0], kind[1], kind[2])
        )

def save_game():
    data = {
        "player": player.__dict__,
        "day": day,
        "minutes": game_minutes,
        "inventory": inventory,
    }

    with open(SAVE_FILE, "w") as file:
        json.dump(data, file)

    say("Your progress has been saved!")

def load_game():
    global day, game_minutes

    try:
        with open(SAVE_FILE) as file:
            data = json.load(file)

        for key, value in data["player"].items():
            setattr(player, key, value)

        day = data["day"]
        game_minutes = data["minutes"]
        inventory.update(data["inventory"])
        return True

    except (OSError, ValueError, KeyError):
        return False

def time_string():
    hour = (game_minutes // 60) % 24
    minute = game_minutes % 60
    suffix = "AM" if hour < 12 else "PM"
    display_hour = hour % 12 or 12
    return f"{display_hour}:{minute:02d} {suffix}"

def sky_color():
    hour = (game_minutes // 60) % 24

    if 6 <= hour < 18:
        return COLORS["gold"]
    if 18 <= hour < 20:
        return COLORS["flower"]
    return COLORS["cyan"]

def move(dx, dy):
    nx = player.x + dx
    ny = player.y + dy

    if passable(nx, ny):
        player.x = nx
        player.y = ny
        player.energy = max(0, player.energy - 1)

        if random.random() < 0.25:
            player.hunger = max(0, player.hunger - 1)

def forage():
    tile = world[player.y][player.x]

    if tile == "*":
        inventory["berries"] += random.randint(1, 3)
        world[player.y][player.x] = ","
        say("You found some wild berries!")

    elif tile == ".":
        inventory["seeds"] += random.randint(1, 3)
        world[player.y][player.x] = ","
        say("You collected some tasty seeds.")

    elif tile == ":":
        inventory["worms"] += 1
        say("You found a juicy worm!")

    else:
        say("Nothing interesting here. Keep exploring!")

def eat():
    if inventory["berries"] > 0:
        inventory["berries"] -= 1
        player.hunger = min(100, player.hunger + 22)
        say("Mmm! Those berries were delicious.")

    elif inventory["worms"] > 0:
        inventory["worms"] -= 1
        player.hunger = min(100, player.hunger + 15)
        say("You swallowed a delicious worm!")

    elif inventory["seeds"] > 0:
        inventory["seeds"] -= 1
        player.hunger = min(100, player.hunger + 10)
        say("You ate some seeds.")

    else:
        say("Your food pouch is empty!")

def drink():
    tile = world[player.y][player.x]

    if tile in ("≈", "~"):
        player.thirst = 100
        say("You drank fresh pond water.")
    else:
        say("Find a pond before you drink!")

def rest():
    player.energy = min(100, player.energy + 25)
    player.health = min(100, player.health + 5)
    say("You settled down for a peaceful rest.")

def quack():
    say("QUACK! QUACK! 🦆")

def update_animals():
    for animal in animals:
        if random.random() < 0.25:
            dx, dy = random.choice([
                (1, 0), (-1, 0), (0, 1), (0, -1),
                (1, 1), (-1, -1), (0, 0)
            ])

            nx = animal.x + dx
            ny = animal.y + dy

            if passable(nx, ny):
                animal.x = nx
                animal.y = ny

def update_world():
    global game_minutes, day

    game_minutes += 5

    if game_minutes >= 1440:
        game_minutes = 0
        day += 1
        say(f"Day {day} begins. A new morning!")

    if game_minutes % 30 == 0:
        player.hunger = max(0, player.hunger - 1)
        player.thirst = max(0, player.thirst - 1)

    if player.hunger == 0 or player.thirst == 0:
        player.health = max(0, player.health - 1)

    update_animals()

def bar(value):
    filled = int(value / 10)
    return "█" * filled + "░" * (10 - filled)

def render():
    global camera_x, camera_y

    cols, rows = shutil.get_terminal_size((90, 28))
    view_w = max(30, min(cols - 3, 85))
    view_h = max(10, min(rows - 12, 24))

    camera_x = max(0, min(WIDTH - view_w,
                          player.x - view_w // 2))
    camera_y = max(0, min(HEIGHT - view_h,
                          player.y - view_h // 2))

    sys.stdout.write("\033[H")
    sys.stdout.flush()

    print(COLORS["gold"] + BOLD +
          "╔══════════════════════════════════════════════════════════╗")
    print("║              🦆  W A D D L E   W O R L D                 ║")
    print("║                  WILDERNESS SURVIVAL                     ║")
    print("╚══════════════════════════════════════════════════════════╝"
          + RESET)

    print(
        f" {COLORS['gold']}DAY {day}{RESET}  "
        f"{sky_color()}{time_string()}{RESET}  "
        f"{COLORS['cyan']}Wilderness{RESET}"
    )

    for y in range(camera_y, camera_y + view_h):
        line = " "

        for x in range(camera_x, camera_x + view_w):
            if x == player.x and y == player.y:
                line += COLORS["gold"] + BOLD + "🦆" + RESET
                continue

            animal = next(
                (a for a in animals if a.x == x and a.y == y),
                None
            )

            if animal:
                line += COLORS[animal.color] + animal.symbol + RESET
            else:
                line += color_tile(world[y][x])

        print(line)

    print()
    print(COLORS["gold"] + BOLD + " YOUR DUCK " + RESET)

    print(
        f" ❤️ Health   [{bar(player.health)}] {player.health}%"
        f"    🍎 Hunger  [{bar(player.hunger)}] {player.hunger}%"
    )

    print(
        f" 💧 Thirst   [{bar(player.thirst)}] {player.thirst}%"
        f"    ⚡ Energy  [{bar(player.energy)}] {player.energy}%"
    )

    print(
        f" 🎒 Berries: {inventory['berries']}  "
        f"Worms: {inventory['worms']}  "
        f"Seeds: {inventory['seeds']}"
    )

    print(COLORS["cyan"] + " RECENT EVENTS " + RESET)

    for message in messages[-2:]:
        print("  » " + message)

    print()
    print(
        COLORS["white"] +
        " WASD/ARROWS Move | E Forage | F Eat | "
        "G Drink | R Rest | SPACE Quack | Q Quit"
        + RESET
    )

def handle_key(key):
    if key in ("w", "W", "\x1b[A"):
        move(0, -1)
    elif key in ("s", "S", "\x1b[B"):
        move(0, 1)
    elif key in ("a", "A", "\x1b[D"):
        move(-1, 0)
    elif key in ("d", "D", "\x1b[C"):
        move(1, 0)
    elif key in ("e", "E"):
        forage()
    elif key in ("f", "F"):
        eat()
    elif key in ("g", "G"):
        drink()
    elif key in ("r", "R"):
        rest()
    elif key == " ":
        quack()
    elif key in ("q", "Q"):
        return False

    update_world()
    return True

def main():
    global running

    generate_world()
    generate_animals()

    if load_game():
        say("Welcome back! Your saved world is ready.")
    else:
        say("Welcome to the wilderness, Waddles!")
        say("Find food, explore and survive.")

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)

    try:
            try:
        tty.setcbreak(fd)
        print("\033[?25l\033[2J\033[H", end="", flush=True)

        while running:
            render()

            ready, _, _ = select.select([sys.stdin], [], [], 0.15)

            if ready:
                key = sys.stdin.read(1)

                if key == "\x1b":
                    ready, _, _ = select.select(
                        [sys.stdin], [], [], 0.02
                    )

                    if ready:
                        key += sys.stdin.read(2)

                running = handle_key(key)

            if player.health <= 0:
                render()
                print(COLORS["red"] + BOLD +
                      "\n YOUR DUCK NEEDS HELP! GAME OVER."
                      + RESET)
                break

    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        print(RESET + "\033[?25h")

        try:
            save_game()
        except OSError:
            pass

        print("\nThanks for exploring Waddle World!")

if __name__ == "__main__":
    main()
