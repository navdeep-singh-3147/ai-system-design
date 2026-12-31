"""Fixed minutes against a bucket: how many requests arrive in the worst second?

Page:      Rate limits and many customers
Run:       python3 rate_limit_windows.py    (one second)

900 customers may send 600 requests a minute each. All of them want more than that.

    Fixed minutes   At second 0, 60, 120 ... each customer gets 600 new requests.
                    He can send 100 in a second, so everything is used after 6 seconds.
    Bucket          Holds 100 at most, and 10 flow in each second. That is also 600 a minute.
                    Example: full (100) -> send 100 -> next second 10 flowed in -> send 10.

What to look for: both allow the same number in the long run. But with fixed minutes, the service
gets 90,000 requests in a second, and then nothing for 54 seconds. This repeats each minute.
"""

CUSTOMERS = 900
SECONDS = 180
LIMIT_PER_MINUTE = 600
FASTEST_PER_SECOND = 100  # what one customer can send in a second
BUCKET_SIZE = 100
REFILL_PER_SECOND = LIMIT_PER_MINUTE // 60


def fixed_minutes():
    """Requests of ONE customer in each second."""
    sent = []
    for second in range(SECONDS):
        if second % 60 == 0:
            left = LIMIT_PER_MINUTE  # a new minute: everything is allowed again
        now = min(left, FASTEST_PER_SECOND)
        left -= now
        sent.append(now)
    return sent


def bucket():
    """Requests of ONE customer in each second."""
    sent = []
    tokens = BUCKET_SIZE  # each bucket is full at the start
    for _ in range(SECONDS):
        tokens = min(BUCKET_SIZE, tokens + REFILL_PER_SECOND)
        now = min(tokens, FASTEST_PER_SECOND)
        tokens -= now
        sent.append(now)
    return sent


# All customers do the same at the same time. That is the worst case, and it is realistic:
# many programs wait for the new minute and then begin together.
print(f"{'Second':>8}{'Fixed minutes':>16}{'Bucket':>10}")
fixed, smooth = fixed_minutes(), bucket()
for second in (0, 1, 5, 6, 30, 59, 60, 61, 66):
    print(f"{second:>8}{fixed[second] * CUSTOMERS:>16,}{smooth[second] * CUSTOMERS:>10,}")
