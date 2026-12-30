import heapq, random
from collections import deque
random.seed(4)
W, BATCH, MS = 50, 100, 100          # workers, inputs per batch, time per batch

def run(rule, rps, slow=0, seconds=6):        # the first `slow` workers need 300 ms per batch
    q = [deque() for _ in range(W)]; shared = deque()
    busy = [False] * W; load = [0] * W       # load = waiting + running, as the senders count it
    t, end, n, lat, sizes = 0.0, seconds * 1000, 0, [], []
    ev = [(random.expovariate(rps / 1000), 0, "in", 0)]
    def start(w, t):
        nonlocal n
        src = shared if rule == "shared queue" else q[w]
        batch = [src.popleft() for _ in range(min(BATCH, len(src)))]
        busy[w] = bool(batch)
        if batch:
            n += 1; sizes.append(len(batch)); heapq.heappush(ev, (t + (300 if w < slow else MS), n, "done", (w, batch)))
    while ev:
        t, _, kind, x = heapq.heappop(ev)
        if kind == "in":
            if t < end:
                n += 1; heapq.heappush(ev, (t + random.expovariate(rps / 1000), n, "in", 0))
            if rule == "shared queue":
                shared.append(t); w = next((i for i in range(W) if not busy[i]), None)
            else:
                k = {"random": 1, "best of two": 2}[rule]
                w = min(random.sample(range(W), k), key=lambda i: load[i]); q[w].append(t); load[w] += 1
            if w is not None and not busy[w]: start(w, t)
        else:
            w, batch = x; lat += [t - a for a in batch if a > 1000]; load[w] -= len(batch); start(w, t)
    lat.sort(); return lat[len(lat)//2], lat[int(len(lat)*.99)], sum(sizes)/len(sizes)

for slow, rps in ((0, 40_000), (0, 47_500), (5, 40_000)):
    print(f"{rps:,} inputs/s, {slow} slow workers of {W}")
    for rule in ("random", "best of two", "shared queue"):
        p50, p99, b = run(rule, rps, slow)
        print(f"   {rule:13} p50 {p50:4.0f} ms   p99 {p99:5.0f} ms   avg batch {b:3.0f}")
