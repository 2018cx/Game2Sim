"""Plays one trial: the plan moves the world, the detectors turn motion into events, the rules keep the score."""

import math

from env import world as place
from env.detect import Held, inside
from env.rules import Game
from policies import plans

LONGEST_S = 600.0  # stops a trial that never ends, which is not a rule of the game
STILL_S = 0.5  # how long a parcel has to lie still


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    world = place.World(seed)
    way, at = 0.0, world.robot
    for parcel in world.parcels.values():
        way += math.dist(at, parcel) + math.dist(parcel, place.LOADING)
        at = place.LOADING
    seconds = way / place.SPEED + 2 * place.HANDS_S * len(world.parcels) + STILL_S
    late = seconds > Game().number["time_limit"]
    return {
        "way_m": round(way, 2), "seconds_to_win": round(seconds, 2),
        "problems": ["nobody can win before the deadline"] if late else [], "layout": world.parcels,
    }


def run(plan, seed, rules_off=()):
    world, game = place.World(seed), Game(rules_off)
    start = {name: list(where) for name, where in world.parcels.items()}
    placed = {name: Held(start_s=STILL_S) for name in world.parcels}
    moves = (plan if callable(plan) else getattr(plans, plan))(world)  # the name of a plan, or a policy of your own
    while not game.over and game.seconds < LONGEST_S:
        next(moves, None)  # a finished plan does nothing more, and the clock runs on
        game.tick(place.STEP_S)
        for name, held in placed.items():
            rests = inside(world.parcels[name], *place.AREA) and world.speeds[name] < 0.05 and world.held != name
            change = held.step(place.STEP_S, rests)
            if change:
                game.happen("placed" if change == "began" else "taken away", parcel=name)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "start": start, "events": game.events,
    }
