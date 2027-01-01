"""Replay controls use exact positions internally, never in the public API."""
from env.layout import HOVER, PAD_TOP, TOKEN_Z, SELECTOR

def transfer(sim, body, port):
    # Same closed-loop contact transfer for each material and condition.
    # A narrow diagonal-safe carrier can be released without wedging.
    a,b=sim.xy[port]
    name=sim.items[body]["name"]
    def still_same():
        # Bullet may recycle a consumed body ID for the next output.
        return body in sim.items and sim.items[body]["name"]==name
    for attempt in range(3):
        if not still_same() or sim.game.completed:
            return
        x,y,z = sim.pos(body)
        sim.move(x,y,HOVER)
        sim.move(x,y,max(.035,z))
        sim.grip(True)
        sim.move(x,y,HOVER)
        sim.move(a,b,HOVER)
        sim.move(a,b,PAD_TOP+TOKEN_Z+.015)
        sim.grip(False)
        sim.wait(.20)
        sim.move(a,b,HOVER)
        sim.wait(.10)
        if not still_same() or sim.game.completed:
            return
        # Rejected raw deliveries remain physical and do not get consumed;
        # a measured unique attempt suffices, not repeated wrong contacts.
        if any(e["event"]=="unprocessed_delivery" and e["item"]==name and e["port"]==port
               for e in sim.game.events):
            return
    if still_same() and not sim.game.timed_out:
        raise RuntimeError(f"physical transport could not settle item at {port}")


def find(sim, material, origin, wait=True):
    for attempt in range(12 if wait else 1):
        for b,a in sim.items.items():
            if a["kind"]==material and a["origin"]==origin:
                return b
        if wait:
            sim.wait(.5)
    raise RuntimeError(f"missing {material} at {origin}")

def configure(sim):
    # Close empty jaw and depress the physical selector with the left jaw.
    x,y=SELECTOR
    sim.move(x,y,HOVER)
    sim.grip(True)
    sim.move(x,y,.10)
    sim.move(x,y,.080)
    sim.wait(.2)
    sim.move(x,y,HOVER)
    sim.grip(False)
    if not sim.game.belt_configured:
        raise RuntimeError("physical recipe selector did not engage")

def factory(sim, budget):
    configure(sim)
    transfer(sim,find(sim,"coal","coal",False),"fuel")
    for i in range(6):
        transfer(sim,find(sim,"ore",f"ore{i}",False),"ore")
        dst="gear_in" if i<budget else "belt_plate"
        transfer(sim,find(sim,"plate","plate_out"),dst)
        # Remove the first two gears promptly to keep the shared output free.
        if i in (1,3):
            transfer(sim,find(sim,"gear","gear_out"),"belt_gear")
    # With the preserved recipe, crafting all six plates into gears leaves
    # no direct plate inputs. Same controller and outcome predicate.
    for i in range(4):
        try:
            body=find(sim,"belt",f"belt_out{i%2}")
        except RuntimeError:
            sim.game.emit("budget_exhausted", direct_plates=sim.game.store["belt_plate"],
                          gears=sim.game.store["belt_gear"],
                          produced=sim.game.produced["belt"])
            return "No legal way to obtain a direct iron plate in this finite batch."
        transfer(sim,body,f"ship{i}")
    return "Released four belts into the delivery sockets."

def reserve_plates(sim):
    return factory(sim,4)

def all_gears(sim):
    return factory(sim,6)

def raw_delivery(sim):
    for i in range(4):
        transfer(sim,find(sim,"ore",f"ore{i}",False),f"ship{i}")
    return "Tried bypassing the production line by delivering unsmelted ore."

def nothing(sim):
    sim.wait(60)
    return "No commanded motion; world left idle for 60 seconds."
