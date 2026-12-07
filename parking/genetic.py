"""S7: the six-step genetic algorithm. It assigns spots to a whole group of cars at once.

Chromosome: gene i = the spot of car i (no spot used twice). Only the final answer matters.
"""
import random

from .garage import DRIVERS
from .agents import UtilityBasedAgent, WALK_WEIGHT

PENALTY = 100


# ---- classic operators, exactly as in the slides (binary example) ----
def roulette(population, fitness, r):
    total, running = sum(fitness), 0
    for individual, f in zip(population, fitness):
        running += f / total
        if running > r:
            return individual
    return population[-1]


def one_point(a, b, cut):
    return a[:cut] + b[cut:], b[:cut] + a[cut:]


def bit_flip(chromosome, i):
    return chromosome[:i] + ("1" if chromosome[i] == "0" else "0") + chromosome[i + 1:]


# ---- parking assignment ----
class Assignment:
    def __init__(self, garage, drivers):
        self.garage, self.drivers = garage, list(drivers)
        self.spots = [s for s in garage.find("PHE") if s not in garage.occupied]
        if len(self.drivers) > len(self.spots):
            raise ValueError("more cars than free spots")
        drive = {}
        for kind in DRIVERS:
            agent = UtilityBasedAgent(kind)
            drive.update({(kind, o["spot"]): o["drive"] + WALK_WEIGHT * o["walk"]
                          for o in agent.rank(garage, garage.entrance)})
        self.table = drive

    def car_cost(self, car, spot):
        kind = self.drivers[car]
        cost = self.table.get((kind, spot), PENALTY * 2)   # wrong type or unreachable
        return cost

    def cost(self, chromosome):
        return sum(self.car_cost(i, s) for i, s in enumerate(chromosome))

    def first_come(self):
        """Baseline: each car, in arrival order, takes its own best remaining spot."""
        left, out = list(self.spots), []
        for i in range(len(self.drivers)):
            best = min(left, key=lambda s: self.car_cost(i, s))
            left.remove(best)
            out.append(best)
        return out


def crossover(a, b, spots, rng):
    """Uniform (mask) crossover with repair so that no spot is used twice."""
    child, used = [], set()
    for x, y in zip(a, b):
        gene = x if rng.random() < 0.5 else y
        if gene in used:
            other = y if gene == x else x
            gene = other if other not in used else rng.choice([s for s in spots if s not in used])
        child.append(gene)
        used.add(gene)
    return child


def mutate(chromosome, spots, pm, rng):
    for i in range(len(chromosome)):
        if rng.random() < pm:
            new = rng.choice(spots)
            if new in chromosome:                           # swap mutation
                j = chromosome.index(new)
                chromosome[i], chromosome[j] = chromosome[j], chromosome[i]
            else:
                chromosome[i] = new
    return chromosome


def evolve(problem, size=80, generations=200, pc=0.8, pm=0.05, elite=2, k=3, seed=1):
    rng = random.Random(seed)
    n = len(problem.drivers)
    population = [rng.sample(problem.spots, n) for _ in range(size)]           # 1 encode
    history = []
    for _ in range(generations):                                               # 6 repeat
        population.sort(key=problem.cost)                                      # 2 fitness
        history.append(problem.cost(population[0]))
        children = [c[:] for c in population[:elite]]                          # elitism
        while len(children) < size:
            a, b = (min(rng.sample(population, k), key=problem.cost) for _ in range(2))  # 3 select
            child = crossover(a, b, problem.spots, rng) if rng.random() < pc else a[:]   # 4 cross
            children.append(mutate(child, problem.spots, pm, rng))             # 5 mutate
        population = children
    best = min(population, key=problem.cost)
    history.append(problem.cost(best))
    return {"best": best, "cost": problem.cost(best), "history": history,
            "baseline": problem.first_come(), "baseline_cost": problem.cost(problem.first_come())}
