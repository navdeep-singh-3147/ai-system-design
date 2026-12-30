"""Waiting time on a replica with 96 places: even arrivals against bursts, at the same average load."""
import heapq, random

PLACES, SERVICE = 96, 11.0          # users at the same time, average seconds per answer

def p95_wait(load, bursts, seed=1, n=300_000):
    rng, free, t, waits = random.Random(seed), [0.0] * PLACES, 0.0, []
    rate = PLACES * load / SERVICE
    for _ in range(n):
        m = (2 if t % 60 < 20 else 0.5) if bursts else 1      # average stays the same
        t += rng.expovariate(rate * m)
        start = max(t, heapq.heappop(free))
        waits.append(start - t)
        heapq.heappush(free, start + rng.expovariate(1 / SERVICE))
    waits = sorted(waits[20_000:])
    return waits[int(0.95 * len(waits))]

for load in (0.6, 0.7, 0.8, 0.9):
    print(f"{load:.0%}  even {p95_wait(load, False):5.1f} s   bursts {p95_wait(load, True):5.1f} s")
