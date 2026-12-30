"""A stand-in for a simulator: points that move on a flat floor. It has no physics.

A real task puts Isaac Lab, MuJoCo, or another simulator here, with a robot that has to grip and carry.
"""

import math
import random

STEP_S = 0.05
SPEED = 1.0  # m/s
HANDS_S = 2.0  # time to pick up a parcel or to set it down
AREA = ((6.0, -1.0), (8.0, 1.0))
LOADING, CORNER, BEYOND = (7.0, 0.0), (3.5, 6.0), (9.0, 0.0)


class World:
    def __init__(self, seed):
        chance = random.Random(seed)
        self.robot = (0.0, 0.0)
        self.parcels = {name: (chance.uniform(-1, 1), chance.uniform(-2, 2)) for name in ("A", "B")}
        self.speeds = dict.fromkeys(self.parcels, 0.0)
        self.held = None

    # What the robot can do. Every plan uses these three, so plans differ only in what they decide.
    def drive_to(self, goal):
        while self.robot != goal:
            far = math.dist(self.robot, goal)
            part = min(1.0, SPEED * STEP_S / far)
            self.robot = tuple(a + (b - a) * part for a, b in zip(self.robot, goal))
            if self.held:
                self.parcels[self.held], self.speeds[self.held] = self.robot, SPEED
            yield

    def pick_up(self, name):
        yield from self._wait()
        self.held = name

    def set_down(self):
        self.speeds[self.held] = 0.0
        yield from self._wait()
        self.held = None

    def _wait(self):
        for _ in range(round(HANDS_S / STEP_S)):
            yield
