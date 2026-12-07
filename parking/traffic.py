"""S2 multi-agent, dynamic environment: many cars arrive, plan, park and leave."""
import random

from .agents import UtilityBasedAgent
from .garage import ParkingProblem, SPOTS
from .search import astar


class ExitProblem(ParkingProblem):
    """Same garage, new goal: drive back to the entrance."""

    def __init__(self, garage, start):
        super().__init__(garage, start=start)
        self.goals = set()
        self.exit = garage.entrance

    def is_goal(self, state):
        return state == self.exit

    def h(self, state):
        f, r, c = state
        return abs(r - self.exit[1]) + abs(c - self.exit[2]) + 5 * abs(f - self.exit[0])


def simulate(garage, ticks=240, arrive_every=4, seed=7):
    """Returns one frame per tick. A spot belongs to whoever reaches it first, so
    other cars heading there must re-plan. A car waits behind another car, but
    after 2 ticks it squeezes past (a simplification that prevents deadlock)."""
    rng = random.Random(seed)
    kinds = ["regular"] * 7 + ["accessible", "electric"]
    spots = garage.find(SPOTS)
    cars, frames, next_id = [], [], 0
    stats = {"parked": 0, "left": 0, "replans": 0, "drive": 0}
    # cars that were already parked leave at random times
    for spot in sorted(garage.occupied):
        cars.append({"id": next_id, "kind": "regular", "pos": spot, "mode": "parked",
                     "target": spot, "waited": 0, "drive": 0, "timer": rng.randint(5, 300)})
        next_id += 1
    for t in range(ticks):
        if t % arrive_every == 0 and sum(c["mode"] == "in" for c in cars) < 6 \
                and all(c["pos"] != garage.entrance for c in cars if c["mode"] != "parked"):
            cars.append({"id": next_id, "kind": rng.choice(kinds), "pos": garage.entrance,
                         "mode": "in", "target": None, "waited": 0, "drive": 0, "timer": 0})
            next_id += 1
        for car in list(cars):
            if car["mode"] == "parked":
                car["timer"] -= 1
                if car["timer"] <= 0:
                    car["mode"] = "out"
                    garage.occupied.discard(car["pos"])
                continue
            if car["mode"] == "in":
                if car["target"] is None or car["target"] in garage.occupied:
                    if car["target"] is not None:
                        stats["replans"] += 1
                    options = UtilityBasedAgent(car["kind"]).rank(garage, car["pos"])
                    car["target"] = options[0]["spot"] if options else None
                if car["target"] is None:
                    car["mode"] = "out"
                    continue
                problem = ParkingProblem(garage, car["kind"], start=car["pos"], goal=car["target"])
            else:
                if car["pos"] == garage.entrance:
                    cars.remove(car)
                    stats["left"] += 1
                    continue
                problem = ExitProblem(garage, car["pos"])
            plan = astar(problem)
            if not plan.found or len(plan.path) < 2:
                continue
            nxt = plan.path[1]
            blocked = any(o is not car and o["mode"] != "parked" and o["pos"] == nxt for o in cars)
            if blocked and car["waited"] < 2:
                car["waited"] += 1
                continue
            car["waited"] = 0
            car["drive"] += garage.step_cost(car["pos"], nxt)
            car["pos"] = nxt
            if car["mode"] == "in" and nxt == car["target"]:
                car["mode"], car["timer"] = "parked", rng.randint(30, 90)
                garage.occupied.add(nxt)
                stats["parked"] += 1
                stats["drive"] += car["drive"]
        frames.append({
            "cars": [[c["id"], c["pos"]] for c in cars if c["mode"] != "parked"],
            "occupied": sorted(garage.occupied),
            "rate": round(100 * len(garage.occupied) / len(spots)),
            **stats})
    return frames
