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
