"""S3: the garage (the world) and ParkingProblem (its formulation).

State  : (floor, row, col)
Actions: Up, Down, Left, Right, RampUp, RampDown
Goal   : a free parking spot that suits the driver
Cost   : lane 1, congested lane 3 (the 'mud' of S3), ramp 5
"""
from .problem import Problem

# X entrance, L lift (pedestrian exit), R ramp, . lane, M congestion, # wall
# P regular spot, H accessible spot, E electric-charging spot
LAYOUT = [
    ["X..........R.",
     ".PPP.PPP.PPP.",
     ".PPP.PPP.PPP.",
     ".....MMM.....",
     ".HHP.PPP.PEE.",
     ".PPP.###.PPP.",
     "L............"],
    ["...........R.",
     ".PPP.PPP.PPP.",
     ".PPP.PPP.PPP.",
     ".............",
     ".HHP.PPP.PEE.",
     ".PPP.###.PPP.",
     "L............"],
]
DIRECTIONS = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}
SPOTS = "PHE"
DRIVERS = {"regular": "P", "accessible": "HP", "electric": "EP"}
RAMP_COST, MUD_COST = 5, 3


class Garage:
    def __init__(self, layout=None, occupied=()):
        self.layout = [list(floor) for floor in (layout or LAYOUT)]
        self.occupied = {tuple(s) for s in occupied}
        self.entrance = self.find("X")[0]
        self.lifts = self.find("L")

    def cell(self, s):
        f, r, c = s
        return self.layout[f][r][c]

    def inside(self, s):
        f, r, c = s
        return (0 <= f < len(self.layout) and 0 <= r < len(self.layout[f])
                and 0 <= c < len(self.layout[f][r]))

    def find(self, letters):
        return [(f, r, c) for f, floor in enumerate(self.layout)
                for r, row in enumerate(floor)
                for c, ch in enumerate(row) if ch in letters]

    def free_spots(self, driver="regular"):
        return [s for s in self.find(DRIVERS[driver]) if s not in self.occupied]

    def neighbours(self, s):
        """All geometrically adjacent cells as (action, cell)."""
        f, r, c = s
        for name, (dr, dc) in DIRECTIONS.items():
            n = (f, r + dr, c + dc)
            if self.inside(n):
                yield name, n
        if self.cell(s) == "R":
            for name, df in (("RampUp", 1), ("RampDown", -1)):
                n = (f + df, r, c)
                if self.inside(n) and self.cell(n) == "R":
                    yield name, n

    def step_cost(self, s, n):
        if s[0] != n[0]:
            return RAMP_COST
        return MUD_COST if self.cell(n) == "M" else 1

    def walk_distances(self):
        """Walking distance from every cell to the nearest lift (people may cross spots)."""
        dist = {l: 0 for l in self.lifts}
        queue = list(self.lifts)
        for s in queue:
            f, r, c = s
            for df, dr, dc in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (f + df, r + dr, c + dc)
                if self.inside(n) and self.cell(n) != "#" and n not in dist:
                    dist[n] = dist[s] + 1
                    queue.append(n)
        return dist


class ParkingProblem(Problem):
    def __init__(self, garage, driver="regular", start=None, goal=None):
        self.garage = garage
        self.initial_state = tuple(start or garage.entrance)
        self.goals = set(garage.free_spots(driver))
        if goal is not None:
            self.goals &= {tuple(goal)}

    def can_enter(self, n):
        ch = self.garage.cell(n)
        if ch in SPOTS:                      # cars never drive *through* a spot
            return n in self.goals
        return ch != "#"

    def actions(self, state):
        return [a for a, n in self.garage.neighbours(state) if self.can_enter(n)]

    def result(self, state, action):
        f, r, c = state
        if action.startswith("Ramp"):
            return (f + (1 if action == "RampUp" else -1), r, c)
        dr, dc = DIRECTIONS[action]
        return (f, r + dr, c + dc)

    def is_goal(self, state):
        return state in self.goals

    def action_cost(self, state, action, next_state):
        return self.garage.step_cost(state, next_state)

    def h(self, state):
        """S5: Manhattan distance + ramps to the closest goal. It ignores walls and
        congestion (a relaxed problem), so it never overestimates: admissible."""
        f, r, c = state
        return min((abs(r - gr) + abs(c - gc) + RAMP_COST * abs(f - gf)
                    for gf, gr, gc in self.goals), default=0)
