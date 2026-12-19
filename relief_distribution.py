import heapq

# ------------------------------------------------------------------
# DATA (edit these to test other scenarios)
# ------------------------------------------------------------------
RESOURCES = ["water", "food", "medical"]
UNITS = {"water": "L", "food": "packets", "medical": "kits"}

# One ROUND = ONE VEHICLE TRIP. In each round the program picks the single
# highest-priority (camp, resource) pair that can be served, sends one vehicle
# carrying one resource (up to VEHICLE_CAPACITY units), then recalculates all
# priorities before the next round.
VEHICLE_CAPACITY = 300

# 1. Weighted graph: nodes = camps + distribution centres, weight = distance (km)
graph = {}
original_roads = {}  # remembers every road so a blocked one can be reopened


def add_road(a, b, km):
    graph.setdefault(a, {})[b] = km
    graph.setdefault(b, {})[a] = km
    original_roads[frozenset((a, b))] = km


def block_road(a, b):
    graph[a].pop(b, None)
    graph[b].pop(a, None)


def unblock_road(a, b):
    km = original_roads[frozenset((a, b))]
    graph[a][b] = km
    graph[b][a] = km


for a, b, km in [("D1", "C1", 4), ("D1", "C2", 6), ("C1", "C2", 3),
                 ("C2", "C3", 5), ("C2", "C4", 7), ("D2", "C3", 4),
                 ("D2", "C4", 5), ("C3", "C4", 3)]:
    add_road(a, b, km)

# 2. Supplies stored at each distribution centre
centres = {
    "D1": {"water": 600, "food": 300, "medical": 80},
    "D2": {"water": 500, "food": 400, "medical": 60},
}


# 3. Camp data: population, vulnerable people, severity (0-100),
#    required amount and amount currently available at the camp
def make_camp(pop, vulnerable, severity, water, food, medical, have_water=0):
    return {
        "population": pop, "vulnerable": vulnerable, "severity": severity,
        "required": {"water": water, "food": food, "medical": medical},
        "available": {"water": have_water, "food": 0, "medical": 0},
    }


camps = {
    "C1": make_camp(500, 120, 80, 300, 200, 40),
    "C2": make_camp(350, 100, 90, 250, 150, 30),
    "C3": make_camp(700, 200, 60, 400, 300, 60, have_water=100),
    "C4": make_camp(250, 80, 95, 150, 100, 25),
}


# ------------------------------------------------------------------
# CORE FUNCTIONS
# ------------------------------------------------------------------
def outstanding(camp_name, res):
    c = camps[camp_name]
    return max(0, c["required"][res] - c["available"][res])


def priority(camp_name, res):
    """P = 0.5*S + 0.3*R + 0.2*V  (calculated separately for each resource)"""
    c = camps[camp_name]
    S = c["severity"]
    required = c["required"][res]
    R = outstanding(camp_name, res) / required * 100 if required else 0
    V = c["vulnerable"] / c["population"] * 100
    return 0.5 * S + 0.3 * R + 0.2 * V


def shortest_paths(start):
    """Dijkstra's algorithm: distance and previous node for every node."""
    dist = {n: float("inf") for n in graph}
    prev = {}
    dist[start] = 0
    pq = [(0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in graph[u].items():
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def find_centre(camp_name, res):
    """Nearest reachable centre that has stock of res.
    Returns (centre, distance, route, None) on success, or
    (None, None, None, reason) where reason is 'disconnected' or 'no_stock'."""
    dist, prev = shortest_paths(camp_name)
    reachable = [d for d in centres if dist[d] < float("inf")]
    if not reachable:
        return None, None, None, "disconnected"
    with_stock = [d for d in reachable if centres[d][res] > 0]
    if not with_stock:
        return None, None, None, "no_stock"
    best = min(with_stock, key=lambda d: dist[d])
    route = [best]
    while route[-1] != camp_name:
        route.append(prev[route[-1]])
    return best, dist[best], route, None


# ------------------------------------------------------------------
# 10. LIVE EVENTS: road blockages and stock replenishments
# ------------------------------------------------------------------
HELP = """
  Commands (type one per line; press Enter on an empty line to continue):
    block A B            block the road between A and B     e.g. block D2 C4
    unblock A B          reopen a blocked road              e.g. unblock D2 C4
    restock D res qty    add stock to a centre              e.g. restock D1 water 300
    status               show centre stock and blocked roads
    help                 show this list
    done                 stop the simulation and print the final report"""


def show_status():
    print("  Centre stock:")
    for d, stock in centres.items():
        print("    " + d + ": " + ", ".join(
            f"{r}: {q} {UNITS[r]}" for r, q in stock.items()))
    blocked = [tuple(sorted(k)) for k in original_roads
               if tuple(k)[1] not in graph[tuple(k)[0]]]
    print("  Blocked roads: " +
          (", ".join(f"{a}-{b}" for a, b in sorted(blocked)) or "none"))


def handle_command(line):
    """Process one command. Returns True if the user typed 'done'."""
    parts = line.split()
    cmd = parts[0].lower()
    try:
        if cmd == "done":
            return True
        elif cmd == "help":
            print(HELP)
        elif cmd == "status":
            show_status()
        elif cmd in ("block", "unblock") and len(parts) == 3:
            a, b = parts[1].upper(), parts[2].upper()
            if frozenset((a, b)) not in original_roads:
                print(f"  No road exists between {a} and {b}.")
            elif cmd == "block":
                if b not in graph[a]:
                    print(f"  Road {a}-{b} is already blocked.")
                else:
                    block_road(a, b)
                    print(f"  [EVENT] Road {a}-{b} is now BLOCKED")
            else:
                if b in graph[a]:
                    print(f"  Road {a}-{b} is already open.")
                else:
                    unblock_road(a, b)
                    print(f"  [EVENT] Road {a}-{b} is now OPEN")
        elif cmd == "restock" and len(parts) == 4:
            d, res, qty = parts[1].upper(), parts[2].lower(), int(parts[3])
            if d not in centres:
                print(f"  Unknown distribution centre '{d}'.")
            elif res not in RESOURCES:
                print(f"  Unknown resource '{res}'. Use: {', '.join(RESOURCES)}")
            elif qty <= 0:
                print("  Quantity must be a positive number.")
            else:
                centres[d][res] += qty
                print(f"  [EVENT] {d} restocked with {qty} {UNITS[res]} of {res}")
        else:
            print("  Unrecognised command. Type 'help' for the list.")
    except ValueError:
        print("  Quantity must be a whole number.")
    return False


def read_events(prompt="  > "):
    """Let the user enter events until they press Enter on a blank line.
    Returns True if the user wants to stop the simulation."""
    while True:
        try:
            line = input(prompt).strip()
        except EOFError:
            return True  # no more input available: stop cleanly
        if not line:
            return False
        if handle_command(line):
            return True


# ------------------------------------------------------------------
# SIMULATION
# ------------------------------------------------------------------
def print_initial_priorities():
    # Requirement 4: priority calculated separately for EACH resource
    print("Initial camp priorities (per resource):")
    print(f"  {'Camp':<6}" + "".join(f"{r.capitalize():>10}" for r in RESOURCES))
    for c in camps:
        print(f"  {c:<6}" + "".join(f"{priority(c, r):>10.2f}" for r in RESOURCES))


def try_one_trip():
    """Attempt ONE vehicle trip to the highest-priority serviceable camp.
    Returns 'delivered', 'done' (no needs left) or 'stuck' (needs remain but
    nothing can be delivered right now)."""
    candidates = sorted(
        ((priority(c, r), c, r)
         for c in camps for r in RESOURCES if outstanding(c, r) > 0),
        reverse=True)
    if not candidates:
        print("  All requirements fulfilled.")
        return "done"

    for p_before, camp_name, res in candidates:
        centre, dist, route, reason = find_centre(camp_name, res)
        if centre is None:
            why = ("camp cut off from all distribution centres"
                   if reason == "disconnected"
                   else f"reachable, but no reachable centre has {res} in stock")
            print(f"  Skipped {camp_name} ({res}): {why}")
            continue

        need = outstanding(camp_name, res)
        qty = min(need, centres[centre][res], VEHICLE_CAPACITY)  # req. 7

        centres[centre][res] -= qty                              # req. 8
        camps[camp_name]["available"][res] += qty

        p_after = priority(camp_name, res)                       # req. 9
        unit = UNITS[res]
        print(f"  Selected camp       : {camp_name} (needed {need} {unit} of {res})")
        print(f"  Priority before     : {p_before:.2f}")
        print(f"  Distribution centre : {centre} ({dist} km)")
        print(f"  Delivery route      : {' -> '.join(route)}")
        print(f"  Quantity allocated  : {qty} {unit}")
        print(f"  Priority after      : {p_after:.2f}")
        print(f"  Remaining need      : {outstanding(camp_name, res)} {unit}")
        return "delivered"
    return "stuck"


def run():
    print("\nEach round = one vehicle trip (max "
          f"{VEHICLE_CAPACITY} units of one resource).")
    print(HELP)
    round_no = 0
    while True:
        round_no += 1
        print(f"\n===== Round {round_no} (one vehicle trip) =====")
        print("  Enter road blockages / restocks for this round, "
              "or press Enter to dispatch:")
        if read_events():
            print("  Simulation stopped by user.")
            break

        result = try_one_trip()
        if result == "done":
            break
        if result == "stuck":
            print("  No delivery possible right now.")
            print("  Reopen a road or restock a centre to continue, "
                  "or press Enter / type 'done' to finish:")
            events_before = (str(centres), str(graph))
            stop = read_events()
            if stop or events_before == (str(centres), str(graph)):
                break  # user stopped, or nothing changed so nothing can change


def final_report():
    print("\n" + "=" * 44)
    print("FINAL REPORT")
    print("=" * 44)

    print("\nRemaining resource requirements:")
    any_left = False
    for c in camps:
        left = {r: outstanding(c, r) for r in RESOURCES if outstanding(c, r) > 0}
        if left:
            any_left = True
            print(f"  {c}: " + ", ".join(
                f"{r}: {q} {UNITS[r]}" for r, q in left.items()))
    if not any_left:
        print("  None")

    # Two different reasons a camp can go unserved, reported separately.
    disconnected = []   # no road path to ANY distribution centre
    no_stock = {}       # reachable, but no reachable centre holds the resource
    for c in camps:
        dist, _ = shortest_paths(c)
        needs = [r for r in RESOURCES if outstanding(c, r) > 0]
        if not needs:
            continue
        reachable = [d for d in centres if dist[d] < float("inf")]
        if not reachable:
            disconnected.append(c)
            continue
        starved = [r for r in needs
                   if all(centres[d][r] == 0 for d in reachable)]
        if starved:
            no_stock[c] = starved

    print("\nUnreachable camps (cut off from every distribution centre):")
    print("  " + (", ".join(disconnected) if disconnected else "None"))

    print("\nReachable camps that could not be supplied (no stock available):")
    if no_stock:
        for c, rs in no_stock.items():
            print(f"  {c}: no stock of {', '.join(rs)} at any reachable centre")
    else:
        print("  None")

    print("\nDistribution centre inventory:")
    for d, stock in centres.items():
        print(f"  {d}: " + ", ".join(
            f"{r}: {q} {UNITS[r]}" for r, q in stock.items()))


if __name__ == "__main__":
    print_initial_priorities()
    run()
    final_report()
