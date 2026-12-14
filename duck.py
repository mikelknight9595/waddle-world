
import os
import sys
import time
import json
import random
import shutil
import select
import termios
import tty

# ==================================================
# WADDLE WORLD v2.0
# Wilderness Survival
# ==================================================

SAVE_FILE = "waddle_save.json"
WORLD_W = 120
WORLD_H = 70

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

C = {
    "grass": "\033[38;5;71m",
    "dark": "\033[38;5;28m",
    "water": "\033[38;5;39m",
    "deep": "\033[38;5;18m",
    "tree": "\033[38;5;34m",
    "mud": "\033[38;5;130m",
    "flower": "\033[38;5;213m",
    "gold": "\033[38;5;220m",
    "white": "\033[97m",
    "red": "\033[91m",
    "cyan": "\033[96m",
    "gray": "\033[90m",
}

player = {
    "name": "Waddles",
    "x": 25,
    "y": 25,
    "health": 100,
    "hunger": 90,
    "thirst": 90,
    "energy": 100,
}

inventory = {
    "berries": 0,
    "worms": 0,
    "seeds": 0,
}

world = []
animals = []
messages = []
day = 1
minutes = 420
running = True


def say(message):
    messages.append(message)
    del messages[:-3]


def generate_world():
    global world

    world = []

    for y in range(WORLD_H):
        row = []

        for x in range(WORLD_W):
            edge = min(x, y, WORLD_W - x - 1, WORLD_H - y - 1)

            if edge < 2:
                tile = "T"
            else:
                roll = random.random()

                if roll < 0.055:
                    tile = "~"
                elif roll < 0.075:
                    tile = "="
                elif roll < 0.15:
                    tile = "T"
                elif roll < 0.19:
                    tile = "."
                elif roll < 0.22:
                    tile = "*"
                elif roll < 0.25:
                    tile = ":"
                else:
                    tile = ","

            row.append(tile)

        world.append(row)

    # Main pond
    for y in range(27, 41):
        for x in range(67, 91):
            if random.random() > 0.12:
                world[y][x] = random.choice(["~", "="])

    # Forest
    for y in range(5, 23):
        for x in range(10, 39):
            if random.random() < 0.72:
                world[y][x] = "T"

    # Safe starting meadow
    for y in range(20, 33):
        for x in range(17, 34):
            world[y][x] = ","


def passable(x, y):
    if not (0 <= x < WORLD_W and 0 <= y < WORLD_H):
        return False

    return world[y][x] not in ("~", "T")


def make_animals():
    global animals
    animals = []

    kinds = [
        ("Duck", "d", "gold"),
        ("Rabbit", "r", "white"),
        ("Frog", "f", "cyan"),
        ("Fox", "x", "red"),
    ]

    for _ in range(25):
        x = random.randrange(3, WORLD_W - 3)
        y = random.randrange(3, WORLD_H - 3)

        if passable(x, y):
            name, symbol, color = random.choice(kinds)

            animals.append({
                "x": x,
                "y": y,
                "name": name,
                "symbol": symbol,
                "color": color,
            })


def save_game():
    data = {
        "player": player,
        "inventory": inventory,
        "day": day,
        "minutes": minutes,
    }

    with open(SAVE_FILE, "w") as file:
        json.dump(data, file)

    say("Your adventure has been saved.")


def load_game():
    global day, minutes

    try:
        with open(SAVE_FILE) as file:
            data = json.load(file)

        player.update(data["player"])
        inventory.update(data["inventory"])
        day = data["day"]
        minutes = data["minutes"]

        return True

    except (OSError, ValueError, KeyError, TypeError):
        return False


def move(dx, dy):
    nx = player["x"] + dx
    ny = player["y"] + dy

    if passable(nx, ny):
        player["x"] = nx
        player["y"] = ny
        player["energy"] = max(0, player["energy"] - 1)


def forage():
    x = player["x"]
    y = player["y"]
    tile = world[y][x]

    if tile == "*":
        amount = random.randint(1, 3)
        inventory["berries"] += amount
        world[y][x] = ","
        say(f"You picked {amount} wild berries.")

    elif tile == ".":
        amount = random.randint(1, 3)
        inventory["seeds"] += amount
        world[y][x] = ","
        say(f"You found {amount} seeds.")

    elif tile == ":":
        inventory["worms"] += 1
        world[y][x] = ","
        say("You dug up a juicy worm!")

    else:
        say("Nothing to forage here. Explore a little!")


def eat():
    if inventory["berries"] > 0:
        inventory["berries"] -= 1
        player["hunger"] = min(100, player["hunger"] + 24)
        say("You enjoyed some wild berries.")

    elif inventory["worms"] > 0:
        inventory["worms"] -= 1
        player["hunger"] = min(100, player["hunger"] + 17)
        say("You gobbled up a worm.")

    elif inventory["seeds"] > 0:
        inventory["seeds"] -= 1
        player["hunger"] = min(100, player["hunger"] + 12)
        say("You ate some tasty seeds.")

    else:
        say("Your food pouch is empty!")


def drink():
    tile = world[player["y"]][player["x"]]

    if tile in ("~", "="):
        player["thirst"] = 100
        say("You drank from the pond.")
    else:
        say("Find water before you get too thirsty!")


def rest():
    player["energy"] = min(100, player["energy"] + 30)
    player["health"] = min(100, player["health"] + 5)
    say("You settled down for a peaceful rest.")


def quack():
    say("QUACK! QUACK! QUAAAAACK!")


def update_animals():
    for animal in animals:
        if random.random() < 0.25:
            dx, dy = random.choice([
                (1, 0), (-1, 0), (0, 1), (0, -1),
                (1, 1), (-1, -1), (0, 0)
            ])

            nx = animal["x"] + dx
            ny = animal["y"] + dy

            if passable(nx, ny):
                animal["x"] = nx
                animal["y"] = ny


def update_world():
    global minutes, day

    minutes += 5

    if minutes >= 1440:
        minutes = 0
        day += 1
        say(f"Day {day} begins. Good morning, Waddles!")

    if minutes % 30 == 0:
        player["hunger"] = max(0, player["hunger"] - 1)
        player["thirst"] = max(0, player["thirst"] - 1)

    if player["hunger"] == 0 or player["thirst"] == 0:
        player["health"] = max(0, player["health"] - 1)

    update_animals()


def clock_text():
    hour = (minutes // 60) % 24
    minute = minutes % 60
    suffix = "AM" if hour < 12 else "PM"
    hour = hour % 12 or 12

    return f"{hour}:{minute:02d} {suffix}"


def color_tile(tile):
    tiles = {
        "~": C["deep"] + "~" + RESET,
        "=": C["water"] + "=" + RESET,
        "T": C["tree"] + "T" + RESET,
        ".": C["flower"] + "." + RESET,
        "*": C["gold"] + "*" + RESET,
        ":": C["mud"] + ":" + RESET,
        ",": C["grass"] + "," + RESET,
    }

    return tiles.get(tile, " ")


def bar(value):
    value = max(0, min(100, value))
    filled = value // 10

    return "[" + "#" * filled + "-" * (10 - filled) + "]"


def render():
    cols, rows = shutil.get_terminal_size((90, 30))

    view_w = max(30, min(cols - 2, 76))
    view_h = max(8, min(rows - 13, 19))

    cam_x = max(0, min(
        WORLD_W - view_w,
        player["x"] - view_w // 2
    ))

    cam_y = max(0, min(
        WORLD_H - view_h,
        player["y"] - view_h // 2
    ))

    hour = (minutes // 60) % 24

    if 6 <= hour < 18:
        sky = C["gold"] + "DAYLIGHT"
    elif 18 <= hour < 20:
        sky = C["flower"] + "SUNSET"
    else:
        sky = C["cyan"] + "NIGHT"

    lines = []

    lines.append(
        C["gold"] + BOLD +
        "  W A D D L E   W O R L D  //  WILDERNESS SURVIVAL"
        + RESET
    )

    lines.append(
        f"  DAY {day}   {sky}{RESET}   {clock_text()}   "
        f"DUCK: {player['name']}"
    )

    lines.append("  " + "-" * view_w)

    for y in range(cam_y, cam_y + view_h):
        line = "  "

        for x in range(cam_x, cam_x + view_w):
            if x == player["x"] and y == player["y"]:
                line += C["gold"] + BOLD + "@" + RESET
                continue

            animal = next(
                (
                    a for a in animals
                    if a["x"] == x and a["y"] == y
                ),
                None
            )

            if animal:
                line += C[animal["color"]] + animal["symbol"] + RESET
            else:
                line += color_tile(world[y][x])

        lines.append(line)

    lines.append("  " + "-" * view_w)

    lines.append(
        f"  HEALTH  {bar(player['health'])} {player['health']:3}%   "
        f"HUNGER  {bar(player['hunger'])} {player['hunger']:3}%"
    )

    lines.append(
        f"  THIRST  {bar(player['thirst'])} {player['thirst']:3}%   "
        f"ENERGY  {bar(player['energy'])} {player['energy']:3}%"
    )

    lines.append(
        f"  FOOD: Berries {inventory['berries']} | "
        f"Worms {inventory['worms']} | Seeds {inventory['seeds']}"
    )

    lines.append(C["cyan"] + "  RECENT EVENTS" + RESET)

    for message in messages[-2:]:
        lines.append("  > " + message)

    lines.append(
        C["white"] +
        "  W A S D: Move | E: Forage | F: Eat | G: Drink"
        + RESET
    )

    lines.append(
        C["white"] +
        "  R: Rest | SPACE: Quack | Q: Save & Quit"
        + RESET
    )

    # One complete frame write. No repeated terminal clear.
    frame = "\033[H" + "\n".join(lines) + "\033[J"
    sys.stdout.write(frame)
    sys.stdout.flush()


def read_key():
    ready, _, _ = select.select([sys.stdin], [], [], 0.08)

    if not ready:
        return None

    key = sys.stdin.read(1)

    if key == "\x1b":
        ready, _, _ = select.select([sys.stdin], [], [], 0.02)

        if ready:
            key += sys.stdin.read(2)

    return key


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

    return True


def main():
    global running

    generate_world()
    make_animals()

    if load_game():
        say("Welcome back! Your saved adventure is ready.")
    else:
        say("Welcome to the wilderness, Waddles!")
        say("Explore the land. Find food. Discover the pond.")

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)

    last_tick = time.monotonic()

    try:
        tty.setcbreak(fd)

        # Clear the screen once, hide cursor.
        sys.stdout.write("\033[2J\033[H\033[?25l")
        sys.stdout.flush()

        while running:
            render()

            key = read_key()

            if key is not None:
                running = handle_key(key)

            now = time.monotonic()

            if now - last_tick >= 3:
                update_world()
                last_tick = now

            if player["health"] <= 0:
                say("You ran out of strength. Your adventure has ended.")
                render()
                time.sleep(2)
                break

    finally:
        try:
            save_game()
        except OSError:
            pass

        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        # Restore cursor and terminal display.
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()

    print("Thanks for exploring Waddle World!")


if __name__ == "__main__":
    main()
