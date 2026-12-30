"""The rules. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "parcels": (None, 2, "parcels", "own choice, enough for one trip back"),
    "time_limit": (None, 38.0, "s", "measured, between the slowest win and the fastest loss, see RULES.md"),
}
# rules that can be switched off
RULES = {"deadline": "the level ends when the time is up"}


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(unknown)}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.delivered = 0.0, set()
        self.over = self.completed = self.timed_out = False
        self.events = []

    @property
    def score(self):
        return len(self.delivered)

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this. Every event is kept, also those that change nothing."""
        if self.over:
            return
        if event == "placed":
            self.delivered.add(facts["parcel"])
        elif event == "taken away":
            self.delivered.discard(facts["parcel"])
        self.tell(event, **facts)
        if len(self.delivered) == self.number["parcels"]:
            self.over = self.completed = True
            self.tell("completed")

    def tick(self, dt):
        """Call once per step. Everything that runs with time belongs here."""
        if self.over:
            return
        self.seconds += dt
        if "deadline" not in self.off and self.seconds + 1e-6 >= self.number["time_limit"]:
            self.over = self.timed_out = True
            self.tell("time is up")
