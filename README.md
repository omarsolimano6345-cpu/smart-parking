Smart Parking

An interactive two-floor smart garage that finds the best parking spot for every car. It was built for CS313 Artificial Intelligence and applies the course sections (intelligent agents, problem formulation, uninformed and informed search, adversarial search and genetic algorithms) to a single, visual example.

Pure Python 3 standard library on the back end and a plain HTML canvas on the front end. There is nothing to install.

Quick start

Requires Python 3.9 or newer (tested on 3.13).

bash
python server.py            # then open http://localhost:8000
python server.py 8001       # use another port if 8000 is busy
python -m unittest -v       # run the test suite

On Windows use py server.py if python is not recognised. Keep the terminal open while you use the app, and press Ctrl+F5 in the browser after updating.

What it does

A car enters at X, has to park, and then people walk to the lift L. The garage has regular (P), accessible (H) and electric-charging (E) spots, congested lanes (cost 3), closed areas, and a ramp (cost 5) between the floors.

Tab	What you see	Course section
Search	BFS, DFS, IDS, UCS, Greedy and A* run on the garage. Blue squares are the states each algorithm explored, then the car drives the path it found. Includes the decision-point abstraction.	S3, S4, S5
Best spot	A utility-based agent ranks every free spot by -(drive + 2 × walk) and drives to the best one. Change the garage while it drives and it re-plans from its current position.	S1, S2
Agents	The five agent types of the course compared on the same 500 simulated worlds.	S2
Duel	Two drivers compete for the same spots using minimax, alpha-beta pruning and an evaluation function.	S6
Genetic	A genetic algorithm assigns 12 arriving cars to spots at once and is compared with first-come-first-served.	S7
Race	BFS, UCS and A* race side by side to the farthest free spot.	S4, S5
Live traffic	Many cars arrive, park and leave. Each is an agent that re-plans when someone takes its spot.	S2
Slides lab	Step-by-step traces that reproduce the exact numbers printed in the slides.	S5, S6, S7
Auto demo	Walks through all tabs automatically.	—

You can click the garage to edit it: toggle parked cars, add congestion, or close a lane. Choose the driver type (regular, accessible, electric) from the toolbar.

How the course maps to the code
File	Section	Content
parking/problem.py	S3, S4, S5	The Problem base class (the five parts) and the road map used in the slides
parking/garage.py	S3, S5	The garage and ParkingProblem: state, actions, transition model, goal test, cost, and the Manhattan heuristic
parking/abstraction.py	S3	Decision-point formulation: a corridor becomes one action
parking/search.py	S4, S5	BFS, DFS, DLS, IDS, UCS, Greedy best-first and A*
parking/agents.py	S1, S2	PEAS description, the five agents, and the performance measure
parking/adversarial.py	S6	Minimax, alpha-beta pruning, EVAL and the parking duel
parking/genetic.py	S7	Roulette selection, crossover, mutation, elitism and the assignment problem
parking/traffic.py	S2	Multi-agent, dynamic simulation
parking/lab.py	S5, S6, S7	Slide traces and the heuristic experiment
server.py, web/index.html	S1	HTTP API and the browser front end
tests/test_parking.py	all	Regression tests with numbers taken from the slides
Problem formulation
Part	In the garage
State	(floor, row, col)
Actions	Up, Down, Left, Right, RampUp, RampDown
Transition model	The neighbouring cell, or the same cell on the other floor for a ramp
Goal test	A free spot that suits the driver type
Action cost	1 per lane cell, 3 for congestion, 5 for a ramp

Cars never drive through a parking spot, only into the goal spot. The heuristic is the Manhattan distance plus 5 per floor change to the nearest goal. It ignores walls and congestion (a relaxed problem), so it never overestimates and A* stays optimal.

Results

Performance measure: drive cost + 2 × walking distance to the lift, and 200 if the car never parks. Each agent is run on the same 500 random worlds with the garage 85% full (the Learning agent first trains on 500 separate worlds):

Agent	Parked	Average score (lower is better)
Simple reflex	27%	151.7
Model-based	66%	84.5
Goal-based (A*)	96%	31.1
Utility-based	92%	37.2
Learning	93%	35.6

Goal-based beats utility-based here because, in a crowded garage, the utility agent often aims at a distant spot that is taken before it arrives. The learning agent reduces this slightly. In a less crowded garage (70% full) utility-based is better.

The genetic algorithm improves only slightly on first-come-first-served (for example a total cost of 386 against 389). The problem is small and the baseline is strong, and a genetic algorithm gives no guarantee of the optimum.

Tests

python -m unittest -v runs 12 tests. They check, among others, the numbers printed in the slides:

Check	Expected
S5 road map: UCS, Greedy, A*	5 km (7 nodes taken out), 10 km (3), 5 km (4)
S5 with an inflated h(D) = 9	A* returns 9 km instead of 5 km
S6 minimax tree	value 3
S6 alpha-beta	value 5 with 5 of 8 leaves; the exercise tree with 6 of 9
S7 worked example	selection 1001, 1100, 0110, 1001; one-point crossover 1000, 1101; bit flip 1010; average fitness 82.5 → 93.5

They also verify that every algorithm returns a legal path to a suitable spot for every driver type, that A* and the abstraction match the UCS optimum, that a full garage returns no solution, and that the genetic algorithm never uses a spot twice.

Assumptions and simplifications
Everything is simulated. There is no camera, sensor or other hardware.
The ramp cost (5), the walking weight (2), the failure score (200) and the learning agent's risk factor are our own choices, not from the slides.
IDS and DLS skip a state already visited at an equal or smaller depth, so the search stays fast on a large garage.
The parking duel is a simplification: real parking is not fully zero-sum.
In the live traffic, a car waits behind another for two ticks and then squeezes past, which avoids deadlock.
Project layout
smart-parking/
├── parking/        # problem formulation, search, agents, games, genetic, traffic
├── web/            # single-page front end (HTML canvas)
├── tests/          # unit tests
├── server.py       # standard-library HTTP server and JSON API
└── README.md

The course slides are not included in this repository.
