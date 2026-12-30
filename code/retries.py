"""Room for 1,000 calls per second, 900 new users per second. The service stops for 10 seconds. What do retries do?"""
import collections, random

def run(kind, end=600):
    rng, due, peak, back, budget = random.Random(0), collections.defaultdict(list), 0, None, 0.0
    for t in range(end):
        now = due.pop(t, []) + [0] * 900               # value = tries so far
        peak = max(peak, len(now))
        up = not 20 <= t < 30
        # every call above the limit wastes 10% of the work of a real one, because it must be read and refused
        room = max(0, int(1000 - 0.1 * max(0, len(now) - 1000))) if up else 0
        rng.shuffle(now)
        failed = now[room:]
        if t >= 30 and back is None and not failed: back = t - 30
        budget = min(100, budget + 0.1 * min(room, len(now)))  # retries allowed: 10% of the successful calls
        for tries in failed:
            if tries >= 6: continue
            if kind == "every second": due[t + 1].append(tries + 1)
            else:
                if kind == "random waits + budget":
                    if budget < 1: continue
                    budget -= 1
                due[t + rng.randint(1, 2 ** (tries + 1))].append(tries + 1)
    return peak, back

for k in ("every second", "random waits", "random waits + budget"):
    peak, back = run(k)
    print(f"{k:22} peak {peak:5,} calls per second   healthy again " + (f"after {back} s" if back is not None else "never in 10 minutes"))
