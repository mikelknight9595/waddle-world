
import os
import sys
import json
import time
import random
import shutil
import select
import termios
import tty
import math

# =========================================================
# WADDLE WORLD
# DUCK LIFE: WILDERNESS EDITION
# =========================================================

TITLE = "W A D D L E   W O R L D"
SAVE = "waddle_save.json"

RESET = "\033[0m"
BOLD = "\033[1m"

YELLOW = "\033[38;5;220m"
GREEN = "\033[38;5;82m"
DARKGREEN = "\033[38;5;28m"
BLUE = "\033[38;5;39m"
DARKBLUE = "\033[38;5;18m"
CYAN = "\033[96m"
WHITE = "\033[97m"
RED = "\033[91m"
BROWN = "\033[38;5;130m"
PINK = "\033[38;5;213m"
GRAY = "\033[90m"

W = 100
H = 55

world = []
animals = []
events = []

day = 1
clock = 420
running = True
last_action = time.monotonic()

duck = {
    "name": "Waddles",
    "x": 12,
    "y": 15,
    "health": 100,
    "hunger": 100,
    "thirst": 100,
    "energy": 100,
    "happiness": 100,
    "mode": "WALKING",
    "flying": False,
}

bag = {
    "worms": 0,
    "berries": 0,
    "seeds": 0,
    "fish": 0,
    "reeds": 0,
}

# ---------------------------------------------------------
# WORLD GENERATION
# ---------------------------------------------------------

def message(text):
    events.append(text)
    del events[:-4]


def generate_world():
    global world

    world = []

    for y in range(H):
        row = []

        for x in range(W):
            edge = min(x, y, W - x - 1, H - y - 1)

            if edge < 2:
                tile = "T"
            else:
                r = random.random()

                if r < 0.08:
                    tile = "T"
                elif r < 0.12:
                    tile = "."
                elif r < 0.15:
                    tile = "*"
                elif r < 0.19:
                    tile = ":"
                else:
                    tile = ","

            row.append(tile)

        world.append(row)

    # Main lake
    for y in range(20, 38):
        for x in range(55, 83):
            distance = ((x - 69) / 14) ** 2 + ((y - 29) / 9) ** 2

            if distance < 1:
                world[y][x] = "~"

    # Small pond
    for y in range(7, 15):
        for x in range(75, 87):
            distance = ((x - 81) / 6) ** 2 + ((y - 11) / 4) ** 2

            if distance < 1:
                world[y][x] = "~"

    # Forest
    for y in range(3, 19):
        for x in range(8, 32):
            if random.random() < 0.72:
                world[y][x] = "T"

    # Reeds around lake
    for y in range(18, 40):
        for x in range(53, 85):
            if world[y][x] != "~" and random.random() < 0.15:
                world[y][x] = "|"

    # Starting meadow
    for y in range(10, 23):
        for x in range(5, 22):
            world[y][x] = ","

    # Nesting area
    world[17][16] = "n"


def land(x, y):
    return 0 <= x < W and 0 <= y < H and world[y][x] != "T"


def water(x, y):
    return 0 <= x < W and 0 <= y < H and world[y][x] == "~"


# ---------------------------------------------------------
# WILDLIFE
# ---------------------------------------------------------

def spawn_animals():
    global animals
    animals = []

    types = [
        ("Mallard", "d", YELLOW),
        ("Rabbit", "r", WHITE),
        ("Frog", "f", GREEN),
        ("Fox", "x", RED),
    ]

    for _ in range(24):
        x = random.randint(3, W - 4)
        y = random.randint(3, H - 4)

        if land(x, y):
            name, symbol, color = random.choice(types)

            animals.append({
                "x": x,
                "y": y,
                "name": name,
                "symbol": symbol,
                "color": color,
                "friendship": 0,
            })


def move_animals():
    for a in animals:
        if random.random() > 0.3:
            continue

        dx, dy = random.choice([
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (1, 1), (-1, -1), (0, 0),
        ])

        nx = a["x"] + dx
        ny = a["y"] + dy

        if land(nx, ny):
            a["x"] = nx
            a["y"] = ny


def meet_duck():
    for a in animals:
        if a["name"] != "Mallard":
            continue

        distance = abs(a["x"] - duck["x"]) + abs(a["y"] - duck["y"])

        if distance <= 2:
            a["friendship"] += 1
            duck["happiness"] = min(100, duck["happiness"] + 5)
            message("You met another duck! QUACK QUACK!")
            return

    message("No ducks nearby. Keep exploring!")


# ---------------------------------------------------------
# DUCK ACTIONS
# ---------------------------------------------------------

def move(dx, dy):
    x = duck["x"] + dx
    y = duck["y"] + dy

    if not land(x, y):
        return

    if duck["flying"]:
        duck["energy"] = max(0, duck["energy"] - 2)

    elif water(x, y):
        duck["mode"] = "SWIMMING"
        duck["energy"] = max(0, duck["energy"] - 1)

    else:
        duck["mode"] = "WADDLING"
        duck["energy"] = max(0, duck["energy"] - 1)

    duck["x"] = x
    duck["y"] = y

    # Small chance of finding food while walking
    if random.random() < 0.04:
        bag["worms"] += 1
        message("You spotted a worm while waddling!")


def fly():
    if duck["energy"] < 15:
        message("You're too tired to fly!")
        return

    duck["flying"] = not duck["flying"]

    if duck["flying"]:
        duck["mode"] = "FLYING"
        message("You spread your wings and take off!")
    else:
        duck["mode"] = "WADDLING"
        message("You land safely on the ground.")


def dive():
    if not water(duck["x"], duck["y"]):
        message("You need to be in the water to dive!")
        return

    if duck["energy"] < 10:
        message("You're too tired to dive.")
        return

    duck["energy"] -= 5

    if random.random() < 0.65:
        bag["fish"] += 1
        message("You caught a little fish underwater!")
    else:
        bag["worms"] += 1
        message("You found something tasty underwater!")


def forage():
    tile = world[duck["y"]][duck["x"]]

    if tile == "*":
        bag["berries"] += random.randint(1, 3)
        world[duck["y"]][duck["x"]] = ","
        message("You found wild berries!")

    elif tile == ".":
        bag["seeds"] += random.randint(1, 3)
        world[duck["y"]][duck["x"]] = ","
        message("You collected seeds!")

    elif tile == ":":
        bag["worms"] += 1
        message("A juicy worm! Excellent duck food.")

    elif tile == "|":
        bag["reeds"] += 1
        message("You collected some nesting reeds!")

    else:
        message("Nothing here. Try the grass, mud or reeds.")


def eat():
    foods = [
        ("fish", 30),
        ("worms", 20),
        ("berries", 15),
        ("seeds", 10),
    ]

    for item, nutrition in foods:
        if bag[item] > 0:
            bag[item] -= 1
            duck["hunger"] = min(100, duck["hunger"] + nutrition)
            message("YUM! You ate some " + item + ".")
            return

    message("Your duck needs food! Go forage.")


def drink():
    if water(duck["x"], duck["y"]):
        duck["thirst"] = 100
        message("You drank fresh pond water.")
    else:
        message("Find a pond or lake first!")


def rest():
    duck["energy"] = min(100, duck["energy"] + 30)
    duck["health"] = min(100, duck["health"] + 5)
    duck["happiness"] = min(100, duck["happiness"] + 5)
    message("You tucked your wings in and rested.")


def build_nest():
    if bag["reeds"] < 3:
        message("You need 3 reeds to build a nest!")
        return

    bag["reeds"] -= 3
    world[duck["y"]][duck["x"]] = "n"
    duck["happiness"] = min(100, duck["happiness"] + 20)
    message("You built a cozy duck nest!")


def quack():
    message("QUACK! QUACK! QUAAAAACK!")


# ---------------------------------------------------------
# SURVIVAL AND TIME
# ---------------------------------------------------------

def update():
    global clock, day

    clock += 5

    if clock >= 1440:
        clock = 0
        day += 1
        message("A new day begins in Waddle World!")

    if clock % 30 == 0:
        duck["hunger"] = max(0, duck["hunger"] - 1)
        duck["thirst"] = max(0, duck["thirst"] - 1)

    if clock % 60 == 0:
        duck["energy"] = max(0, duck["energy"] - 1)

    if duck["hunger"] == 0 or duck["thirst"] == 0:
        duck["health"] = max(0, duck["health"] - 2)

    move_animals()

    if random.random() < 0.01:
        message(random.choice([
            "A breeze moves through the reeds.",
            "You hear frogs singing near the water.",
            "The forest is alive with birdsong.",
            "Clouds drift slowly across the sky.",
            "A dragonfly buzzes past your bill.",
        ]))


# ---------------------------------------------------------
# GRAPHICS
# ---------------------------------------------------------

def tile_color(tile):
    if tile == "~":
        return BLUE + "~" + RESET
    if tile == "T":
        return DARKGREEN + "♠" + RESET
    if tile == ".":
        return PINK + "." + RESET
    if tile == "*":
        return YELLOW + "*" + RESET
    if tile == ":":
        return BROWN + ":" + RESET
    if tile == "|":
        return GREEN + "|" + RESET
    if tile == "n":
        return BROWN + "n" + RESET

    return GREEN + "," + RESET


def meter(value):
    value = max(0, min(100, value))
    return "[" + "#" * (value // 10) + "-" * (10 - value // 10) + "]"


def time_text():
    hour = (clock // 60) % 24
    minute = clock % 60
    suffix = "AM" if hour < 12 else "PM"
    hour = hour % 12 or 12
    return f"{hour}:{minute:02d} {suffix}"


def duck_art():
    return [
        YELLOW + "       __" + RESET,
        YELLOW + "  ___<(o )___" + RESET,
        YELLOW + "  \\_____/   " + RESET,
        WHITE + "   WADDLES  " + RESET,
    ]


def render():
    cols, rows = shutil.get_terminal_size((90, 30))

    vw = max(30, min(cols - 4, 70))
    vh = max(8, min(rows - 17, 17))

    cx = max(0, min(W - vw, duck["x"] - vw // 2))
    cy = max(0, min(H - vh, duck["y"] - vh // 2))

    lines = []

    lines.append(YELLOW + BOLD + "╔" + "═" * (vw + 2) + "╗" + RESET)
    lines.append(
        YELLOW + BOLD + "║" + TITLE.center(vw + 2) + "║" + RESET
    )
    lines.append(
        YELLOW + BOLD + "║" +
        "       THE GREAT DUCK ADVENTURE".center(vw + 2) +
        "║" + RESET
    )
    lines.append(YELLOW + BOLD + "╚" + "═" * (vw + 2) + "╝" + RESET)

    lines.append(
        f" DAY {day}   {time_text()}   "
        f"WEATHER: {random_weather()}   MODE: {duck['mode']}"
    )

    for y in range(cy, cy + vh):
        line = " "

        for x in range(cx, cx + vw):
            if x == duck["x"] and y == duck["y"]:
                # D is a single-column duck sprite.
                line += YELLOW + BOLD + "D" + RESET
                continue

            animal = next(
                (a for a in animals if a["x"] == x and a["y"] == y),
                None
            )

            if animal:
                line += animal["color"] + animal["symbol"] + RESET
            else:
                line += tile_color(world[y][x])

        lines.append(line)

    lines.append("")
    lines.append(YELLOW + BOLD + " YOUR DUCK " + RESET)

    lines.append(
        f" HEALTH   {meter(duck['health'])} {duck['health']}%"
        f"     HUNGER   {meter(duck['hunger'])} {duck['hunger']}%"
    )

    lines.append(
        f" THIRST   {meter(duck['thirst'])} {duck['thirst']}%"
        f"     ENERGY   {meter(duck['energy'])} {duck['energy']}%"
    )

    lines.append(
        f" HAPPINESS {meter(duck['happiness'])} {duck['happiness']}%"
    )

    lines.append(
        f" BAG: Worms {bag['worms']} | Berries {bag['berries']} | "
        f"Seeds {bag['seeds']} | Fish {bag['fish']} | Reeds {bag['reeds']}"
    )

    lines.append(CYAN + " WILDERNESS ACTIVITY " + RESET)

    for event in events[-3:]:
        lines.append(" > " + event)

    lines.append("")
    lines.append(
        WHITE + " WASD/ARROWS Move | E Forage | F Eat | G Drink"
        + RESET
    )
    lines.append(
        WHITE + " SPACE Quack | R Rest | B Dive | V Fly | N Nest | Q Save/Quit"
        + RESET
    )

    sys.stdout.write("\033[H" + "\n".join(lines) + "\033[J")
    sys.stdout.flush()


def random_weather():
    return random.choice([
        "CLEAR", "BREEZY", "SUNNY", "CLOUDY"
    ])


# ---------------------------------------------------------
# CONTROLS
# ---------------------------------------------------------

def read_key():
    ready, _, _ = select.select([sys.stdin], [], [], 0.05)

    if not ready:
        return None

    key = sys.stdin.read(1)

    if key == "\x1b":
        ready, _, _ = select.select([sys.stdin], [], [], 0.02)

        if ready:
            key += sys.stdin.read(2)

    return key


def action(key):
    global running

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
    elif key in ("b", "B"):
        dive()
    elif key in ("v", "V"):
        fly()
    elif key in ("n", "N"):
        build_nest()
    elif key in ("m", "M"):
        meet_duck()
    elif key in ("q", "Q"):
        running = False

    if key not in ("q", "Q"):
        update()


# ---------------------------------------------------------
# SAVE SYSTEM
# ---------------------------------------------------------

def save_game():
    data = {
        "duck": duck,
        "bag": bag,
        "day": day,
        "clock": clock,
    }

    with open(SAVE, "w") as file:
        json.dump(data, file)


def load_game():
    global day, clock

    try:
        with open(SAVE) as file:
            data = json.load(file)

        duck.update(data["duck"])
        bag.update(data["bag"])
        day = data["day"]
        clock = data["clock"]

        return True

    except (OSError, ValueError, KeyError, TypeError):
        return False


# ---------------------------------------------------------
# MAIN GAME
# ---------------------------------------------------------

def main():
    global running

    generate_world()
    spawn_animals()

    if load_game():
        message("Welcome back, Waddles!")
    else:
        message("Welcome to Waddle World!")
        message("Your adventure begins at the meadow.")

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)

    try:
        tty.setcbreak(fd)

        sys.stdout.write("\033[?1049h\033[?25l\033[2J\033[H")
        sys.stdout.flush()

        while running:
            render()

            key = read_key()

            if key is not None:
                action(key)

            if duck["health"] <= 0:
                message("Waddles is exhausted. Your adventure has ended.")
                render()
                time.sleep(3)
                running = False

    except KeyboardInterrupt:
        message("You left the wilderness.")

    finally:
        try:
            save_game()
        except OSError:
            pass

        termios.tcsetattr(fd, termios.TCSADRAIN, old)

        sys.stdout.write("\033[0m\033[?25h\033[?1049l")
        sys.stdout.flush()

    print("WADDLE WORLD SAVED. SEE YOU NEXT TIME!")


if __name__ == "__main__":
    main()
