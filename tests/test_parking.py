"""Expected numbers come straight from the section slides."""
import unittest

from parking.abstraction import DecisionProblem
from parking.adversarial import TreeGame, ParkingDuel, search_game, play
from parking.agents import compare
from parking.garage import Garage, ParkingProblem, DRIVERS
from parking.genetic import roulette, one_point, bit_flip, Assignment, evolve
from parking.problem import SLIDE_MAP
from parking.traffic import simulate
from parking.lab import alphabeta_trace, genetic_example, heuristic_experiment, inflated_map, trace_best_first
from parking.search import ALGORITHMS, bfs, ucs, greedy, astar


class Slides(unittest.TestCase):
    def test_s5_map(self):
        for run, cost, taken in ((ucs, 5, 7), (greedy, 10, 3), (astar, 5, 4)):
            r = run(SLIDE_MAP)
            self.assertEqual((r.cost, len(r.explored)), (cost, taken), run.__name__)

    def test_s6_minimax(self):
        self.assertEqual(search_game(TreeGame([[3, 12, 8], [2, 4, 6], [14, 5, 2]]))["value"], 3)

    def test_s6_alpha_beta(self):
        for tree, leaves, total in (([[[3, 5], [6, 9]], [[1, 2], [0, -1]]], 5, 8),
                                    ([[5, 6, 7], [3, 9, 1], [8, 4, 6]], 6, 9)):
            a = search_game(TreeGame(tree))
            m = search_game(TreeGame(tree), prune=False)
            self.assertEqual((a["value"], a["leaves"], m["value"], m["leaves"]), (5, leaves, 5, total))

    def test_s7_operators(self):
        pop, fit = ["0110", "1001", "0011", "1100"], [84, 99, 51, 96]
        self.assertEqual([roulette(pop, fit, r) for r in (.31, .83, .12, .47)],
                         ["1001", "1100", "0110", "1001"])
        self.assertEqual(one_point("1001", "1100", 2), ("1000", "1101"))
        self.assertEqual(bit_flip("1000", 2), "1010")


class Parking(unittest.TestCase):
    def test_all_algorithms_park_legally(self):
        for driver, kinds in DRIVERS.items():
            g = Garage()
            p = ParkingProblem(g, driver)
            for name, run in ALGORITHMS.items():
                r = run(p)
                self.assertTrue(r.found, name)
                self.assertIn(g.cell(r.path[-1]), kinds)
                for a, b in zip(r.path, r.path[1:]):
                    self.assertIn(b, [p.result(a, x) for x in p.actions(a)])

    def test_optimality_and_abstraction(self):
        for spot in Garage().find("PHE"):
            p = ParkingProblem(Garage(), "regular", goal=spot) if Garage().cell(spot) == "P" else None
            if p:
                best = ucs(p).cost
                self.assertEqual(astar(p).cost, best)
                self.assertEqual(ucs(DecisionProblem(p)).cost, best)
                self.assertLessEqual(p.h(p.initial_state), best)

    def test_full_garage(self):
        g = Garage()
        g.occupied = set(g.find("PHE"))
        for run in (bfs, ucs, astar, greedy):
            self.assertFalse(run(ParkingProblem(g)).found)

    def test_duel(self):
        g = Garage()
        out = play(ParkingDuel(g, g.entrance, (0, 6, 12), [(0, 4, 3), (0, 5, 3)]), depth=4)
        self.assertLessEqual(out["alphabeta_leaves"], out["minimax_leaves"])

    def test_lab_matches_slides(self):
        t = trace_best_first(SLIDE_MAP, "A*")
        self.assertEqual((t["path"], t["cost"], len(t["rows"])), (["S", "B", "D", "G"], 5, 4))
        self.assertEqual(trace_best_first(SLIDE_MAP, "Greedy")["cost"], 10)
        bad = trace_best_first(inflated_map(D=9), "A*")
        self.assertEqual((bad["path"], bad["cost"]), (["S", "A", "E", "G"], 9))
        ab = alphabeta_trace([[[3, 5], [6, 9]], [[1, 2], [0, -1]]])
        self.assertEqual((ab["value"], ab["leaves"], ab["cuts"]), (5, 5, ["E", "C"]))
        ex = genetic_example()
        self.assertEqual((ex["avg_after"], ex["best_after"]), (93.5, 100))
        rows = heuristic_experiment()["rows"]
        self.assertTrue(rows[0]["optimal"] and rows[1]["optimal"])
        self.assertLessEqual(rows[1]["taken"], rows[0]["taken"])

    def test_traffic(self):
        g = Garage()
        frames = simulate(g, ticks=120)
        self.assertGreater(frames[-1]["parked"], 0)
        self.assertTrue(all(0 <= f["rate"] <= 100 for f in frames))

    def test_genetic(self):
        problem = Assignment(Garage(), ["regular"] * 6 + ["accessible", "electric"])
        out = evolve(problem, generations=80)
        self.assertEqual(len(set(out["best"])), 8)
        self.assertEqual(out["history"], sorted(out["history"], reverse=True))

    def test_agents(self):
        rows = compare(100)
        self.assertEqual(len(rows), 5)
        self.assertLess(rows[3]["score"], rows[0]["score"])


if __name__ == "__main__":
    unittest.main()
