"""Slide labs: step-by-step traces that reproduce the numbers printed in the slides.
S5 frontier tables, S6 alpha-beta trace, S7 worked genetic example, plus a heuristic
experiment on the real garage."""
import math

from .genetic import roulette, one_point, bit_flip
from .garage import Garage, ParkingProblem
from .problem import RoadMap, SLIDE_MAP
from .search import astar, ucs, greedy


# ---------- S5: frontier traces ----------
def trace_best_first(problem, mode):
    """mode: 'UCS' (g), 'Greedy' (h) or 'A*' (g+h). Ties: alphabetical, as in the slides."""
    prio = {"UCS": lambda g, s: g, "Greedy": lambda g, s: problem.h(s),
            "A*": lambda g, s: g + problem.h(s)}[mode]
    label = {"UCS": lambda g, s: f"{s} {g}", "Greedy": lambda g, s: f"{s} h{problem.h(s)}",
             "A*": lambda g, s: f"{s} {g}+{problem.h(s)}={g + problem.h(s)}"}[mode]
    start = problem.initial_state
    frontier, reached, rows = [(0, start, [start])], {start: 0}, []
    while frontier:
        frontier.sort(key=lambda n: (prio(n[0], n[1]), n[1]))
        g, state, path = frontier.pop(0)
        if problem.is_goal(state):
            rows.append({"take": f"{state} ({prio(g, state)})", "frontier": "goal taken out: stop"})
            return {"path": path, "cost": g, "rows": rows}
        for a in problem.actions(state):
            child = problem.result(state, a)
            new_g = g + problem.action_cost(state, a, child)
            if child not in reached or (mode != "Greedy" and new_g < reached[child]):
                reached[child] = new_g
                frontier.append((new_g, child, path + [child]))
        shown = sorted(frontier, key=lambda n: (prio(n[0], n[1]), n[1]))
        rows.append({"take": f"{state} ({prio(g, state)})",
                     "frontier": "   ".join(label(n[0], n[1]) for n in shown)})
    return {"path": None, "cost": None, "rows": rows}


def inflated_map(**h):
    """Same map, but some h values changed: S5 'what if one guess is too big?'"""
    heuristic = dict(SLIDE_MAP.heuristic, **h)
    roads = {(a, b): km for a, nb in SLIDE_MAP.neighbours.items() for b, km in nb.items() if a < b}
    return RoadMap(roads, "S", "G", heuristic)


# ---------- S6: alpha-beta trace ----------
def alphabeta_trace(tree):
    names, queue = {}, [tree]
    for node in queue:
        names[id(node)] = "ABCDEFGHIJKLMNOP"[len(names)]
        queue.extend(c for c in node if isinstance(c, list))
    events, cuts, leaves = [], [], [0]

    def go(node, alpha, beta, is_max):
        me, v = names[id(node)], (-math.inf if is_max else math.inf)
        for child in node:
            if isinstance(child, list):
                cv, cname = go(child, alpha, beta, not is_max), names[id(child)]
            else:
                cv, cname = child, f"leaf {child}"
                leaves[0] += 1
            v = max(v, cv) if is_max else min(v, cv)
            alpha, beta = (max(alpha, v), beta) if is_max else (alpha, min(beta, v))
            events.append(f"{me} ({'MAX' if is_max else 'MIN'}) gets {cname}: v={v}, α={alpha}, β={beta}")
            if alpha >= beta:
                events.append(f"CUT at {me}: α={alpha} ≥ β={beta}, the other children are skipped")
                cuts.append(me)
                break
        return v

    value = go(tree, -math.inf, math.inf, True)
    total = sum(1 for _ in _leaves(tree))
    return {"value": value, "events": events, "cuts": cuts, "leaves": leaves[0], "total": total}


def _leaves(node):
    for c in node:
        yield from (_leaves(c) if isinstance(c, list) else [c])


# ---------- S7: the worked example f(x) = 20x - x^2 ----------
def genetic_example():
    f = lambda c: 20 * int(c, 2) - int(c, 2) ** 2
    pop = ["0110", "1001", "0011", "1100"]
    fit = [f(c) for c in pop]
    parents = [roulette(pop, fit, r) for r in (0.31, 0.83, 0.12, 0.47)]
    c1, c2 = one_point(parents[0], parents[1], 2)           # r = 0.35 < pc = 0.7
    children = [c1, c2, parents[2], parents[3]]             # r = 0.82 >= pc: copies
    children[0] = bit_flip(children[0], 2)                  # gene 3: r = 0.004 < pm
    new_fit = [f(c) for c in children]
    return {"population": [[c, int(c, 2), v] for c, v in zip(pop, fit)],
            "parents": parents, "children": [[c, int(c, 2), v] for c, v in zip(children, new_fit)],
            "avg_before": sum(fit) / 4, "avg_after": sum(new_fit) / 4,
            "best_before": max(fit), "best_after": max(new_fit)}


# ---------- heuristic experiment on the garage ----------
def heuristic_experiment(garage=None):
    garage = garage or Garage()
    far = max(garage.free_spots("regular") or garage.find("P"),
              key=lambda s: ucs(ParkingProblem(garage, goal=s)).cost or 0)
    base = ParkingProblem(garage, goal=far)

    def variant(name, scale, algo):
        class P(ParkingProblem):
            def h(self, s):
                return scale * super().h(s)
        r = algo(P(garage, goal=far))
        return {"name": name, "cost": r.cost, "taken": len(r.explored)}

    rows = [variant("UCS (h = 0)", 0, astar), variant("A* with Manhattan (admissible)", 1, astar),
            variant("A* with h × 3 (too big)", 3, astar), variant("Greedy (h only)", 1, greedy)]
    best = rows[0]["cost"]
    for r in rows:
        r["optimal"] = r["cost"] == best
    return {"spot": far, "rows": rows}
