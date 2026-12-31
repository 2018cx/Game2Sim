"""The numbers of the rules: how much has to be brought, what a bump costs, how a dock works.

They are those of R.E.P.O. (v0.4.4 to v0.5.4), except for those marked as our own. RULES.md says
where each one comes from.
"""

from __future__ import annotations

from typing import NamedTuple

# Rules that a test can switch off, to see what they do. No game is played like that.
CAN_BE_OFF = ("golem_notices",)  # it goes its round, and neither sees nor hears the robot


# ---------------------------------------------------------------- how much has to be brought


# This share of all value, for all docks together: 70 %, times what the game sets for level 8.
QUOTA = 0.70 * 0.6757


# ---------------------------------------------------------------- what a bump costs


class Toughness(NamedTuple):
    """Both go from 0 to 100."""

    fragility: float  # the higher, the weaker a bump has to be to count
    durability: float  # the lower, the more a bump costs


GLASS = Toughness(100, 0)
DELICATE = Toughness(80, 80)
NORMAL = Toughness(50, 100)
STRONG = Toughness(40, 100)
STRONGEST = Toughness(30, 100)

SHARE = {"light": 0.01, "medium": 0.05, "heavy": 0.10}  # of the first value, at durability 100
LUCK = 0.10  # a loss may be so much higher or lower
GONE_BELOW = 0.15  # a thing falls to pieces when less than this share of its value is left
GRACE_S = 0.5  # after a thing is taken for the first time, nothing hurts it

# How much faster or slower a thing has to get within 0.02 s, for a fragility of 50. A thing that is
# twice as fragile feels every bump twice as strongly. In the simulator these are falls from about
# 3.1, 5.4 and 8.3 cm, and for glass from 0.8, 1.5 and 2.1 cm.
BUMP_MPS = {"light": 0.75, "medium": 1.00, "heavy": 1.25}
BUMP_WITHIN_S = 0.02
ONE_BUMP_S = 0.25  # our own: what follows within this time belongs to the same bump


def strength(jolt: float, tough: Toughness) -> str | None:
    """How hard a sudden change of speed, in metres per second, hits a thing."""
    felt = jolt * tough.fragility / 50
    return next((name for name in ("heavy", "medium", "light") if felt >= BUMP_MPS[name]), None)


def loss(first_value: float, strong: str, tough: Toughness, luck: float = 0.0) -> float:
    """Dollars that a bump costs. `luck` goes from -1 to 1."""
    share = SHARE[strong] * (1 + 9 * (100 - tough.durability) / 100)
    return first_value * share * (1 + LUCK * luck)


# ---------------------------------------------------------------- extraction


SETTLE_S = 1.5  # the goal has to be met for so long
COUNTDOWN_S = 3.0  # then the press comes down after so long; no source is sure about this one
