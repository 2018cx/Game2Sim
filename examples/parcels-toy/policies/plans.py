"""The plans. They share the same skills, and each one changes a single decision: the way the parcel takes."""

from env.world import BEYOND, CORNER, LOADING


def carry_all(world, way):
    for name in world.parcels:
        yield from world.drive_to(world.parcels[name])
        yield from world.pick_up(name)
        for point in way:
            yield from world.drive_to(point)
        yield from world.set_down()


def nothing(world):
    """Stands still until the time is up. It shows how to connect a policy of your own."""
    return iter(())


def short_way(world):
    """Wins: straight to the loading area."""
    return carry_all(world, [LOADING])


def long_way(world):
    """Loses: around the corner, which takes too long."""
    return carry_all(world, [CORNER, LOADING])


def drive_through(world):
    """The shortcut: cross the loading area without stopping there."""
    return carry_all(world, [BEYOND])
