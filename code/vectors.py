"""Approximate search with groups (IVF): how many groups must we open to find the true nearest texts?"""
import numpy as np

rng = np.random.default_rng(0)
N, D, GROUPS, Q = 200_000, 64, 447, 300
topics = rng.normal(size=(2_000, D))
data = topics[rng.integers(0, 2_000, N)] + 0.7 * rng.normal(size=(N, D))
data /= np.linalg.norm(data, axis=1, keepdims=True)
query = data[rng.integers(0, N, Q)] + 0.08 * rng.normal(size=(Q, D))
query /= np.linalg.norm(query, axis=1, keepdims=True)

centres = data[rng.choice(N, GROUPS, replace=False)].copy()
for _ in range(8):                                   # a short k-means
    owner = np.argmax(data @ centres.T, axis=1)
    for g in range(GROUPS):
        if (owner == g).any():
            centres[g] = data[owner == g].mean(0)
    centres /= np.linalg.norm(centres, axis=1, keepdims=True)
owner = np.argmax(data @ centres.T, axis=1)
truth = np.argsort(-(query @ data.T), axis=1)[:, :10]
order = np.argsort(-(query @ centres.T), axis=1)
for probes in (1, 4, 16, 64, 447):
    hit = read = 0
    for i in range(Q):
        ids = np.flatnonzero(np.isin(owner, order[i, :probes]))
        best = ids[np.argsort(-(data[ids] @ query[i]))[:10]]
        hit += len(set(best) & set(truth[i])); read += len(ids)
    print(f"{probes:4} groups  {read / Q / N:6.1%} of the data read   {hit / Q / 10:6.1%} of the true top 10 found")
