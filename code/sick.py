import numpy as np
N, C = 200, 200                      # servers, chunks. A healthy server can send 1 chunk per round.

def swarm(slow, dead, seed):
    rng = np.random.default_rng(seed)
    have = np.zeros((N + 1, C), bool); have[N] = True; alive = np.ones(N + 1, bool); done = np.zeros(N, int)
    r = 0
    while not (have[:N].all(1) | ~alive[:N]).all():
        r += 1
        if r == 50: alive[:dead] = False
        count, sent, got = have[alive].sum(0), np.zeros(N + 1, int), []
        up = alive & ~((np.arange(N + 1) < dead + slow) & (np.arange(N + 1) >= dead) & (r % 4 != 0))
        for n in rng.permutation(np.flatnonzero(up[:N])):
            need = np.flatnonzero(~have[n]); need = need[np.lexsort((rng.random(len(need)), count[need]))]
            for c in need:
                p = np.flatnonzero(have[:, c] & (sent < 1) & up)
                if len(p): k = rng.choice(p); sent[k] += 1; got.append((n, c)); break
        for n, c in got: have[n, c] = True
        done[(done == 0) & have[:N].all(1)] = r
    ok = np.sort(done[dead + slow:]); return ok[len(ok) // 2], ok[int(len(ok) * .95)]

def chain(slow, dead, seed):
    """Every server passes chunks on in order. A slow one needs 4 rounds per chunk; a dead one is skipped after 30."""
    rng = np.random.default_rng(seed); cost = np.ones(N); bad = rng.permutation(N)
    cost[bad[:slow]] = 4; extra = np.zeros(N); extra[bad[slow:slow + dead]] = 30
    t = np.arange(C, dtype=float); out = []
    for s in range(N):
        a = np.zeros(C); last = extra[s]
        for c in range(C): last = max(last, t[c]) + cost[s]; a[c] = last
        t = a; out.append(t[-1])
    ok = np.sort(np.delete(out, bad[:slow + dead])); return ok[len(ok) // 2], ok[int(len(ok) * .95)]

print("rounds until a healthy server is complete (200 is perfect)")
print(f"{'':28}{'chain p50':>10}{'p95':>6}{'swarm p50':>12}{'p95':>6}")
for name, s, d in (("all healthy", 0, 0), ("10 of 200 four times slower", 10, 0), ("4 servers die", 0, 4)):
    a = np.mean([chain(s, d, k) for k in range(20)], 0); b = np.mean([swarm(s, d, k) for k in range(2)], 0)
    print(f"{name:28}{a[0]:10.0f}{a[1]:6.0f}{b[0]:12.0f}{b[1]:6.0f}")
