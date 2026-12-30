import random, statistics as st
random.seed(3)
BATCH_MS, MAX_BATCH = 100, 100

def simulate(rps, wait_ms, seconds=120):
    t, arrivals = 0.0, []
    while t < seconds * 1000:
        t += random.expovariate(rps / 1000)
        arrivals.append(t)
    lat, sizes, i, gpu_free = [], [], 0, 0.0
    while i < len(arrivals):
        ready = arrivals[i]
        full  = arrivals[i + MAX_BATCH - 1] if i + MAX_BATCH <= len(arrivals) else 1e18
        # start when full or when the oldest request has waited long enough, but never on a busy GPU
        start = max(gpu_free, min(full, ready + wait_ms))
        j = i
        while j < len(arrivals) and j - i < MAX_BATCH and arrivals[j] <= start:
            j += 1
        gpu_free = start + BATCH_MS
        lat += [gpu_free - a for a in arrivals[i:j]]
        sizes.append(j - i)
        i = j
    lat.sort()
    return lat[len(lat)//2], lat[int(len(lat)*.99)], st.mean(sizes)

print("  req/s   wait    p50 ms   p99 ms   avg batch")
for rps in (100, 500, 900, 980):
    for w in (0, 20, 50):
        p50, p99, b = simulate(rps, w)
        print(f"{rps:7}{w:6}ms{p50:9.0f}{p99:9.0f}{b:11.0f}")
