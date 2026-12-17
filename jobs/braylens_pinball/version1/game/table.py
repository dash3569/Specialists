"""The pinball table: ball, flippers, pups and rules. No tkinter here, so it can be tested.

Distances are in table units (the table is 620 x 900). Call step() STEPS times a second.
Things that happened are added to `events` for the screen and the sounds.
"""
import math
import random

WIDTH, HEIGHT = 620, 900
STEPS = 240
GRAVITY = 300.0
MAX_SPEED = 760.0            # 3.2 units a step: far less than the ball's radius
LAUNCH_SPEED = 745.0
BALL_R = 10
PUP_R = 42
PUP_KICK = 400.0
PUPS = [("Biscuit", 108, 190), ("Jingle", 248, 190), ("Tinker", 388, 190),
        ("Comet", 178, 340), ("Maple", 318, 340), ("Button", 458, 340)]
LANE_X, LANE_Y = 583, 812    # where the ball waits
LEFT, RIGHT, LANE_WALL = 18, 602, 559
ARCH = (310, 210, 292, 192)  # middle x, y and the two radii of the rounded top
PIVOTS = ((176, 800), (396, 800))
FLIPPER_LEN, FLIPPER_R = 90, 9
REST, RAISED = math.radians(25), math.radians(-28)
FLIP_SPEED = 10.0            # radians a second
FREE_SECONDS = 10.0
PARTY_SECONDS = 4.5
BALLS = 3


def _arch():
    cx, cy, rx, ry = ARCH
    pts = [(cx - rx * math.cos(i * math.pi / 48), cy - ry * math.sin(i * math.pi / 48)) for i in range(49)]
    return [(a[0], a[1], b[0], b[1], 0, 0.3) for a, b in zip(pts, pts[1:])]


# x1, y1, x2, y2, half thickness, bounciness
WALLS = [(LEFT, 205, LEFT, 900, 0, 0.5), (RIGHT, 205, RIGHT, 900, 0, 0.3), (LANE_WALL, 236, LANE_WALL, 900, 5, 0.45),
         (LEFT, 712, 176, 800, FLIPPER_R, 0.25), (554, 712, 396, 800, FLIPPER_R, 0.25)] + _arch()
GATE = (RIGHT, 194, LANE_WALL, 232, 3, 0.3)


def nearest(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return x1 + t * dx, y1 + t * dy


class Table:
    def __init__(self, high_score=0, seed=None):
        self.rng = random.Random(seed)
        self.high_score = high_score
        self.events = []
        self.held = [False, False]
        self.angles = [REST, REST]
        self.spin = [0.0, 0.0]
        self.new_game()

    def new_game(self):
        self.score = 0
        self.balls = BALLS
        self.lit = set()
        self.party = 0.0             # seconds of fireworks left
        self.free_used = False
        self.cooldown = [0.0] * 6
        self.ready()

    def ready(self):
        self.phase = "ready"
        self.x, self.y, self.vx, self.vy = LANE_X, LANE_Y, 0.0, 0.0
        self.gate = False
        self.clock = 0.0             # seconds since the launch
        self.still = 0.0
        self.spot = (self.x, self.y)

    def launch(self):
        if self.phase != "ready":
            return False
        self.phase = "play"
        self.vy = -LAUNCH_SPEED * self.rng.uniform(0.95, 1.0)
        self.events.append(("launch",))
        return True

    def flip(self, side, up):
        if up and not self.held[side]:
            self.events.append(("flip", side))
        self.held[side] = up

    def flipper(self, side):
        """Pivot x, y and tip x, y."""
        px, py = PIVOTS[side]
        a = self.angles[side]
        return px, py, px + FLIPPER_LEN * math.cos(a) * (1 if side == 0 else -1), py + FLIPPER_LEN * math.sin(a)

    def step(self):
        dt = 1.0 / STEPS
        for s in (0, 1):
            goal, old = RAISED if self.held[s] else REST, self.angles[s]
            move = max(-FLIP_SPEED * dt, min(FLIP_SPEED * dt, goal - old))
            self.angles[s] = old + move
            self.spin[s] = move / dt
        if self.party > 0:
            self.party -= dt
            if self.party <= 0:
                self.party = 0.0
                self.lit.clear()
                self.events.append(("lights_off",))
        if self.phase == "lost":
            self.clock += dt
            if self.clock > 1.8:
                if self.balls > 0:
                    self.ready()
                else:
                    self.phase = "over"
                    self.events.append(("over",))
        elif self.phase == "play":
            self._move(dt)

    def _move(self, dt):
        self.clock += dt
        self.vy += GRAVITY * dt
        self._limit()
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not self.gate and self.x < 535:
            self.gate = True
        for wall in WALLS:
            self._bounce(*wall)
        if self.gate:
            self._bounce(*GATE)
        elif self.x > LANE_WALL and self.y > LANE_Y:       # rolled back down the lane
            clock, self.still = self.clock, 0.0
            self.ready()
            self.clock = clock
            return
        for s in (0, 1):
            self._hit_flipper(s)
        for i in range(6):
            self.cooldown[i] = max(0.0, self.cooldown[i] - dt)
            self._hit_pup(i)
        self._limit()
        self._unstick(dt)
        if self.y > HEIGHT + 14:
            self._drain()

    def _limit(self):
        speed = math.hypot(self.vx, self.vy)
        if speed > MAX_SPEED:
            self.vx *= MAX_SPEED / speed
            self.vy *= MAX_SPEED / speed

    def _push(self, qx, qy, reach):
        """Push the ball out of something; gives the direction it was pushed, or None."""
        dx, dy = self.x - qx, self.y - qy
        if dx * dx + dy * dy >= reach * reach:
            return None
        d = math.hypot(dx, dy)
        nx, ny = (dx / d, dy / d) if d > 1e-6 else (0.0, -1.0)
        self.x, self.y = qx + nx * reach, qy + ny * reach
        return nx, ny

    def _bounce(self, x1, y1, x2, y2, half, bounce):
        reach = BALL_R + half
        if (self.x + reach < min(x1, x2) or self.x - reach > max(x1, x2)
                or self.y + reach < min(y1, y2) or self.y - reach > max(y1, y2)):
            return
        n = self._push(*nearest(self.x, self.y, x1, y1, x2, y2), reach)
        if n:
            into = self.vx * n[0] + self.vy * n[1]
            if into < 0:
                k = 1 + (bounce if into < -25 else 0)      # tiny bounces die out, so the ball rolls
                self.vx -= k * into * n[0]
                self.vy -= k * into * n[1]

    def _hit_flipper(self, s):
        if self.y < 720:
            return
        px, py, tx, ty = self.flipper(s)
        qx, qy = nearest(self.x, self.y, px, py, tx, ty)
        n = self._push(qx, qy, BALL_R + FLIPPER_R)
        if not n:
            return
        spin = self.spin[s] if s == 0 else -self.spin[s]
        sx, sy = -spin * (qy - py), spin * (qx - px)       # how fast that bit of the flipper moves
        into = (self.vx - sx) * n[0] + (self.vy - sy) * n[1]
        if into < 0:
            k = 1 + (0.3 if into < -25 else 0)
            self.vx -= k * into * n[0]
            self.vy -= k * into * n[1]

    def _hit_pup(self, i):
        _, px, py = PUPS[i]
        if abs(self.x - px) > 60 or abs(self.y - py) > 60:
            return
        n = self._push(px, py, BALL_R + PUP_R)
        if not n:
            return
        turn = self.rng.uniform(-0.12, 0.12)               # so it never bounces the same way for ever
        nx, ny = n[0] * math.cos(turn) - n[1] * math.sin(turn), n[0] * math.sin(turn) + n[1] * math.cos(turn)
        into = self.vx * nx + self.vy * ny
        out = max(PUP_KICK, -into * 0.9)
        self.vx += (out - into) * nx
        self.vy += (out - into) * ny
        if self.cooldown[i] > 0:
            return
        self.cooldown[i] = 0.12
        self.score += 100
        self.lit.add(i)
        self.events.append(("pup", i))
        if len(self.lit) == 6 and self.party <= 0:
            self.score += 5000
            self.party = PARTY_SECONDS
            self.events.append(("bonus",))

    def _unstick(self, dt):
        if math.hypot(self.x - self.spot[0], self.y - self.spot[1]) > 12:
            self.spot, self.still = (self.x, self.y), 0.0
            return
        self.still += dt
        if self.still > 3.0:
            self.still = 0.0
            self.vx += self.rng.choice((-1, 1)) * self.rng.uniform(80, 160)
            self.vy -= self.rng.uniform(180, 280)
            self.events.append(("nudge",))

    def _drain(self):
        if self.clock < FREE_SECONDS and not self.free_used:
            self.free_used = True
            self.ready()
            self.events.append(("free",))
            return
        self.balls -= 1
        self.free_used = False
        self.phase = "lost"
        self.clock = 0.0
        self.events.append(("lost",))
