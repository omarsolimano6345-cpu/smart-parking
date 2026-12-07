"""S1 loop (sense -> decide -> act) and the S2 ladder of five agents.

PEAS  Performance: drive cost + 2 x walking distance (lower is better)
      Environment: the garage with other cars arriving
      Actuators  : the moves of ParkingProblem
      Sensors    : the cells next to the car, or the occupancy board (smart garage)
Environment type: multi-agent, dynamic, stochastic, sequential, discrete.
"""
import random

from .garage import Garage, ParkingProblem, SPOTS, DRIVERS
from .search import astar, ucs

WALK_WEIGHT, FAIL_SCORE, MAX_STEPS = 2, 200, 150


class Agent:
    name = "agent"

    def __init__(self, driver="regular", rng=None):
        self.driver, self.rng = driver, rng or random.Random(0)

    def reset(self):
        pass

    def act(self, garage, pos):
        """Return the next cell."""
        raise NotImplementedError

    def learn(self, garage, taken):
        pass

    # local sensor helpers
    def adjacent_spot(self, garage, pos):
        for _, n in garage.neighbours(pos):
            if garage.cell(n) in DRIVERS[self.driver] and n not in garage.occupied:
                return n

    def lanes(self, garage, pos):
        return [n for _, n in garage.neighbours(pos) if garage.cell(n) not in SPOTS + "#"]


class SimpleReflexAgent(Agent):
    """Condition-action rules on the current percept only. No memory."""
    name = "Simple reflex"

    def act(self, garage, pos):
        return self.adjacent_spot(garage, pos) or self.rng.choice(self.lanes(garage, pos))


class ModelBasedAgent(Agent):
    """Keeps an internal state: how often it visited each cell."""
    name = "Model-based"

    def reset(self):
        self.visits = {}

    def act(self, garage, pos):
        self.visits[pos] = self.visits.get(pos, 0) + 1
        spot = self.adjacent_spot(garage, pos)
        if spot:
            return spot
        lanes = self.lanes(garage, pos)
        least = min(self.visits.get(n, 0) for n in lanes)
        return self.rng.choice([n for n in lanes if self.visits.get(n, 0) == least])


class GoalBasedAgent(Agent):
    """Has a goal (any suitable free spot) and plans to it with A*. Re-plans each step."""
    name = "Goal-based"

    def act(self, garage, pos):
        plan = astar(ParkingProblem(garage, self.driver, start=pos))
        return plan.path[1] if plan.found and len(plan.path) > 1 else pos


class UtilityBasedAgent(Agent):
    """Compares every spot: utility = -(drive + 2 x walk + risk)."""
    name = "Utility-based"

    def risk(self, spot, drive):
        return 0

    def rank(self, garage, pos):
        problem = ParkingProblem(garage, self.driver, start=pos)
        goals, walk = set(problem.goals), garage.walk_distances()
        # one UCS flood over the whole garage gives the drive cost to every spot
        costs, frontier, done = {pos: (0, [pos])}, [pos], set()
        while frontier:
            s = min(frontier, key=lambda x: costs[x][0])
            frontier.remove(s)
            done.add(s)
            if s in goals:
                continue
            for a in problem.actions(s):
                n = problem.result(s, a)
                g = costs[s][0] + problem.action_cost(s, a, n)
                if n not in done and (n not in costs or g < costs[n][0]):
                    costs[n] = (g, costs[s][1] + [n])
                    if n not in frontier:
                        frontier.append(n)
        options = []
        for spot in goals & costs.keys():
            drive, path = costs[spot]
            risk = self.risk(spot, drive)
            options.append({"spot": spot, "drive": drive, "walk": walk[spot],
                            "risk": round(risk, 1), "path": path,
                            "utility": round(-(drive + WALK_WEIGHT * walk[spot] + risk), 1)})
        return sorted(options, key=lambda o: (-o["utility"], o["spot"]))

    def act(self, garage, pos):
        options = self.rank(garage, pos)
        return options[0]["path"][1] if options else pos


class LearningAgent(UtilityBasedAgent):
    """Learns from experience which spots other drivers grab, and avoids risky ones."""
    name = "Learning"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.stolen, self.episodes = {}, 0

    def reset(self):
        self.episodes += 1

    def learn(self, garage, taken):
        for s in taken:
            self.stolen[s] = self.stolen.get(s, 0) + 1

    def risk(self, spot, drive):
        rate = self.stolen.get(spot, 0) / max(self.episodes, 1)
        return 3 * min(rate, 1) * drive      # 3 = how strongly we fear losing a spot


AGENTS = [SimpleReflexAgent, ModelBasedAgent, GoalBasedAgent, UtilityBasedAgent, LearningAgent]


def run_episode(agent, seed, fill=0.7, arrival=0.35):
    """Other cars take spots at random; popular spots (near the entrance) go first."""
    world = random.Random(seed)
    garage = Garage()
    spots = garage.find(SPOTS)
    garage.occupied = set(world.sample(spots, int(len(spots) * fill)))
    agent.reset()
    pos, drive = garage.entrance, 0
    for _ in range(MAX_STEPS):
        if world.random() < arrival:
            free = [s for s in spots if s not in garage.occupied]
            if free:
                weights = [1 / (1 + 4 * s[0] + s[1] + s[2]) ** 2 for s in free]
                taken = world.choices(free, weights)[0]
                garage.occupied.add(taken)
                agent.learn(garage, [taken])
        nxt = agent.act(garage, pos)
        if nxt != pos:
            drive += garage.step_cost(pos, nxt)
        else:
            drive += 1
        pos = nxt
        if garage.cell(pos) in SPOTS:
            walk = garage.walk_distances()[pos]
            return {"parked": True, "drive": drive, "walk": walk, "score": drive + WALK_WEIGHT * walk}
    return {"parked": False, "drive": drive, "walk": 0, "score": FAIL_SCORE}


def compare(episodes=500, driver="regular", fill=0.85):
    """S2 performance measure: the same worlds (seeds) for every agent."""
    rows = []
    for cls in AGENTS:
        agent = cls(driver, random.Random(1))
        if cls is LearningAgent:                       # training worlds, not scored
            for seed in range(1000, 1500):
                run_episode(agent, seed, fill)
        runs = [run_episode(agent, seed, fill) for seed in range(episodes)]
        ok = [r for r in runs if r["parked"]]
        avg = lambda k, data: round(sum(r[k] for r in data) / len(data), 1) if data else None
        rows.append({"agent": agent.name, "parked": round(100 * len(ok) / episodes),
                     "drive": avg("drive", ok), "walk": avg("walk", ok), "score": avg("score", runs)})
    return rows
