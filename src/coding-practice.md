group: Practice
title: Systems coding practice
lead: Two programs worth writing yourself, because AI labs ask similar problems in separate coding rounds. In a design round you only explain them.
meta: 9 programs, all of them run
---
## Is this for you?
A design round asks you to explain. A coding round asks you to write something that works, usually in 45 to 60 minutes. Public reports for AI labs mention practical problems about queues, parallel work, retries and files, more than classic puzzles.

| Problem | Comes from | Time to aim for |
|---|---|---|
| Request batcher | [LLM inference API](#case-inference) | 35 minutes |
| Resumable parallel downloader | [Model weights](#case-weights) | 40 minutes |

@tip How to practise
Read the task and write your own version before you open the solution. Start with the simplest version that works, then add one requirement at a time, as an interviewer would.
@end

## Problem 1. Request batcher
**Task.** A function runs a list of up to 100 inputs on a GPU. Users call `submit(x)` one at a time and wait for their own result. Write the part in between.

**The interviewer adds, one by one:**

1. A full queue must refuse at once.
2. Each request has a time limit. Do not spend GPU time on users who have gone.
3. One bad input must not fail the others.

**What they look for:** each result reaches the right user, no busy waiting, no lost requests when the batch fails.

@more See the solution and its output
```python run batcher.py
import asyncio, time

class Batcher:
    def __init__(self, run_batch, max_batch=100, max_queue=400):
        self.run_batch, self.max_batch = run_batch, max_batch
        self.q = asyncio.Queue(max_queue)

    async def submit(self, x, timeout):
        fut = asyncio.get_running_loop().create_future()
        try: self.q.put_nowait((time.monotonic() + timeout, x, fut))
        except asyncio.QueueFull: raise RuntimeError("429 queue full")   # fail fast
        return await asyncio.wait_for(fut, timeout)

    async def loop(self):
        while True:
            batch = [await self.q.get()]              # sleep until there is work
            while len(batch) < self.max_batch and not self.q.empty():
                batch.append(self.q.get_nowait())     # take what is waiting, never wait for more
            now = time.monotonic()
            batch = [b for b in batch if b[0] > now and not b[2].done()]   # user gone
            if not batch: continue
            try:
                outs = await self.run_batch([x for _, x, _ in batch])
                for (_, _, f), o in zip(batch, outs):
                    if not f.done(): f.set_result(o)
            except Exception as e:
                await self.isolate(batch, e)

    async def isolate(self, batch, err):
        """One bad input must not fail 99 good ones: split in half and try again."""
        if len(batch) == 1:
            if not batch[0][2].done(): batch[0][2].set_exception(err)
            return
        for half in (batch[:len(batch)//2], batch[len(batch)//2:]):
            try:
                outs = await self.run_batch([x for _, x, _ in half])
                for (_, _, f), o in zip(half, outs):
                    if not f.done(): f.set_result(o)
            except Exception as e: await self.isolate(half, e)

calls = []
async def gpu(xs):
    calls.append(len(xs)); await asyncio.sleep(0.01)
    if "bad" in xs: raise ValueError("bad input")
    return [x.upper() for x in xs]

async def main():
    b = Batcher(gpu); t = asyncio.create_task(b.loop())
    out = await asyncio.gather(*[b.submit("bad" if i == 5 else f"r{i}", 2) for i in range(16)],
                               return_exceptions=True)
    print("answers:", out[:7]); print("GPU batches run:", calls); t.cancel()
asyncio.run(main())
```

**Reading it.** `submit` leaves a *future*, an empty box for the result, and waits for it. `loop` fills the boxes. The last output line shows the batch of 16 failing, then the halves being tried until the bad input is alone.
@end

## Problem 2. Resumable parallel downloader
**Task.** Download a very large file in parallel. If the process dies, the next start continues and does not begin again.

**The interviewer adds, one by one:**

1. Data can arrive damaged.
2. Other programs must never see a half-finished file.
3. The disk may be too small.

**What they look for:** the file on disk is the source of truth, hashes are checked before writing, and the rename at the end is one step.

@more See the solution and its output
```python run downloader.py
import hashlib, os, random, tempfile
from concurrent.futures import ThreadPoolExecutor
random.seed(1)
CHUNK = 64
BLOB  = random.randbytes(1000)                               # stands in for a weight file
MANIFEST = {"size": len(BLOB), "chunks": [hashlib.sha256(BLOB[i:i+CHUNK]).hexdigest()
                                          for i in range(0, len(BLOB), CHUNK)]}
fetched = []
def fetch(i, corrupt):                                       # an HTTP range request in real life
    fetched.append(i)
    data = BLOB[i*CHUNK:(i+1)*CHUNK]
    return b"?" * len(data) if i in corrupt and fetched.count(i) == 1 else data

def good(path, i):
    with open(path, "rb") as f:
        f.seek(i * CHUNK); return hashlib.sha256(f.read(CHUNK)).hexdigest() == MANIFEST["chunks"][i]

def download(path, stop_after=None, corrupt=()):
    part = path + ".part"
    if not os.path.exists(part):
        with open(part, "wb") as f: f.truncate(MANIFEST["size"])      # reserve the space
    todo = [i for i in range(len(MANIFEST["chunks"])) if not good(part, i)]
    print(f"{len(todo)} chunks to fetch")
    def one(i):
        for attempt in range(3):
            data = fetch(i, corrupt)
            if hashlib.sha256(data).hexdigest() == MANIFEST["chunks"][i]:
                with open(part, "r+b") as f: f.seek(i * CHUNK); f.write(data)
                return
            print(f"  chunk {i} failed its hash, fetching again")
        raise IOError(i)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, todo[:stop_after]))
    if stop_after: return print("  process killed")
    os.replace(part, path)                                   # atomic: the file appears whole or not at all
    print("  complete:", open(path, "rb").read() == BLOB)

with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "model.safetensors")
    download(p, stop_after=10)
    download(p, corrupt={12})
```

**Reading it.** `good` compares the bytes on disk with the manifest, so no separate progress file is needed. For a very large file you would add one, because hashing everything again takes minutes.
@end

## The programs behind the numbers
You do not need to write these in an interview. They are here so that you can check the results quoted in the system designs, or change the assumptions.

@more Batching with and without a waiting window
```python run micro.py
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
```

@end
@more Static and continuous batching
```python run batching.py
import random
random.seed(7)
jobs = [random.choice([20, 40, 60, 400]) for _ in range(400)]   # output tokens per request
SLOTS = 16

def static(jobs):                       # wait for the whole batch to finish
    steps = 0
    for i in range(0, len(jobs), SLOTS):
        steps += max(jobs[i:i + SLOTS])
    return steps

def continuous(jobs):                   # refill a slot the moment it is free
    queue, active, steps = list(jobs), [], 0
    while queue or active:
        while queue and len(active) < SLOTS:
            active.append(queue.pop(0))
        active = [t - 1 for t in active if t > 1]
        steps += 1
    return steps

for name, f in (("static", static), ("continuous", continuous)):
    s = f(jobs)
    print(f"{name:11}{s:6} steps   {sum(jobs)/(s*SLOTS):.0%} of slots doing useful work")
```

@end
@more Quota, borrowing and stopping jobs
```python run scheduler.py
from dataclasses import dataclass, field

@dataclass
class Job:
    id: str; team: str; gpus: int; priority: int; submitted: int
    can_preempt: bool = True
    placed: dict = field(default_factory=dict)      # node -> GPUs taken

class Scheduler:
    def __init__(self, nodes, quota):
        self.free, self.quota = dict(nodes), quota
        self.queue, self.running = [], []

    def used(self, team): return sum(j.gpus for j in self.running if j.team == team)
    def share(self, team): return self.used(team) / self.quota[team]

    def place(self, job, free):
        """All GPUs or nothing. Best fit: use the fullest node that still fits."""
        if job.gpus < 8:
            fits = [n for n in free if free[n] >= job.gpus]
            return {min(fits, key=lambda n: (free[n], n)): job.gpus} if fits else None
        whole = [n for n in sorted(free) if free[n] == 8][: job.gpus // 8]
        return {n: 8 for n in whole} if len(whole) == job.gpus // 8 else None

    def start(self, job, plan):
        for n, g in plan.items(): self.free[n] -= g
        job.placed = plan; self.running.append(job); self.queue.remove(job)
        print(f"  start   {job.id:9} {job.team:9} {job.gpus:3} GPUs on {sorted(plan)}")

    def victims(self, job):
        """Only a team inside its quota may preempt, and only from teams above theirs."""
        if self.used(job.team) + job.gpus > self.quota[job.team]: return None
        free, chosen, used = dict(self.free), [], {t: self.used(t) for t in self.quota}
        for v in sorted(self.running, key=lambda j: (j.priority, -j.submitted)):   # cheapest first
            if not v.can_preempt or used[v.team] <= self.quota[v.team]: continue
            for n, g in v.placed.items(): free[n] += g
            used[v.team] -= v.gpus; chosen.append(v)
            if self.place(job, free): return chosen
        return None

    def tick(self):
        # highest priority first, then the team furthest below its quota, then oldest
        for job in sorted(self.queue, key=lambda j: (-j.priority, self.share(j.team), j.submitted)):
            plan = self.place(job, self.free)
            if not plan and (vs := self.victims(job)):
                for v in vs:
                    for n, g in v.placed.items(): self.free[n] += g
                    v.placed = {}; self.running.remove(v); self.queue.append(v)
                    print(f"  preempt {v.id:9} {v.team:9} {v.gpus:3} GPUs returned to {job.team}")
                plan = self.place(job, self.free)
            if plan: self.start(job, plan)
            else: print(f"  wait    {job.id:9} {job.team:9} {job.gpus:3} GPUs")

s = Scheduler({f"n{i}": 8 for i in range(4)}, {"research": 16, "video": 16})
print("t=0  video fills the idle cluster")
s.queue += [Job(f"video-{i}", "video", 8, 1, i) for i in range(4)]; s.tick()
print("t=1  research asks for its 16 GPUs back")
s.queue += [Job("train-1", "research", 16, 1, 10)]; s.tick()
print("t=2  research wants 8 more than its quota")
s.queue += [Job("train-2", "research", 8, 1, 11)]; s.tick()
print("     shares:", {t: f"{s.share(t):.0%}" for t in s.quota})
```

@end
@more Swarm: file order against rarest first
```python run swarm.py
import numpy as np
rng = np.random.default_rng(5)
N, C = 200, 200            # nodes, chunks. In one round a node receives 1 chunk and sends 1 chunk.

def swarm(order):
    have = np.zeros((N + 1, C), bool); have[N] = True      # row N is the origin
    rounds = 0
    while not have[:N].all():
        rounds += 1
        count, sent, got = have.sum(0), np.zeros(N + 1, int), []
        cap = np.ones(N + 1, int)
        for n in rng.permutation(N):
            need = np.flatnonzero(~have[n])
            if order == "rarest first":
                need = need[np.lexsort((rng.random(len(need)), count[need]))]
            for c in need:                                  # first chunk some free peer can send
                peers = np.flatnonzero(have[:, c] & (sent < cap))
                if len(peers):
                    p = rng.choice(peers); sent[p] += 1; got.append((n, c)); break
        for n, c in got: have[n, c] = True
    return rounds

print("origin only        ", N * C, "rounds")
for o in ("in file order", "rarest first"):
    print(f"swarm, {o:13}", swarm(o), "rounds")
print("perfect            ", C, "rounds: the time for one node to receive the file once")
```

@end
@more Sending work to many GPU workers
```python run dispatch.py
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
```
@end
@more Scheduling rules compared: who waits?
```python run cluster.py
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
```
@end

@more Chain and swarm with slow and dead servers
```python run sick.py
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
```
@end
