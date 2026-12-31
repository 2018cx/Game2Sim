"""What the films say about a game. Needs no simulator."""

from __future__ import annotations

from haul.places import film

PLAYERS = {  # by the names of the plans in policies/plans.py
    "wait_and_cross": "The robot is driven by a script that knows where everything is. It crosses the hall when the golem looks away.",
    "never_wait": "The robot is driven by the script that wins, but it plays as if there were no golem.",
    "one_dock": "The robot is driven by a script that brings everything to the near dock and never enters the hall.",
}


def source(results: dict) -> list[str]:
    """Two short lines that stay in the picture."""
    return ["Isaac Lab", "played by a script" if results.get("plan") in PLAYERS else "played by a model"]


def first_words(record) -> tuple[str, list[str]]:
    """The title of the first card and its lines."""
    title, lines = film()
    results = record.results
    return title, [
        f"Bring goods worth ${results['quota'] // results['exits']:,} to each of two docks, then drive back to the truck.",
        *lines,
        PLAYERS.get(results.get("plan"), "The robot is driven by a model."),
        "All motion is physics. What damage costs follows the rules of R.E.P.O.",
    ]


def last_words(record) -> tuple[str, list[str]]:
    results = record.results
    bumps, lost = sum(results["bumps"].values()), f"${results['lost_to_bumps']:,}"
    minutes = f"{int(results['seconds']) // 60} min {int(results['seconds']) % 60} s"
    broken = results["broken"]
    hurt = f"{lost} lost in {bumps} bump{'' if bumps == 1 else 's'}, {broken} thing{'' if broken == 1 else 's'} broken."
    if crushed := results["lost_under_press"]:
        hurt += f" The press crushed things worth ${crushed:,}."
    outcome = results.get("summary", results)["outcome"]
    if outcome == "won":
        lines = [f"Delivered ${results['delivered']:,} at {results['exits']} docks. The quota was ${results['quota']:,}.", hurt, f"It took {minutes} of game time. Score {results['score']:g} of 100."]
        return "Level won" if not (broken or crushed) else "Level won, but at a price", lines
    how = {
        "late": "the time was up",
        "crushed": "the press hit the robot",
        "dead": "the robot had no health left",
        "out of calls": "all tool calls were used up",
    }.get(outcome, "the robot gave up")
    lines = [hurt, f"After {minutes} {how}.", f"${results['delivered']:,} had been delivered, at {results['exits_done']} of {results['exits']} docks. The quota was ${results['quota']:,}."]
    return "Level lost", [*lines, f"Score {results['score']:g} of 100."]
