"""How long should a worker own a job, before another worker may take it?

Page:      Saving state and recovery
Run:       python3 lock_time.py    (one second)

A worker takes a job and locks it for some seconds. If the worker dies, the lock ends, and
another worker takes the job. But if the job is only SLOW, the lock ends too early, and the same
job runs twice.

    Example: lock 60 seconds. A job needs 75. At second 60, a second worker starts it again.
    If the job sends money, it is sent twice.

What to look for: the typical job needs 40 seconds. A lock of 60 looks safe, and still 28% of the
jobs start twice, because some jobs are much slower. Look at the slowest 1% and not at the typical
job. Better: a short lock that the worker renews while it works.
"""

import math
import random

JOBS = 100_000

random.seed(0)

# Job times are not spread evenly. Most are near 40 seconds, and a few take several minutes.
# This shape (log-normal) is typical for calls to models and tools.
seconds = sorted(random.lognormvariate(math.log(40), 0.7) for _ in range(JOBS))

print("Time of a job")
for name, share in (("typical", 0.50), ("slowest 5% need more than", 0.95), ("slowest 1%", 0.99)):
    print(f"   {name:<28}{seconds[int(JOBS * share)]:>5.0f} s")

print("\nLock      Jobs that start twice")
for lock in (60, 120, 200, 300):
    too_slow = sum(time > lock for time in seconds) / JOBS
    print(f"{lock:>4} s{too_slow:>18.1%}")
