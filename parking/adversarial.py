"""S6: minimax, alpha-beta and EVAL. Two drivers race for the same free spots."""
import math

from .garage import ParkingProblem, SPOTS
from .search import ucs


class TreeGame:
    """A game tree written as nested lists; used to check against the slides."""

    def __init__(self, tree):
        self.tree = tree

    start = property(lambda self: self.tree)

    def is_terminal(self, s):
        return not isinstance(s, list)

    def utility(self, s):
        return s

    evaluate = utility

    def actions(self, s):
        return range(len(s))

    def result(self, s, a):
        return s[a]


class ParkingDuel:
    """State = (me, rival, turn). MAX is our car (turn 0), MIN is the rival.
    The first car to enter one of the contested spots wins its value.
    Simplification: real parking is not fully zero-sum."""

    def __init__(self, garage, me, rival, spots, driver="regular"):
        self.garage, self.driver = garage, driver
        self.spots = [tuple(s) for s in spots]
        if not self.spots:
            raise ValueError("no free spot to compete for")
        walk = garage.walk_distances()
        self.value = {s: 100 - 2 * walk[s] for s in self.spots}
        self.start = (tuple(me), tuple(rival), 0)
        self.dist = {s: {} for s in self.spots}

    def distance(self, pos, spot):
        if pos not in self.dist[spot]:
            plan = ucs(ParkingProblem(self.garage, self.driver, start=pos, goal=spot))
            self.dist[spot][pos] = plan.cost if plan.found else 999
        return self.dist[spot][pos]

    def is_terminal(self, s):
        return s[0] in self.value or s[1] in self.value

    def utility(self, s):
        return self.value[s[0]] if s[0] in self.value else -self.value[s[1]]

    def actions(self, s):
        pos, other = s[s[2]], s[1 - s[2]]
        moves = [n for _, n in self.garage.neighbours(pos)
                 if n != other and (n in self.value or self.garage.cell(n) not in SPOTS + "#")]
        # S6 'order matters': most promising move first, so alpha-beta prunes more
        return sorted(moves, key=lambda n: min(self.distance(n, g) for g in self.spots)) or [pos]

    def result(self, s, a):
        return (a, s[1], 1) if s[2] == 0 else (s[0], a, 0)

    def evaluate(self, s):
        """S6 EVAL: for every spot, who is closer? Weighted by the value of the spot."""
        best = lambda p: max(self.value[g] / (1 + self.distance(p, g)) for g in self.spots)
        return round(best(s[0]) - best(s[1]), 3)


def search_game(game, depth=math.inf, prune=True, state=None, maximizing=True):
    """Returns value, best action, and how many leaves were looked at."""
    leaves = 0

    def value(s, d, alpha, beta, is_max):
        nonlocal leaves
        if game.is_terminal(s):
            leaves += 1
            u = game.utility(s)
            # prefer winning sooner and losing later
            return (u + d * 0.01 * (1 if u > 0 else -1) if d != math.inf else u), None
        if d == 0:
            leaves += 1
            return game.evaluate(s), None
        v, best = (-math.inf if is_max else math.inf), None
        for a in game.actions(s):
            child, _ = value(game.result(s, a), d - 1, alpha, beta, not is_max)
            if (child > v) if is_max else (child < v):
                v, best = child, a
            if is_max:
                alpha = max(alpha, v)
            else:
                beta = min(beta, v)
            if prune and alpha >= beta:
                break
        return v, best

    v, action = value(game.start if state is None else state, depth, -math.inf, math.inf, maximizing)
    return {"value": v, "action": action, "leaves": leaves}


def play(game, depth=6, max_turns=60):
    """Both drivers use alpha-beta, one ply each."""
    state, history, with_ab, without_ab = game.start, [game.start], 0, 0
    for turn in range(max_turns):
        if game.is_terminal(state):
            break
        is_max = state[2] == 0
        move = search_game(game, depth, True, state, is_max)
        with_ab += move["leaves"]
        without_ab += search_game(game, depth, False, state, is_max)["leaves"]
        state = game.result(state, move["action"])
        history.append(state)
    winner = None
    if game.is_terminal(state):
        winner = "me" if state[0] in game.value else "rival"
    return {"history": history, "winner": winner, "alphabeta_leaves": with_ab, "minimax_leaves": without_ab}
