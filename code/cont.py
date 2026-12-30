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
