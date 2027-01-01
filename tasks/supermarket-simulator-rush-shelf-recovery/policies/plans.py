"""Executable reference plans. Reference geometry is separate from the agent."""
from env.rules import STANDARD, URGENT
from env.scene import PACKS, SCAN, RX, SX, YROWS
from env.market import GRIP_Z, SAFE_Z, STOW


def nothing(m):
    while not m.rule.over:
        m.wait(6.0)


def at(m,p,down,act):
    if m.rule.over:
        return
    return m.arm_to(p[0]-m.ctrl[0],p[1]-m.ctrl[1],down,act)


def stow(m):
    m.arm_to(*STOW,"lift")


def station(m,p):
    stow(m)
    bx=(-.79 if p[0]<-1.0 else .79 if p[0]>1.0 else p[0])
    m.drive(bx,min(p[1],1.77))


def pickup(m,p):
    station(m,p)
    at(m,p,SAFE_Z,"reach")
    at(m,p,GRIP_Z,"reach")
    m.grip(True)
    at(m,p,SAFE_Z,"lift")
    stow(m)


def place(m,p):
    station(m,p)
    at(m,p,SAFE_Z,"reach")
    at(m,p,GRIP_Z,"place")
    m.grip(False)
    m.wait(.27)
    at(m,p,SAFE_Z,"lift")
    stow(m)


def receiving_hint(m,i):
    # Public shipping-manifest order and nominal rack centers, not object poses.
    return (RX,YROWS[m.manifest.index(i)])


def restock(m,i):
    pickup(m,receiving_hint(m,i))
    place(m,(SX,YROWS[i]))


def checkout(m,i,from_shelf=True):
    pickup(m,(SX,YROWS[i]) if from_shelf else receiving_hint(m,i))
    station(m,SCAN[:2])
    at(m,SCAN[:2],SAFE_Z,"reach")
    at(m,SCAN[:2],SCAN[2],"scan")
    at(m,SCAN[:2],SAFE_Z,"lift")
    place(m,PACKS[i])


def workflow(m,serve_urgent_at):
    for n,i in enumerate(range(6),start=1):
        restock(m,i)
        if n==serve_urgent_at:
            checkout(m,URGENT)
        if m.rule.over:
            return
    checkout(m,STANDARD)


def urgent_first(m):
    workflow(m,serve_urgent_at=1)


def bulk_first(m):
    workflow(m,serve_urgent_at=6)


def direct_scan(m):
    checkout(m,URGENT,from_shelf=False)
    for i in range(1,6):
        restock(m,i)
        if m.rule.over:
            return
    checkout(m,STANDARD)


def alternate(m):
    """A distinct legal schedule, not needed by the official four conditions."""
    for i in (0,5,2,4,1,3):
        restock(m,i)
        if i in (0,5):
            checkout(m,i)
        if m.rule.over:
            return


def empty_scanner(m):
    station(m,SCAN[:2])
    at(m,SCAN[:2],SCAN[2],"scan")
    m.wait(.25)


def wrong_slot(m):
    pickup(m,receiving_hint(m,0))
    place(m,(SX,YROWS[1]))
