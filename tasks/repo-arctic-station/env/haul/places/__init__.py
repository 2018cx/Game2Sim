"""The place where the game is played. Its module, haul.places.station, holds

    house(seed) -> House        the rooms and all that stands in them
    perils(house) -> list       what lives there, see haul.perils
    TELLS                       lines about it for a model that is going to play there
    TITLE, INTRO                its name, and lines about it for the first card of a film
    DOCKS                       what its exits are called
    MOMENTS                     what a film says when something happens, by the names of events
    LIVELY                      names of goods that move by themselves
    ON_MAP                      colours of loose bodies on the map of a film

and haul.places.station_player holds `Player`, a script that knows how to win there. They are imported when they
are needed, and not before.
"""

from __future__ import annotations

from importlib import import_module
from typing import NamedTuple


class Moment(NamedTuple):
    """What a film says when something happens, and how it slows down around it."""

    line: str
    before: float = 1.0  # seconds of the game
    after: float = 2.5
    speed: float = 2.0
    most: int = 3  # so often in one film
    sees: str = ""  # the picture shows the body or thing of that name beside the robot


MOMENTS = {
    "dark": Moment("All extractions are done, and the lights go out", 0.3, 3.0, 2.0),
    "chases": Moment("It has seen the robot", 0.8, 2.5, 1.5),
    "searches": Moment("It has lost sight of the robot", 0.3, 2.0, 2.0, 2),
}
SEES = {  # by the names of events, where an event does not say itself which thing it is about
    **dict.fromkeys(("behind", "chases", "hears", "passes", "searches", "strikes", "stunned"), "golem"),
    **dict.fromkeys(("hisses", "explodes"), "gas bottle"),
}


def _place(what: str = ""):
    return import_module(f"haul.places.station{what}")


def house_of(seed: int = 0):
    """The house with the bodies of all that lives there."""
    house = _place().house(seed)
    house.loose = [*house.loose, *(body for peril in perils_of(house) for body in peril.loose())]
    return house


def perils_of(house) -> list:
    """New ones every time, as a game leaves its marks on them."""
    return _place().perils(house)


def tells() -> list[str]:
    return list(_place().TELLS)


def film() -> tuple[str, list[str]]:
    return _place().TITLE, list(_place().INTRO)


def docks() -> tuple[str, ...]:
    return tuple(_place().DOCKS)


def moments() -> dict[str, Moment]:
    known = {**MOMENTS, **_place().MOMENTS}
    return {what: moment._replace(sees=moment.sees or SEES.get(what, "")) for what, moment in known.items()}


def lively() -> tuple[str, ...]:
    return tuple(_place().LIVELY)


def on_map() -> dict[str, tuple[int, int, int] | None]:
    return dict(_place().ON_MAP)

