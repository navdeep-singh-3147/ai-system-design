import heapq, random

def jobs(seed, days=14, servers=125, load=0.92):
    """Small jobs of 1-4 GPUs, medium jobs of 1-4 servers, large jobs of 32 servers."""
    rng, t, out, work = random.Random(seed), 0.0, [], 0
    while work < load * servers * 8 * days * 24:
        r = rng.random()
        if r < .80:   g, h = rng.choice([1, 2, 4]), rng.uniform(.5, 6)
        elif r < .992: g, h = 8 * rng.choice([1, 2, 4]), rng.uniform(2, 24)
        else:         g, h = 256, rng.uniform(12, 30)
        out.append([0, g, h, h * rng.uniform(1, 2)]); work += g * h      # users guess up to 2x too long
    for j in out: j[0] = rng.uniform(0, days * 24)
    return sorted(out)

def run(js, policy, pack, pool=0, patience=0, servers=125, days=14):
    """pool: servers kept for small jobs. patience: hours a big job waits before it gets a reservation."""
    free = [8] * servers; q, run_, ev, wait, used = [], {}, [], [], 0.0
    for i, j in enumerate(js): heapq.heappush(ev, (j[0], 0, i))
    def place(g):
        if g < 8:
            fit = [s for s in range(pool or servers) if free[s] >= g]
            if not fit: return None
            s = min(fit, key=lambda s: free[s]) if pack else max(fit, key=lambda s: free[s]); return [(s, g)]
        whole = [s for s in range(pool, servers) if free[s] == 8]
        return [(s, 8) for s in whole[:g // 8]] if len(whole) >= g // 8 else None
    while ev:
        t, kind, i = heapq.heappop(ev)
        if kind == 0: q.append(i)
        else:
            for s, g in run_.pop(i)[1]: free[s] += g
        if ev and ev[0][0] == t: continue
        hold = None; k = 0
        while k < len(q):
            i = q[k]; a, g, h, guess = js[i]
            ok = hold is None or t + guess <= hold or (pool and g < 8)
            p = place(g) if ok else None
            if p:
                for s, n in p: free[s] -= n
                run_[i] = (t + guess, p); heapq.heappush(ev, (t + h, 1, i)); wait.append((g, t - a)); q.pop(k)
                used += g * min(h, max(0, days * 24 - t)); continue
            if policy == "strict order": break
            if policy == "reservation" and hold is None and g >= 8 and t - a >= patience:   # when will enough servers be free?
                left = free[:]; need = g // 8
                for end, pl in sorted(run_.values()):
                    for s, n in pl: left[s] += n
                    if sum(x == 8 for x in left[pool:]) >= need: hold = end; break
            k += 1
    def p95(f): w = sorted(x for g, x in wait if f(g)); return w[int(len(w) * .95)]
    return used / (servers * 8 * days * 24), p95(lambda g: g < 8), p95(lambda g: 8 <= g < 256), p95(lambda g: g == 256)

print("1,000 GPUs, two weeks, averages of 5 runs   p95 wait in hours")
print(f"{'rule':36}{'used':>8}{'small':>8}{'medium':>8}{'large':>8}")
for name, pol, pack, pool, pat in (("strict order, packed", "strict order", 1, 0, 0),
        ("anyone who fits, spread out", "fit", 0, 0, 0), ("anyone who fits, packed", "fit", 1, 0, 0),
        ("reservation at once", "reservation", 1, 0, 0), ("reservation after 24 h, small pool", "reservation", 1, 10, 24)):
    r = [run(jobs(s), pol, pack, pool, pat) for s in range(5)]; m = [sum(c) / 5 for c in zip(*r)]
    print(f"{name:36}{m[0]:8.0%}{m[1]:8.1f}{m[2]:8.1f}{m[3]:8.1f}")
