"""The pinball table: ball, flippers, pups and rules. No tkinter here, so it can be tested.

Distances are in table units (the table is 680 x 900). Call step() STEPS times a second.
Things that happened are added to `events` for the screen and the sounds.
"""
import bisect
import math
import random

WIDTH, HEIGHT = 680, 900
STEPS = 240
GRAVITY = 300.0
MAX_SPEED = 760.0            # 3.2 units a step: far less than the ball's radius
LAUNCH_SPEED = 745.0
BALL_R = 10
PUP_R = 36
PUP_KICK = 400.0
PUPS = [("Biscuit", 108, 172), ("Jingle", 232, 232), ("Tinker", 532, 300),
        ("Comet", 392, 208), ("Maple", 312, 340), ("Button", 106, 388)]
LANE_X, LANE_Y = 643, 812    # where the ball waits
LEFT, RIGHT, LANE_WALL = 18, 662, 619
MIDDLE = 316                 # half way between the flippers
ARCH = (340, 210, 322, 192)  # middle x, y and the two radii of the rounded top
PIVOTS = ((206, 800), (426, 800))
FLIPPER_LEN, FLIPPER_R = 90, 9
REST, RAISED = math.radians(25), math.radians(-28)
FLIP_SPEED = 10.0            # radians a second
# Aiming: where the ball sits on the flipper decides where it goes. Near the hinge: up its own side; near the tip: across.
AIM_MIDDLE = 44                         # this far along the flipper, the ball goes straight up
AIM_TURN = math.radians(1.0)            # and this much further round for every unit nearer the tip
SHOT_SPEED = 700.0                      # a good flip is at least this fast
RAMP_HELP = 42.0                        # a shot passing this close to the middle of a ramp's mouth is helped in
FREE_SECONDS = 10.0
PARTY_SECONDS = 4.5
BALLS = 3

# Side kickers above the flippers: top, bottom outside, bottom inside. The long side kicks.
SLINGS = [((78, 592), (78, 684), (166, 732)), ((554, 592), (554, 684), (466, 732))]
SLING_KICK = 250.0            # more than this and the two can bat the ball to and fro for ever
# Three rollover lanes at the top
LETTERS = [("J", 270, 112), ("O", 320, 112), ("Y", 370, 112)]
POSTS = [(x, 94, x, 130) for x in (245, 295, 345, 395)]
# Presents that drop when hit: the middle of each, and the line they stand on
GIFTS = [(498, 449), (525, 460), (552, 471)]
SPINNER = (380, 352, 27)     # middle x, y and half its width
HOLE = (312, 462)            # Santa's workshop
HOLE_SECONDS = 1.3

# The ramps: the ball rides along the middle of each path, from the mouth, over the top, and down to a flipper.
RAMP_PATHS = [[(224, 540), (206, 484), (188, 405), (164, 322), (126, 270), (80, 258), (48, 294), (38, 370), (37, 460), (39, 560), (48, 640)],
              [(426, 520), (444, 458), (458, 372), (470, 280), (486, 188), (522, 132), (570, 140), (594, 204), (597, 320), (597, 450), (596, 560), (584, 640)]]
RAMP_HALF = 20               # half the width of a ramp
RAMP_CLIMB = 20.0            # extra pull on the way up, because a ramp is steeper than the table
RAMP_DOWN_SPEED = 330.0


def curve(points, steps=16):
    """A smooth line through the points."""
    out, n = [], len(points)
    for i in range(n - 1):
        p = [points[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2)]
        for j in range(steps):
            t = j / steps
            out.append(tuple(0.5 * (2 * p[1][d] + (p[2][d] - p[0][d]) * t
                       + (2 * p[0][d] - 5 * p[1][d] + 4 * p[2][d] - p[3][d]) * t * t
                       + (3 * p[1][d] - p[0][d] - 3 * p[2][d] + p[3][d]) * t ** 3) for d in (0, 1)))
    return out + [points[-1]]


class Ramp:
    def __init__(self, points):
        self.path = curve(points)
        self.far = [0.0]
        for a, b in zip(self.path, self.path[1:]):
            self.far.append(self.far[-1] + math.dist(a, b))
        self.length = self.far[-1]
        self.top = self.far[min(range(len(self.path)), key=lambda i: self.path[i][1])]

    def at(self, s):
        """x, y and the direction of the path, s units from the mouth."""
        s = max(0.0, min(self.length, s))
        i = max(0, min(len(self.path) - 2, bisect.bisect_right(self.far, s) - 1))
        a, b, d = self.path[i], self.path[i + 1], self.far[i + 1] - self.far[i]
        f = (s - self.far[i]) / d
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, (b[0] - a[0]) / d, (b[1] - a[1]) / d

    def side(self, s, off):
        x, y, tx, ty = self.at(s)
        return x - ty * off, y + tx * off

    def box(self):
        """Left, top, right, bottom of the picture of this ramp."""
        xs, ys = [p[0] for p in self.path], [p[1] for p in self.path]
        return tuple(round(v / 5) * 5 for v in (min(xs) - 35, min(ys) - 35, max(xs) + 35, max(ys) + 35))

    def walls(self):
        """What a ball on the table bumps into: both sides of the mouth, and a pointed back."""
        out = []
        for off in (-RAMP_HALF - 4, RAMP_HALF + 4):
            a, b = self.side(0, off), self.side(62, off)
            out += [(*a, *b, 4, .4), (*b, *self.side(92, 0), 4, .4)]
        return out


RAMPS = [Ramp(p) for p in RAMP_PATHS]


def _arch():
    cx, cy, rx, ry = ARCH
    pts = [(cx - rx * math.cos(i * math.pi / 48), cy - ry * math.sin(i * math.pi / 48)) for i in range(49)]
    return [(a[0], a[1], b[0], b[1], 0, 0.3) for a, b in zip(pts, pts[1:])]


# x1, y1, x2, y2, half thickness, bounciness
GUIDES = [(LEFT, 700, *PIVOTS[0]), (614, 700, *PIVOTS[1])]
WALLS = ([(LEFT, 205, LEFT, 900, 0, 0.5), (RIGHT, 205, RIGHT, 900, 0, 0.3), (LANE_WALL, 236, LANE_WALL, 900, 5, 0.45)]
         + [(*g, FLIPPER_R, 0.25) for g in GUIDES] + _arch() + [(*p, 4, 0.4) for p in POSTS]
         + [w for r in RAMPS for w in r.walls()]
         + [(*a, *b, 5, 0.4) for s in SLINGS for a, b in ((s[0], s[1]), (s[1], s[2]))])
GATE = (RIGHT, 194, LANE_WALL, 232, 3, 0.3)
_gx, _gy = (c / math.dist(GIFTS[0], GIFTS[2]) for c in (GIFTS[2][0] - GIFTS[0][0], GIFTS[2][1] - GIFTS[0][1]))
GIFT_WALLS = [(x - _gx * 11, y - _gy * 11, x + _gx * 11, y + _gy * 11, 6, 0.5) for x, y in GIFTS]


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
        self.letters = set()
        self.gifts = {0, 1, 2}       # the presents still standing
        self.gift_wait = 0.0
        self.wait = {}               # short rests, so one touch only counts once
        self.spin_speed, self.spin_turn, self.spin_count = 0.0, 0.0, 0
        self.ready()

    def ready(self):
        self.phase = "ready"
        self.x, self.y, self.vx, self.vy = LANE_X, LANE_Y, 0.0, 0.0
        self.gate = False
        self.shot = None             # a flip that is sending the ball off: side, how far along the flipper, steps since it touched
        self.ramp = None             # (which ramp) while the ball is riding one
        self.in_hole = 0.0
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
        for name in list(self.wait):
            self.wait[name] -= dt
            if self.wait[name] <= 0:
                del self.wait[name]
        if self.gift_wait > 0:
            self.gift_wait -= dt
            if self.gift_wait <= 0:
                self.gifts = {0, 1, 2}
        self._spin(dt)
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
        if self.ramp is not None:
            self._ride(dt)
            return
        if self.in_hole > 0:
            self.in_hole -= dt
            if self.in_hole <= 0:
                turn = math.radians(self.rng.uniform(28, 50)) * self.rng.choice((-1, 1))
                self.vx, self.vy = 430 * math.sin(turn), -430 * math.cos(turn)
                self.wait["hole"] = 1.0
                self.events.append(("kickout",))
            return
        old_y = self.y
        self.vy += GRAVITY * dt
        self._limit()
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not self.gate and self.x < 595:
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
            self._hit_sling(s)
        if self.shot:
            self.shot[2] += 1
            if self.shot[2] > 2:
                side, along, _ = self.shot
                self.shot = None
                if self.vy < -280:
                    self._aim(side, along)
        self._features(old_y)
        if self.ramp is not None or self.in_hole > 0:
            return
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

    def gain(self, points, x, y):
        self.score += points
        self.events.append(("points", points, x, y))

    def _hit_sling(self, s):
        a, _, c = SLINGS[s]
        if not 575 < self.y < 750 or self.x + 15 < min(a[0], c[0]) or self.x - 15 > max(a[0], c[0]):
            return
        qx, qy = nearest(self.x, self.y, *a, *c)
        n = self._push(qx, qy, BALL_R + 5)
        if not n:
            return
        into = self.vx * n[0] + self.vy * n[1]
        out = -into * 0.4
        if into < -50 and a[1] + 10 < qy < c[1] - 8 and ("sling", s) not in self.wait:   # the rounded ends don't kick
            out = SLING_KICK * self.rng.uniform(0.8, 1.05)
            self.wait["sling", s] = 0.15
            self.score += 50
            self.events.append(("sling", s))
        if into < 0:
            self.vx += (out - into) * n[0]
            self.vy += (out - into) * n[1]

    def _features(self, old_y):
        """Ramps, lanes, presents, the spinner and the workshop."""
        x, y = self.x, self.y
        for i, ramp in enumerate(RAMPS):                      # rolling into the mouth of a ramp
            ex, ey, tx, ty = ramp.at(0)
            along, across = (x - ex) * tx + (y - ey) * ty, -(x - ex) * ty + (y - ey) * tx
            speed = self.vx * tx + self.vy * ty
            if 0 <= along <= 34 and abs(across) < 15 and speed > 60:
                self.ramp, self.ramp_at, self.ramp_speed, self.ramp_off, self.ramp_done = i, along, math.hypot(self.vx, self.vy), across, False
                self.still = 0.0
                self.events.append(("ramp", i))
                return
        if 100 < y < 126:
            for i, (_, lx, _) in enumerate(LETTERS):
                if abs(x - lx) < 18 and ("letter", i) not in self.wait:
                    self.wait["letter", i] = 0.8
                    self.letters.add(i)
                    self.gain(200, lx, 112)
                    self.events.append(("letter", i))
                    if len(self.letters) == 3:
                        self.letters = set()
                        self.gain(2000, 320, 70)
                        self.events.append(("joy",))
        if 420 < y < 510 and x > 470:
            for i in sorted(self.gifts):
                before = self.vx, self.vy
                self._bounce(*GIFT_WALLS[i])
                if before != (self.vx, self.vy):
                    self.gifts.discard(i)
                    self.gain(500, *GIFTS[i])
                    self.events.append(("gift", i))
                    if not self.gifts:
                        self.gift_wait = 1.5
                        self.gain(3000, GIFTS[1][0], GIFTS[1][1] - 30)
                        self.events.append(("all_gifts",))
        sx, sy, half = SPINNER
        if abs(x - sx) < half and (old_y - sy) * (y - sy) <= 0 and old_y != y and abs(self.vy) > 40:
            self.spin_speed = max(abs(self.spin_speed), abs(self.vy) / 55) * (1 if self.vy > 0 else -1)
        if "hole" not in self.wait and math.hypot(x - HOLE[0], y - HOLE[1]) < 11 and math.hypot(self.vx, self.vy) < 520:
            self.x, self.y, self.vx, self.vy = *HOLE, 0.0, 0.0
            self.in_hole, self.still = HOLE_SECONDS, 0.0
            self.gain(1000, HOLE[0], HOLE[1] - 24)
            self.events.append(("hole",))

    def _spin(self, dt):
        """The spinner slows down by itself; every half turn scores."""
        if not self.spin_speed:
            return
        self.spin_turn += self.spin_speed * dt
        self.spin_speed *= 1 - 0.9 * dt
        if int(abs(self.spin_turn) * 2) != self.spin_count:
            self.spin_count = int(abs(self.spin_turn) * 2)
            if self.phase == "play":
                self.score += 10
                self.events.append(("spin",))
        if abs(self.spin_speed) < 0.7:                        # stops flat, facing the player
            self.spin_speed, self.spin_turn, self.spin_count = 0.0, 0.0, 0

    def _ride(self, dt):
        """Rolling along a ramp: up if fast enough, or back down and out of the mouth."""
        ramp = RAMPS[self.ramp]
        _, _, tx, ty = ramp.at(self.ramp_at)
        self.ramp_speed += (GRAVITY * ty - (RAMP_CLIMB if self.ramp_at < ramp.top else 0)) * dt
        past = self.ramp_at > ramp.top
        if past:                                              # over the top: always rolls on, gently
            self.ramp_speed = max(60.0, min(self.ramp_speed, max(RAMP_DOWN_SPEED, self.ramp_speed - 900 * dt)))
            if not self.ramp_done:
                self.ramp_done = True
                x, y, _, _ = ramp.at(ramp.top)
                self.gain(1000 if self.ramp == 0 else 1500, x, y)
                self.events.append(("over_the_top", self.ramp))
        self.ramp_at += self.ramp_speed * dt
        self.ramp_off *= 1 - 5 * dt
        x, y, tx, ty = ramp.at(self.ramp_at)
        self.x, self.y = x - ty * self.ramp_off, y + tx * self.ramp_off
        self.vx, self.vy = tx * self.ramp_speed, ty * self.ramp_speed
        if self.ramp_at < 0 or self.ramp_at >= ramp.length:
            self.ramp = None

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
        if self.spin[s] < 0 and n[1] < 0:
            self.shot = [s, self.shot[1] if self.shot else math.hypot(qx - px, qy - py), 0]
        else:
            self.shot = None                               # only resting on it, or bouncing off it
        into = (self.vx - sx) * n[0] + (self.vy - sy) * n[1]
        if into < 0:
            k = 1 + (0.3 if into < -25 else 0)
            self.vx -= k * into * n[0]
            self.vy -= k * into * n[1]

    def _aim(self, side, along):
        """The ball has just left a flipper that was going up."""
        speed = math.hypot(self.vx, self.vy)
        if along > 22:
            speed = max(speed, SHOT_SPEED)
        turn = max(-0.4, min(0.85, (along - AIM_MIDDLE) * AIM_TURN)) * (1 if side == 0 else -1)
        for ramp in RAMPS:
            mx, my, _, _ = ramp.at(4)
            up = speed * math.cos(turn)
            if self.y - my < 100 or up * up <= 2 * GRAVITY * (self.y - my):
                continue
            flight = (up - math.sqrt(up * up - 2 * GRAVITY * (self.y - my))) / GRAVITY
            if abs(self.x + speed * math.sin(turn) * flight - mx) < RAMP_HELP:
                for _ in range(8):                         # the exact direction that rolls into the mouth
                    turn = math.asin(max(-0.9, min(0.9, (mx - self.x) / (speed * flight))))
                    up = speed * math.cos(turn)
                    flight = (up - math.sqrt(max(0.0, up * up - 2 * GRAVITY * (self.y - my)))) / GRAVITY
                break
        self.vx, self.vy = speed * math.sin(turn), -speed * math.cos(turn)

    def _hit_pup(self, i):
        _, px, py = PUPS[i]
        if abs(self.x - px) > 50 or abs(self.y - py) > 50:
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
