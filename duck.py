
import os
import sys
import time
import json
import random
import shutil
import select
import termios
import tty

# WADDLE WORLD - DUCK LIFE

RESET = "\033[0m"
BOLD = "\033[1m"
YELLOW = "\033[38;5;220m"
ORANGE = "\033[38;5;208m"
GREEN = "\033[38;5;82m"
DARKGREEN = "\033[38;5;28m"
BLUE = "\033[38;5;39m"
BROWN = "\033[38;5;130m"
WHITE = "\033[97m"
CYAN = "\033[96m"
RED = "\033[91m"

SAVE = "waddle_save.json"
W, H = 100, 50

duck = {
    "x": 12, "y": 12,
    "health": 100,
    "hunger": 100,
    "thirst": 100,
    "energy": 100,
    "happiness": 100,
    "flying": False
}

bag = {"worms": 0, "berries": 0, "fish": 0, "reeds": 0}
day = 1
clock = 480
world = []
animals = []
messages = ["Welcome to Waddle World!", "You are a mallard duck."]

# ACTUAL DUCK SPRITE - NOT A LETTER
DUCK = [
    "   __",
    " <(o )___",
    "  (_____/ "
]

def say(text):
    messages.append(text)
    del messages[:-3]

def generate_world():
    global world
    world = []

    for y in range(H):
        row = []
        for x in range(W):
            r = random.random()
            if r < 0.08:
                row.append("T")
            elif r < 0.12:
                row.append("*")
            elif r < 0.16:
                row.append(":")
            else:
                row.append(",")
        world.append(row)

    # Large pond
    for y in range(17, 35):
        for x in range(55, 85):
            if ((x - 70) / 15) ** 2 + ((y - 26) / 9) ** 2 < 1:
                world[y][x] = "~"

    # Reeds
    for y in range(16, 36):
        for x in range(53, 87):
            if world[y][x] != "~" and random.random() < .12:
                world[y][x] = "|"

def spawn_animals():
    global animals
    animals = []
    for i in range(18):
        x = random.randint(4, W-5)
        y = random.randint(4, H-5)
        animals.append({
            "x": x, "y": y,
            "type": random.choice(["duck", "rabbit", "frog", "fox"])
        })

def tile(x, y):
    if not (0 <= x < W and 0 <= y < H):
        return " "
    t = world[y][x]
    if t == "~":
        return BLUE + "~" + RESET
    if t == "T":
        return DARKGREEN + "♠" + RESET
    if t == "*":
        return YELLOW + "*" + RESET
    if t == ":":
        return BROWN + ":" + RESET
    if t == "|":
        return GREEN + "|" + RESET
    return GREEN + "," + RESET

def draw_duck():
    # Draw the duck's complete body on the map.
    # Uses 3 rows and 9 columns.
    return [
        YELLOW + BOLD + "   __    " + RESET,
        YELLOW + BOLD + " <(o )___" + RESET,
        ORANGE + BOLD + "  (_____/ " + RESET
    ]

def render():
    cols, rows = shutil.get_terminal_size((90, 30))
    vw = min(65, max(30, cols - 3))
    vh = min(15, max(7, rows - 14))

    left = max(0, min(W-vw, duck["x"] - vw//2))
    top = max(0, min(H-vh, duck["y"] - vh//2))

    screen = []
    screen.append(YELLOW + BOLD + "╔" + "═"*vw + "╗" + RESET)
    screen.append(YELLOW + BOLD + "║ W A D D L E   W O R L D".ljust(vw+1) + "║" + RESET)
    screen.append(YELLOW + BOLD + "╚" + "═"*vw + "╝" + RESET)
    screen.append(f" DAY {day}  {clock//60:02}:{clock%60:02}  MALLARD DUCK")

    sprite = draw_duck()
    sx = duck["x"] - left
    sy = duck["y"] - top

    for y in range(vh):
        row = " "
        for x in range(vw):
            wx, wy = left+x, top+y

            # Duck sprite occupies 9 columns and 3 rows
            dx, dy = x-sx, y-sy

            if 0 <= dy < 3 and 0 <= dx < 9:
                raw = [
                    "   __    ",
                    " <(o )___",
                    "  (_____/ "
                ][dy]
                char = raw[dx]
                if char != " ":
                    if dy == 2:
                        row += ORANGE + BOLD + char + RESET
                    else:
                        row += YELLOW + BOLD + char + RESET
                    continue

            animal = next(
                (a for a in animals if a["x"] == wx and a["y"] == wy),
                None
            )

            if animal:
                if animal["type"] == "duck":
                    row += YELLOW + "🦆" + RESET
                elif animal["type"] == "rabbit":
                    row += WHITE + "r" + RESET
                elif animal["type"] == "frog":
                    row += GREEN + "f" + RESET
                else:
                    row += RED + "x" + RESET
            else:
                row += tile(wx, wy)

        screen.append(row)

    screen.append("")
    screen.append(CYAN + " YOUR DUCK " + RESET)
    screen.append(f"❤️ Health: {duck['health']}  🍗 Hunger: {duck['hunger']}")
    screen.append(f"💧 Thirst: {duck['thirst']}  ⚡ Energy: {duck['energy']}")
    screen.append(f"😊 Happiness: {duck['happiness']}")
    screen.append(
        f"🎒 Worms: {bag['worms']}  Berries: {bag['berries']} "
        f"Fish: {bag['fish']}  Reeds: {bag['reeds']}"
    )

    screen.append(CYAN + " WILDERNESS " + RESET)
    for m in messages[-3:]:
        screen.append("> " + m)

    screen.append("")
    screen.append("WASD/ARROWS Move | V Fly | B Dive | E Forage")
    screen.append("F Eat | G Drink | R Rest | SPACE Quack | N Nest | Q Quit")

    sys.stdout.write("\033[H" + "\n".join(screen) + "\033[J")
    sys.stdout.flush()

def save():
    with open(SAVE, "w") as f:
        json.dump({"duck": duck, "bag": bag, "day": day, "clock": clock}, f)

def load():
    global day, clock
    try:
        with open(SAVE) as f:
            data = json.load(f)
        duck.update(data["duck"])
        bag.update(data["bag"])
        day = data["day"]
        clock = data["clock"]
    except (OSError, ValueError, KeyError, TypeError):
        pass

def move(dx, dy):
    nx, ny = duck["x"]+dx, duck["y"]+dy
    if not (1 <= nx < W-1 and 1 <= ny < H-1):
        return

    if world[ny][nx] == "T":
        return

    duck["x"], duck["y"] = nx, ny
    duck["energy"] = max(0, duck["energy"]-1)

    if world[ny][nx] == "~":
        say("You're swimming in the pond!")
    else:
        say("Waddle waddle!")

def forage():
    x, y = duck["x"], duck["y"]
    t = world[y][x]

    if t == "*":
        bag["berries"] += 1
        world[y][x] = ","
        say("You found berries!")
    elif t == ":":
        bag["worms"] += 1
        say("You found a juicy worm!")
    elif t == "|":
        bag["reeds"] += 1
        say("You collected nesting reeds!")
    else:
        bag["worms"] += 1
        say("You dug up a worm!")

def eat():
    for item, amount in [("fish", 30), ("worms", 20), ("berries", 15)]:
        if bag[item] > 0:
            bag[item] -= 1
            duck["hunger"] = min(100, duck["hunger"]+amount)
            say("YUM! You ate " + item + ".")
            return
    say("No food! Go forage.")

def drink():
    if world[duck["y"]][duck["x"]] == "~":
        duck["thirst"] = 100
        say("You drank pond water!")
    else:
        say("Find the pond to drink.")

def rest():
    duck["energy"] = min(100, duck["energy"]+30)
    duck["health"] = min(100, duck["health"]+5)
    say("You rested in the grass.")

def dive():
    if world[duck["y"]][duck["x"]] != "~":
        say("You need water to dive!")
        return
    if random.random() < .7:
        bag["fish"] += 1
        say("You caught a fish!")
    else:
        bag["worms"] += 1
        say("You found underwater worms!")
    duck["energy"] = max(0, duck["energy"]-5)

def fly():
    if duck["energy"] < 15:
        say("Too tired to fly!")
        return
    duck["flying"] = not duck["flying"]
    say("You took flight!" if duck["flying"] else "You landed!")

def nest():
    if bag["reeds"] >= 3:
        bag["reeds"] -= 3
        say("You built a cozy nest!")
        duck["happiness"] = min(100, duck["happiness"]+20)
    else:
        say("Collect 3 reeds first!")

def update():
    global clock, day
    clock += 1
    if clock >= 1440:
        clock = 0
        day += 1
        say("A new day begins!")

    if clock % 20 == 0:
        duck["hunger"] = max(0, duck["hunger"]-1)
        duck["thirst"] = max(0, duck["thirst"]-1)

    if clock % 40 == 0:
        duck["energy"] = max(0, duck["energy"]-1)

    if duck["hunger"] == 0 or duck["thirst"] == 0:
        duck["health"] = max(0, duck["health"]-1)

def read_key():
    ready, _, _ = select.select([sys.stdin], [], [], .05)
    if not ready:
        return None
    key = sys.stdin.read(1)
    if key == "\x1b":
        ready, _, _ = select.select([sys.stdin], [], [], .02)
        if ready:
            key += sys.stdin.read(2)
    return key

def main():
    global day, clock

    generate_world()
    spawn_animals()
    load()

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)

    try:
        tty.setcbreak(fd)
        sys.stdout.write("\033[2J\033[H\033[?25l")
        sys.stdout.flush()

        while True:
            render()
            key = read_key()

            if key:
                if key in ("q", "Q"):
                    break
                elif key in ("w", "W", "\x1b[A"):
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
                elif key in ("b", "B"):
                    dive()
                elif key in ("v", "V"):
                    fly()
                elif key in ("n", "N"):
                    nest()
                elif key == " ":
                    say("QUAAAAACK!!!")

                update()

            time.sleep(.02)

    finally:
        save()
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\033[0m\033[?25h\033[2J\033[H")
        sys.stdout.flush()

    print("WADDLE WORLD SAVED. QUACK!")

if __name__ == "__main__":
    main()
