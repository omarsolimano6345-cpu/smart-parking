"""Run:  python server.py   then open http://localhost:8000  (standard library only)."""
import json
import random
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path

from parking.abstraction import DecisionProblem
from parking.adversarial import ParkingDuel, play
from parking.agents import UtilityBasedAgent, compare
from parking.garage import Garage, ParkingProblem, LAYOUT, DRIVERS
from parking.genetic import Assignment, evolve
from parking.lab import (alphabeta_trace, genetic_example, heuristic_experiment,
                         inflated_map, trace_best_first)
from parking.problem import SLIDE_MAP
from parking.search import ALGORITHMS, ucs
from parking.traffic import simulate

WEB = Path(__file__).parent / "web"


def world(data):
    return Garage(data.get("layout"), data.get("occupied", []))


def api_init(data):
    g = Garage()
    spots = g.find("PHE")
    return {"layout": LAYOUT, "entrance": g.entrance,
            "occupied": random.sample(spots, int(len(spots) * 0.85))}


def api_search(data):
    g = world(data)
    driver = data.get("driver", "regular")
    p = ParkingProblem(g, driver, start=data.get("start"))
    if data.get("far"):                       # race to the most distant free spot
        costs = {s: ucs(ParkingProblem(g, driver, goal=s)).cost for s in p.goals}
        reachable = [s for s in costs if costs[s] is not None]
        if reachable:
            p = ParkingProblem(g, driver, goal=max(reachable, key=costs.get))
    results = {}
    for name, run in ALGORITHMS.items():
        r = run(p)
        results[name] = {"path": r.path, "cost": r.cost, "explored": r.explored[:3000],
                         "taken": len(r.explored), "memory": r.max_frontier}
    r = ucs(DecisionProblem(p))
    abstract = {"cost": r.cost, "taken": len(r.explored), "path": r.path}
    return {"results": results, "abstract": abstract}


def api_best(data):
    g = world(data)
    agent = UtilityBasedAgent(data.get("driver", "regular"))
    return {"options": agent.rank(g, tuple(data.get("start") or g.entrance))[:5]}


def api_agents(data):
    driver = data.get("driver", "regular")
    return {"rows": compare(500, driver)}


def api_duel(data):
    g = world(data)
    driver = data.get("driver", "regular")
    me, rival = g.entrance, (0, 6, 12)
    free = g.free_spots(driver)
    walk = g.walk_distances()
    contested = sorted((s for s in free if s[0] == 0), key=lambda s: walk[s])[:3]
    out = play(ParkingDuel(g, me, rival, contested, driver), depth=int(data.get("depth", 6)))
    out["contested"] = contested
    return out


def api_genetic(data):
    cars = ["regular"] * 8 + ["accessible"] * 2 + ["electric"] * 2
    random.Random(3).shuffle(cars)
    garage = world(data)
    # a group of 12 needs room: if the garage is too full, some cars leave first
    spots, rng = garage.find("PHE"), random.Random(5)
    taken = [s for s in spots if s in garage.occupied]
    missing = 18 - (len(spots) - len(taken))
    if missing > 0:
        garage.occupied -= set(rng.sample(taken, min(missing, len(taken))))
    problem = Assignment(garage, cars)
    return {**evolve(problem), "drivers": cars, "occupied": sorted(garage.occupied)}


def api_traffic(data):
    return {"frames": simulate(world(data), seed=random.randrange(10**6))}


def api_lab(data):
    traces = {m: trace_best_first(SLIDE_MAP, m) for m in ("UCS", "Greedy", "A*")}
    traces["A* (h(D) = 9)"] = trace_best_first(inflated_map(D=9), "A*")
    return {"traces": traces,
            "alphabeta": alphabeta_trace([[[3, 5], [6, 9]], [[1, 2], [0, -1]]]),
            "genetic": genetic_example(), "heuristics": heuristic_experiment(world(data))}


ROUTES = {"/api/lab": api_lab, "/api/traffic": api_traffic,
          "/api/init": api_init, "/api/search": api_search, "/api/best": api_best,
          "/api/agents": api_agents, "/api/duel": api_duel, "/api/genetic": api_genetic}


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        route = ROUTES.get(self.path)
        if not route:
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            body, status = route(json.loads(self.rfile.read(length) or b"{}")), 200
        except Exception as e:                       # report the problem to the page
            body, status = {"error": str(e)}, 400
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except ConnectionError:               # the browser left (changed tab): nothing to do
            pass

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Smart Parking is running on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(WEB))).serve_forever()
