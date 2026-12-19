# 🚚 Disaster Relief Resource Distribution Simulator

A command-line simulation that decides how to send relief supplies (water, food, medical kits) from distribution centres to disaster-affected camps. It ranks camps by need, finds the shortest delivery route with Dijkstra's algorithm, and lets you inject live events such as road blockages and restocks while the simulation runs.

## Features

- **Per-resource priority scoring** for every camp (severity, unmet need, vulnerable population)
- **Shortest-path routing** with Dijkstra's algorithm (`heapq` priority queue)
- **One vehicle trip per round**, with a configurable vehicle capacity
- **Priorities recalculated after every delivery**
- **Live events:** block or reopen roads, and restock distribution centres mid-simulation
- **Smart skipping:** camps that are cut off or have no available stock are skipped, with a stated reason
- **Final report** covering remaining needs, unreachable camps, camps with no stock, and centre inventory
- No external dependencies (standard library only)

## Requirements

- Python 3.6+

## Getting Started

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
python relief_simulation.py
```

> Replace `relief_simulation.py` with the actual filename of your script.

## How It Works

### Priority formula

For each camp and each resource, the priority is:

```
P = 0.5 * S + 0.3 * R + 0.2 * V
```

| Symbol | Meaning |
| --- | --- |
| `S` | Severity of the camp's situation (0-100) |
| `R` | Outstanding need as a percentage of the required amount |
| `V` | Vulnerable people as a percentage of the camp's population |

### Each round (one vehicle trip)

1. Rank every (camp, resource) pair that still has an unmet need.
2. Take the highest-priority pair that can actually be served.
3. Find the nearest reachable distribution centre that has stock.
4. Deliver `min(need, centre stock, vehicle capacity)` units along the shortest route.
5. Recalculate all priorities and repeat.

The simulation ends when all needs are met, when nothing more can be delivered, or when you type `done`.

## Commands

Enter commands at the `>` prompt each round. Press **Enter** on an empty line to dispatch the next vehicle.

| Command | Description | Example |
| --- | --- | --- |
| `block A B` | Block the road between two nodes | `block D2 C4` |
| `unblock A B` | Reopen a blocked road | `unblock D2 C4` |
| `restock D res qty` | Add stock to a distribution centre | `restock D1 water 300` |
| `status` | Show centre stock and blocked roads | `status` |
| `help` | Show the command list | `help` |
| `done` | Stop and print the final report | `done` |

Valid resources: `water`, `food`, `medical`.

## Sample Output

```text
===== Round 1 (one vehicle trip) =====
  Selected camp       : C4 (needed 150 L of water)
  Priority before     : 84.83
  Distribution centre : D2 (5 km)
  Delivery route      : D2 -> C4
  Quantity allocated  : 150 L
  Priority after      : 59.83
  Remaining need      : 0 L
```

> Values shown are illustrative. Run the script to see actual output.

## Customizing the Scenario

Edit the data section at the top of the script to test other scenarios:

| Setting | What it controls |
| --- | --- |
| `VEHICLE_CAPACITY` | Maximum units carried per trip (default: `300`) |
| `RESOURCES` / `UNITS` | Resource types and their units |
| Road list (`add_road` calls) | Network layout and distances in km |
| `centres` | Starting stock at each distribution centre |
| `camps` (`make_camp`) | Population, vulnerable count, severity, requirements, and stock on hand |

## Project Structure

```text
.
├── relief_simulation.py   # Main simulation script
└── README.md
```

## Ideas for Improvement

- Multiple vehicles running at the same time
- Load camp and centre data from JSON or CSV
- Visualize the road network and delivery routes
- Delivery time estimates and road-condition weights
- Unit tests for priority and routing logic
