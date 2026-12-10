#!/usr/bin/env python3
"""Generates the obby map: src/workspace/Obby.model.json

Run from anywhere:  python3 tools/build_map.py

Every stage is laid out in its own local space, measured from the center of its
checkpoint pad:
    r   = studs to the right      f = studs forward      top = height of the
                                                         surface you stand on
The script also walks the intended route and fails if a jump is not possible
with the default character (WalkSpeed 16, JumpPower 50).
"""

import json
import math
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "src" / "workspace" / "Obby.model.json"

START = (0.0, 500.0, 0.0)  # the whole course floats in the sky
PAD = 12  # checkpoint pads are PAD x PAD studs

WALK_SPEED = 16
JUMP_POWER = 50
GRAVITY = 196.2
JUMP_SAFETY = 0.85  # only use 85% of the theoretical jump distance

# Classic BrickColors
RED = (196, 40, 28)
BLUE = (13, 105, 172)
YELLOW = (245, 205, 48)
GREEN = (75, 151, 75)
ORANGE = (218, 133, 65)
PURPLE = (107, 50, 124)
WHITE = (242, 243, 243)
GREY = (163, 162, 165)
DARK_GREY = (99, 95, 98)
BLACK = (27, 42, 53)
LAVA = (255, 0, 0)
RAINBOW = [RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE]

# heading -> (forward, right) as (x, z)
HEADINGS = {
    "N": ((0, -1), (1, 0)),
    "E": ((1, 0), (0, 1)),
    "S": ((0, 1), (-1, 0)),
}


def max_gap(rise):
    """Longest edge-to-edge jump that lands `rise` studs higher."""
    inside = JUMP_POWER**2 - 2 * GRAVITY * rise
    if inside < 0:
        return -1
    air_time = (JUMP_POWER + math.sqrt(inside)) / GRAVITY
    return WALK_SPEED * air_time * JUMP_SAFETY


class Stage:
    def __init__(self, number, name, origin, heading, pad_size=PAD):
        self.number = number
        self.name = name
        self.origin = origin
        self.forward, self.right = HEADINGS[heading]
        self.children = []
        self.counts = {}
        half = pad_size / 2
        self.route = [("pad", 0, 0, pad_size, pad_size, 0, False)]

        self.part(
            "Checkpoint", 0, 0, 0, pad_size, pad_size,
            YELLOW if pad_size > PAD else RAINBOW[(number - 1) % len(RAINBOW)],
            class_name="SpawnLocation",
            tags=["Checkpoint", "Studded"],
            attributes={
                "Stage": {"Float64": number},
                "StageName": {"String": name},
            },
            properties={
                "Neutral": True,
                "Enabled": True,
                "AllowTeamChangeOnTouch": False,
                "Duration": 0,
            },
        )
        if pad_size == PAD:
            self.sign(f"Stage {number}\n{name}", -half + 2.5, half - 0.5, 2, 5, 3)

    def world(self, r, f):
        return (
            self.origin[0] + self.right[0] * r + self.forward[0] * f,
            self.origin[2] + self.right[1] * r + self.forward[1] * f,
        )

    def part(self, name, r, f, top, width, length, color, height=1, class_name="Part",
             tags=(), attributes=None, properties=None, children=None):
        x, z = self.world(r, f)
        y = self.origin[1] + top - height / 2
        rx, rz = self.right
        fx, fz = self.forward
        self.counts[name] = self.counts.get(name, 0) + 1
        props = {
            "Anchored": True,
            "Size": [width, height, length],
            "CFrame": {
                "CFrame": {
                    "position": [x, y, z],
                    # rows of the rotation matrix; columns are right, up, back
                    "orientation": [[rx, 0, -fx], [0, 1, 0], [rz, 0, -fz]],
                }
            },
            "Color": [round(c / 255, 4) for c in color],
            "Material": "Plastic",
        }
        if tags:
            props["Tags"] = list(tags)
        props.update(properties or {})
        node = {"name": f"{name}{self.counts[name]}" if name != "Checkpoint" else name,
                "className": class_name, "properties": props}
        if attributes:
            node["attributes"] = attributes
        if children:
            node["children"] = children
        self.children.append(node)

    def sign(self, text, r, f, bottom, width, height, color=WHITE, text_color=BLACK):
        """A board that faces a player walking forward."""
        self.part(
            "Sign", r, f, bottom + height, width, 0.4, color, height=height,
            properties={"CanCollide": False, "CanTouch": False},
            children=[{
                "name": "Gui",
                "className": "SurfaceGui",
                "properties": {"Face": "Back", "SizingMode": "PixelsPerStud", "PixelsPerStud": 40},
                "children": [{
                    "name": "Label",
                    "className": "TextLabel",
                    "properties": {
                        "Size": {"UDim2": [[1, 0], [1, 0]]},
                        "BackgroundTransparency": 1,
                        "FontFace": {"Font": {
                            "family": "rbxasset://fonts/families/LegacyArial.json",
                            "weight": "Bold",
                            "style": "Normal",
                        }},
                        "Text": text,
                        "TextScaled": True,
                        "TextColor3": [round(c / 255, 4) for c in text_color],
                    },
                }],
            }],
        )
        if bottom <= 2:
            self.part("Post", r, f, bottom, 0.4, 0.4, DARK_GREY, height=bottom,
                      properties={"CanCollide": False, "CanTouch": False})

    # --- things on the route -------------------------------------------------

    def visit(self, label, r, f, width, length, top, walk=False):
        """Record a surface on the route. walk=True means no jump is needed."""
        self.route.append((label, r, f, width, length, top, walk))

    def brick(self, r, f, top, width, length, color, walk=False, tags=("Studded",), name="Brick", **kw):
        self.part(name, r, f, top, width, length, color, tags=tags, **kw)
        self.visit(name, r, f, width, length, top, walk)

    def fade(self, r, f, top, size, color):
        self.brick(r, f, top, size, size, color, tags=("Studded", "FadeBrick"), name="FadeBrick")

    def lava(self, r, f, top, width, length, height=1):
        self.part("Lava", r, f, top, width, length, LAVA, height=height, tags=["Kill"])

    def conveyor(self, f, length, top, width, speed):
        """A belt that pushes players backward."""
        self.brick(0, f, top, width, length, DARK_GREY, walk=True, tags=("Conveyor",), name="Conveyor",
                   attributes={"Velocity": {"Vector3": [-self.forward[0] * speed, 0, -self.forward[1] * speed]}})

    def mover(self, start, end, size, period, color):
        """A platform that glides between two (r, f, top) points."""
        (r0, f0, t0), (r1, f1, t1) = start, end
        dr, df, dy = r1 - r0, f1 - f0, t1 - t0
        self.part("Mover", r0, f0, t0, size, size, color, tags=["Mover"], attributes={
            "Travel": {"Vector3": [
                self.right[0] * dr + self.forward[0] * df, dy,
                self.right[1] * dr + self.forward[1] * df,
            ]},
            "Period": {"Float64": period},
        })
        # A sideways mover is boarded and left anywhere along its sweep.
        if dr and not df and not dy:
            self.visit("Mover", (r0 + r1) / 2, f0, size + abs(dr), size, t0)
        else:
            self.visit("Mover", r0, f0, size, size, t0)
            self.visit("Mover (far end)", r1, f1, size, size, t1, walk=True)

    def truss(self, f, bottom, height):
        assert height % 2 == 0
        self.part("Truss", 0, f, bottom + height, 2, 2, GREY, height=height, class_name="TrussPart")

    def spinner(self, f, top, length, speed):
        self.part("Hub", 0, f, top + 3, 2, 2, BLACK, height=3)
        self.part("Spinner", 0, f, top + 1.5, length, 1, LAVA, tags=["Kill", "Spinner"],
                  attributes={"Speed": {"Float64": speed}}, properties={"CanCollide": False})

    # --- finishing -----------------------------------------------------------

    def finish(self, f, top, next_size=PAD, walk=False):
        """Check the route and return the next pad's origin."""
        self.visit("next pad", 0, f, next_size, next_size, top, walk)
        for a, b in zip(self.route, self.route[1:]):
            gap = math.hypot(max(0, abs(a[1] - b[1]) - (a[3] + b[3]) / 2),
                             max(0, abs(a[2] - b[2]) - (a[4] + b[4]) / 2))
            rise = b[5] - a[5]
            where = f"stage {self.number} ({self.name}): {a[0]} at f={a[2]} -> {b[0]} at f={b[2]}"
            if b[6]:
                # rides are checked by their own two ends
                if "far end" not in b[0] and (gap > 0.01 or (abs(rise) > 0.01 and b[0] != "Ledge")):
                    raise SystemExit(f"NOT CONNECTED {where}: gap {gap:.2f}, rise {rise:.2f}")
            elif gap > max_gap(rise):
                raise SystemExit(f"IMPOSSIBLE JUMP {where}: gap {gap:.2f}, rise {rise:.2f}, "
                                 f"limit {max_gap(rise):.2f}")
        x, z = self.world(0, f)
        return (x, self.origin[1] + top, z)

    def model(self):
        return {"name": f"Stage{self.number:02d}", "className": "Folder", "children": self.children}


# --- the stages --------------------------------------------------------------

def easy_jumps(s):
    s.sign("CLASSIC OBBY\nDon't fall off!", 0, 30, 14, 28, 9, BLUE, WHITE)
    for i in range(5):
        s.brick(0, 12 + 8 * i, 0, 4, 4, RAINBOW[i])
    return s.finish(56, 0)


def lava_hurdles(s):
    s.brick(0, 28, 0, 8, 44, GREY, walk=True)
    for f in (14, 23, 32, 41):
        s.lava(0, f, 1, 8, 2)
    return s.finish(56, 0, walk=True)


def zig_zag(s):
    for i in range(7):
        s.brick(-3 if i % 2 == 0 else 3, 11.5 + 6 * i, i + 1, 3, 3, BLUE if i % 2 == 0 else YELLOW)
    return s.finish(59, 8)


def balance_beams(s):
    s.brick(0, 13, 0, 1, 14, BLACK, walk=True)
    s.brick(3, 20.5, 0, 7, 1, YELLOW, walk=True)
    s.brick(6, 28, 0, 1, 14, BLACK, walk=True)
    s.brick(3, 35.5, 0, 7, 1, YELLOW, walk=True)
    s.brick(0, 43, 0, 1, 14, BLACK, walk=True)
    return s.finish(56, 0, walk=True)


def stairway(s):
    for i in range(6):
        s.brick(0, 11.5 + 7.5 * i, 4 * (i + 1), 5, 4, RAINBOW[i])
    return s.finish(60.5, 27)


def disappearing_bricks(s):
    for i in range(5):
        s.fade(0, 12.5 + 9 * i, 0, 5, RAINBOW[i])
    return s.finish(61, 0)


def conveyor_chaos(s):
    s.conveyor(28, 44, 0, 8, 8)
    for f in (17, 29, 41):
        s.lava(0, f, 1, 8, 1.5)
    return s.finish(56, 0, walk=True)


def truss_tower(s):
    s.brick(0, 13, 0, 6, 6, GREEN)
    s.truss(17, 0, 24)
    s.visit("Ledge", 0, 17, 2, 2, 24, walk=True)
    s.brick(0, 22, 24, 8, 8, GREEN, walk=True)
    s.brick(0, 33, 24, 6, 6, ORANGE)
    s.truss(37, 24, 20)
    s.visit("Ledge", 0, 37, 2, 2, 44, walk=True)
    s.brick(0, 42, 44, 8, 8, ORANGE, walk=True)
    return s.finish(56, 44)


def moving_platforms(s):
    s.mover((0, 13, 0), (0, 23, 0), 6, 6, BLUE)
    s.brick(0, 32, 0, 4, 4, YELLOW)
    s.mover((-9, 41, 0), (9, 41, 0), 6, 6, RED)
    s.brick(0, 50, 0, 4, 4, YELLOW)
    s.mover((0, 59, 0), (0, 59, 14), 6, 7, GREEN)
    return s.finish(72, 14)


def pick_a_door(s):
    s.brick(0, 12, 0, 22, 12, GREY, walk=True)
    # Wall with three doorways
    for r, width in ((-10.25, 1.5), (-3.5, 2), (3.5, 2), (10.25, 1.5)):
        s.part("Wall", r, 17.5, 9, width, 1, RED, height=9)
    s.part("Wall", 0, 17.5, 11, 22, 1, RED, height=2)
    for r, color in ((-7, BLUE), (0, YELLOW), (7, GREEN)):
        s.part("Door", r, 17.5, 9, 5, 0.6, color, height=9,
               properties={"CanCollide": False, "CanTouch": False})
    # Only the floor behind the right-hand door is solid
    s.brick(7, 25, 0, 7, 14, GREY, walk=True)
    for r in (-7, 0):
        s.part("FakeFloor", r, 25, 0, 7, 14, GREY, tags=["Studded"],
               properties={"CanCollide": False, "CanTouch": False})
    for r in (-3.5, 3.5):
        s.part("Divider", r, 25, 9, 0.6, 14, RED, height=9)
    # Kept to the right so it stays clear of the next stage
    s.brick(5.25, 35, 0, 10.5, 6, GREY, walk=True)
    return s.finish(44, 0, walk=True)


def lava_spinners(s):
    s.brick(0, 19, 0, 20, 20, WHITE)
    s.spinner(19, 0, 18, 1.2)
    s.brick(0, 43, 0, 20, 20, GREY)
    s.spinner(43, 0, 18, -1.7)
    return s.finish(62, 0)


def lava_pillars(s):
    s.lava(0, 28, -6, 18, 40)
    for i, r in enumerate((0, 2.5, -1, 3, 0, -2)):
        s.brick(r, 11.75 + 7 * i, 0, 2.5, 2.5, BLACK, height=6)
    return s.finish(58, 0)


def lava_checkerboard(s):
    rows = [
        "XXSXX",
        "XSSXX",
        "XSXXX",
        "XXXXX",  # jump over this row
        "XSXXX",
        "XSSSX",
        "XXXSX",
        "XXXSX",
    ]
    for i, row in enumerate(rows):
        for j, tile in enumerate(row):
            r, f = (j - 2) * 4, 8 + 4 * i
            if tile == "S":
                s.part("Tile", r, f, 0, 4, 4, WHITE, tags=["Studded"])
            else:
                s.lava(r, f, -0.3, 4, 4)
    for step, (row, col) in enumerate([(0, 2), (1, 2), (1, 1), (2, 1), (4, 1), (5, 1), (5, 2), (5, 3), (6, 3), (7, 3)]):
        assert rows[row][col] == "S"
        s.visit("Tile", (col - 2) * 4, 8 + 4 * row, 4, 4, 0, walk=(row, col) != (4, 1))
    return s.finish(44, 0, walk=True)


def the_gauntlet(s):
    s.fade(0, 12, 0, 4, PURPLE)
    s.fade(0, 20, 0, 4, PURPLE)
    s.brick(0, 29, 0, 6, 6, BLUE)
    s.mover((-8, 39, 0), (8, 39, 0), 6, 5, RED)
    s.brick(0, 49, 0, 6, 6, BLUE)
    s.truss(53, 0, 24)
    s.visit("Ledge", 0, 53, 2, 2, 24, walk=True)
    s.brick(0, 58, 24, 8, 8, GREEN, walk=True)
    s.conveyor(74, 24, 24, 6, 8)
    s.lava(0, 70, 25, 6, 1.5)
    s.lava(0, 80, 25, 6, 1.5)
    for f in (91.5, 98, 104.5):
        s.brick(0, f, 24, 2, 2, YELLOW)
    return s.finish(122, 24, next_size=24)


def winners(s):
    s.sign("YOU WIN!", 0, 11, 8, 20, 6, YELLOW, RED)
    for r in (-11, 11):
        for f in (-11, 11):
            s.part("Column", r, f, 14, 2, 2, WHITE, height=14)
    # Trophy
    s.part("Trophy", -7, 0, 1, 4, 4, BLACK)
    s.part("Trophy", -7, 0, 4, 1, 1, YELLOW, height=3)
    s.part("Trophy", -7, 0, 7, 3, 3, YELLOW, height=3)
    # Off the main pad so nobody respawns on top of it
    s.brick(0, 16, 0, 8, 8, GREEN, walk=True, tags=("Studded", "Restart"), name="Restart")
    s.sign("Walk here to\nplay again", 0, 19.5, 2, 7, 3)


COURSE = [
    ("Easy Jumps", "N", easy_jumps),
    ("Lava Hurdles", "N", lava_hurdles),
    ("Zig Zag", "N", zig_zag),
    ("Balance Beams", "N", balance_beams),
    ("Stairway", "E", stairway),
    ("Disappearing Bricks", "S", disappearing_bricks),
    ("Conveyor Chaos", "S", conveyor_chaos),
    ("Truss Tower", "S", truss_tower),
    ("Moving Platforms", "S", moving_platforms),
    ("Pick a Door", "E", pick_a_door),
    ("Lava Spinners", "N", lava_spinners),
    ("Lava Pillars", "N", lava_pillars),
    ("Lava Checkerboard", "N", lava_checkerboard),
    ("The Gauntlet", "N", the_gauntlet),
]


def main():
    origin = START
    models = []
    for number, (name, heading, build) in enumerate(COURSE, start=1):
        stage = Stage(number, name, origin, heading)
        origin = build(stage)
        models.append(stage.model())

    final = Stage(len(COURSE) + 1, "Winners", origin, "N", pad_size=24)
    winners(final)
    models.append(final.model())

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({"className": "Folder", "children": models}, indent=1) + "\n")
    parts = sum(len(m["children"]) for m in models)
    print(f"OK: {len(COURSE)} stages + winners, {parts} parts, every jump is possible")


if __name__ == "__main__":
    main()
