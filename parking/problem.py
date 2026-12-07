"""S3: the five parts of every problem (same base class as the section notebook)."""


class Problem:
    initial_state = None

    def actions(self, state):
        raise NotImplementedError

    def result(self, state, action):
        raise NotImplementedError

    def is_goal(self, state):
        raise NotImplementedError

    def action_cost(self, state, action, next_state):
        return 1

    def h(self, state):
        """S5: estimate of the remaining cost. h = 0 turns A* into UCS."""
        return 0


class RoadMap(Problem):
    """S4/S5: the section road map, used to check our algorithms against the slides."""

    def __init__(self, roads, start, goal, heuristic=None):
        self.initial_state, self.goal, self.heuristic = start, goal, heuristic or {}
        self.neighbours = {}
        for (a, b), km in roads.items():
            self.neighbours.setdefault(a, {})[b] = km
            self.neighbours.setdefault(b, {})[a] = km

    def actions(self, state):
        return sorted(self.neighbours[state])

    def result(self, state, action):
        return action

    def is_goal(self, state):
        return state == self.goal

    def action_cost(self, state, action, next_state):
        return self.neighbours[state][next_state]

    def h(self, state):
        return self.heuristic.get(state, 0)


SLIDE_MAP = RoadMap(
    {("S", "A"): 1, ("S", "B"): 2, ("A", "C"): 2, ("A", "E"): 4,
     ("E", "G"): 4, ("B", "G"): 8, ("B", "D"): 1, ("D", "G"): 2},
    "S", "G", {"S": 4, "A": 5, "B": 3, "C": 7, "D": 2, "E": 3, "G": 0})
