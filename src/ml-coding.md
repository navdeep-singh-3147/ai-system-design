group: Practice
title: ML coding from scratch
lead: The nine programs that are asked most often in ML coding rounds, short enough to write in an interview, each with a test. All of them were run, and the outputs are real.
---
## What this round is
You get an empty editor and a sentence such as "implement multi-head attention". 30 to 45 minutes, usually Python with NumPy or PyTorch. It is not a riddle. The interviewer checks if you know the shapes, if you test, and if you can explain each line.

| Do this | Because |
|---|---|
| Write the shapes as comments | Most mistakes are shapes |
| Say the test before you write the code | It shows how you work |
| Begin with the simple version | Then ask: "Shall I make it faster?" |
| Name the numerical danger | Overflow, log of 0, division by 0 |

Programs for *systems* rounds (a batcher, a downloader) are on [Systems coding practice](#coding-practice).

## 1. Softmax and cross-entropy {must}
**The trap:** `exp(1000)` is infinite. So subtract the largest score first. The result is the same, because only differences count.

```python run file="softmax and cross-entropy, safe for large numbers"
import numpy as np

def log_softmax(x):                          # x: (N, classes)
    x = x - x.max(-1, keepdims=True)         # now the largest is 0, exp cannot overflow
    return x - np.log(np.exp(x).sum(-1, keepdims=True))

def cross_entropy(logits, y):                # y: (N,) with the right class
    return -log_softmax(logits)[np.arange(len(y)), y].mean()

big = np.array([[1000., 998., 990.]])
print(np.exp(log_softmax(big)).round(3))
guess = cross_entropy(np.zeros((4, 128256)), np.array([1, 2, 3, 4]))
print("guessing, 128,256 classes:", guess.round(2))
```
**Follow-up:** "What is the gradient for the scores?" *Chances minus the right answer* (1 for the right class, 0 for the others). If the model gives 0.7 to the right class, its gradient is −0.3.

## 2. Multi-head attention, with its tests {must}
The most frequent question of all.

```python run file="attention in PyTorch, compared with the official version"
import math, torch, torch.nn as nn, torch.nn.functional as F

class Attention(nn.Module):
    def __init__(self, dim, heads):
        super().__init__()
        assert dim % heads == 0
        self.h, self.d = heads, dim // heads
        self.qkv = nn.Linear(dim, 3 * dim, bias=False)
        self.out = nn.Linear(dim, dim, bias=False)

    def forward(self, x):                              # x: (B, T, dim)
        B, T, D = x.shape
        q, k, v = [t.view(B, T, self.h, self.d).transpose(1, 2)
                   for t in self.qkv(x).chunk(3, -1)]      # each: (B, h, T, d)
        s = q @ k.transpose(-2, -1) / math.sqrt(self.d)    # (B, h, T, T)
        future = torch.triu(torch.ones(T, T, dtype=torch.bool), 1)
        s = s.masked_fill(future, float("-inf"))
        a = F.softmax(s, dim=-1)
        y = (a @ v).transpose(1, 2).reshape(B, T, D)
        return self.out(y)

torch.manual_seed(0)
m = Attention(64, 4); x = torch.randn(2, 10, 64); y = m(x)

# Test 1: the shares of a token must not depend on the future
x2 = x.clone(); x2[:, -1] += 5
diff = (m(x2)[:, :-1] - y[:, :-1]).abs().max()
print("earlier outputs changed by", diff.item())

# Test 2: same result as the official function
q, k, v = [t.view(2, 10, 4, 16).transpose(1, 2) for t in m.qkv(x).chunk(3, -1)]
o = F.scaled_dot_product_attention(q, k, v, is_causal=True)
o = m.out(o.transpose(1, 2).reshape(2, 10, 64))
print("same as PyTorch:", torch.allclose(o, y, atol=1e-6))
```
**Follow-ups:** "Add padding" (a second mask for empty places: also minus infinity, but a row that is completely masked gives NaN). "What is the cost?" (time and memory grow with T²). "Make it grouped-query" (fewer heads for k and v, repeated before the comparison).

## 3. Add a KV cache {must}
```python run file="reading everything at once, or token by token with a cache: same result"
import math, torch
torch.manual_seed(1)
D, T = 32, 8
Wq, Wk, Wv = [torch.randn(D, D) / math.sqrt(D) for _ in range(3)]
x = torch.randn(T, D)

def full(x):
    q, k, v = x @ Wq, x @ Wk, x @ Wv
    s = q @ k.T / math.sqrt(D)
    s = s.masked_fill(torch.triu(torch.ones(len(x), len(x)), 1).bool(), float("-inf"))
    return s.softmax(-1) @ v

K, V, out = torch.zeros(0, D), torch.zeros(0, D), []
for t in range(T):
    q = x[t] @ Wq                                   # only the new token
    K = torch.cat([K, (x[t] @ Wk)[None]])           # the notes grow by one row
    V = torch.cat([V, (x[t] @ Wv)[None]])
    out.append((q @ K.T / math.sqrt(D)).softmax(-1) @ V)   # no mask needed. Why?

print(torch.allclose(full(x), torch.stack(out), atol=1e-5), "cache:", tuple(K.shape))
```
**Why is no mask needed?** The future is not in the cache yet.

## 4. Choose the next token {must}
```python run file="temperature, top-k and top-p"
import numpy as np

def probs(logits, temp=1.0, top_k=None, top_p=None):
    if temp == 0:                                   # never divide by 0
        return np.eye(len(logits))[logits.argmax()]
    x = logits / temp
    if top_k:
        x = np.where(x < np.sort(x)[-top_k], -np.inf, x)
    p = np.exp(x - x.max()); p /= p.sum()
    if top_p:
        order = np.argsort(-p)
        before = np.cumsum(p[order]) - p[order]     # what came before this token
        p[order[before >= top_p]] = 0               # so the token that crosses p stays
        p /= p.sum()
    return p

s = np.array([5.0, 4.0, 3.0, 1.0])
for args in [dict(), dict(temp=0.5), dict(temp=0), dict(top_k=2), dict(top_p=0.9)]:
    print(f"{str(args):16}", probs(s, **args).round(2))
```
**The trap:** with top-p 0.9, the token that *crosses* 0.9 must stay. If the first one has 95%, a wrong version throws everything away.

## 5. A tokenizer (BPE) {must}
```python run file="learn the merges, then cut a new word"
from collections import Counter

def merge(word, pair):
    out, i = [], 0
    while i < len(word):
        if word[i:i + 2] == pair:
            out.append(pair[0] + pair[1]); i += 2
        else:
            out.append(word[i]); i += 1
    return tuple(out)

def train(counts, rounds):
    words, rules = {tuple(w): n for w, n in counts.items()}, []
    for _ in range(rounds):
        pairs = Counter()
        for w, n in words.items():
            for p in zip(w, w[1:]):
                pairs[p] += n
        if not pairs: break
        best = max(pairs, key=pairs.get)
        rules.append(best)
        words = {merge(w, best): n for w, n in words.items()}
    return rules

def encode(word, rules):
    w = tuple(word)
    for r in rules:                       # the same order as in training
        w = merge(w, r)
    return w

rules = train({"low": 5, "lower": 2, "newest": 6, "widest": 3}, 6)
print(["".join(r) for r in rules])
print(encode("lowest", rules), encode("newer", rules))
```
**Follow-up:** "Your training is slow." Each round counts everything again. Better: keep the counts, and change only the words that contain the merged pair.

## 6. LoRA {must}
```python run file="a LoRA layer that starts as the original"
import torch, torch.nn as nn

class LoRA(nn.Module):
    def __init__(self, base, rank=8, alpha=16):
        super().__init__()
        self.base = base
        for p in base.parameters(): p.requires_grad = False
        self.A = nn.Parameter(torch.randn(rank, base.in_features) * 0.01)
        self.B = nn.Parameter(torch.zeros(base.out_features, rank))    # zero: no change
        self.scale = alpha / rank

    def forward(self, x):
        # two thin steps. Never build the large B @ A here
        return self.base(x) + (x @ self.A.T @ self.B.T) * self.scale

    def merge(self):
        self.base.weight.data += self.scale * self.B @ self.A
        self.B.data.zero_()

torch.manual_seed(0)
base = nn.Linear(4096, 4096, bias=False); x = torch.randn(2, 4096); before = base(x)
l = LoRA(base)
n = sum(p.numel() for p in l.parameters() if p.requires_grad)
print("same at the start:", torch.equal(l(x), before))
print("trained:", n, f"= {n / 4096**2:.2%}")
nn.init.normal_(l.B, std=0.01); a = l(x).detach(); l.merge()
print("same after merging:", torch.allclose(a, l(x), atol=1e-3))
```

## 7. The DPO loss {must}
```python run file="from two chances to one loss"
import torch, torch.nn.functional as F

def answer_logp(logits, tokens, mask):         # logits: (B, T, vocab), shifted
    lp = logits.log_softmax(-1).gather(-1, tokens[..., None]).squeeze(-1)
    return (lp * mask).sum(-1)                 # only the answer counts

def dpo(new_good, new_bad, old_good, old_bad, beta=0.1):
    diff = (new_good - old_good) - (new_bad - old_bad)
    return -F.logsigmoid(beta * diff).mean()   # never log(sigmoid(x))

t = torch.tensor
print("start:  ", round(dpo(t([-12.]), t([-10.]), t([-12.]), t([-10.])).item(), 3))
print("learned:", round(dpo(t([-11.]), t([-13.]), t([-12.]), t([-10.])).item(), 3))
```
**The trap:** the mask. If the tokens of the question are counted too, both answers contain the same large number, and rounding eats the signal.

## 8. K-means {must}
```python run file="k-means without loops over the points"
import numpy as np

def kmeans(X, k, steps=50, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), k, replace=False)]                     # (k, d)
    for _ in range(steps):
        d = ((X[:, None] - C[None]) ** 2).sum(-1)                   # (n, k)
        lab = d.argmin(1)
        new = np.array([X[lab == j].mean(0) if (lab == j).any()     # a group can be empty!
                        else X[d.min(1).argmax()] for j in range(k)])
        if np.allclose(new, C): break
        C = new
    return C, lab, d.min(1).sum()

rng = np.random.default_rng(1)
X = np.concatenate([rng.normal(c, 0.5, (100, 2)) for c in ([0, 0], [5, 5], [0, 6])])
best = min((kmeans(X, 3, seed=s) for s in range(5)), key=lambda r: r[2])   # several starts
print(best[0].round(1).tolist(), np.bincount(best[1]))
```
**Follow-ups:** "Why several starts?" (it finds a *near* best solution, not always the best). "How do you choose k?" (look where the error stops falling quickly, and ask what the groups are *for*).

## 9. A small GPT that learns {must}
If you can write this without looking, you are ready for most rounds.

```python run file="60 lines: a complete small language model"
import torch, torch.nn as nn, torch.nn.functional as F
torch.manual_seed(0); torch.set_num_threads(2)
text = ("the rider picks up the order at the shop. the shop packs the order. "
        "the customer waits for the rider. the rider calls the customer. ") * 30
chars = sorted(set(text)); V = len(chars)
data = torch.tensor([chars.index(c) for c in text])
T, D, H = 32, 64, 4

class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.n1, self.n2 = nn.LayerNorm(D), nn.LayerNorm(D)
        self.qkv, self.o = nn.Linear(D, 3 * D), nn.Linear(D, D)
        self.ff = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))
    def forward(self, x):
        B, t, _ = x.shape
        q, k, v = [a.view(B, t, H, D // H).transpose(1, 2)
                   for a in self.qkv(self.n1(x)).chunk(3, -1)]
        y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.o(y.transpose(1, 2).reshape(B, t, D))
        return x + self.ff(self.n2(x))

class GPT(nn.Module):
    def __init__(self, layers=3):
        super().__init__()
        self.tok, self.pos = nn.Embedding(V, D), nn.Embedding(T, D)
        self.blocks = nn.Sequential(*[Block() for _ in range(layers)])
        self.norm, self.head = nn.LayerNorm(D), nn.Linear(D, V)
    def forward(self, i):
        x = self.tok(i) + self.pos(torch.arange(i.shape[1]))
        return self.head(self.norm(self.blocks(x)))

m = GPT(); opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
for step in range(301):
    s = torch.randint(0, len(data) - T - 1, (32,))
    x = torch.stack([data[a:a + T] for a in s])
    y = torch.stack([data[a + 1:a + T + 1] for a in s])
    loss = F.cross_entropy(m(x).view(-1, V), y.view(-1))
    opt.zero_grad(); loss.backward()
    nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
    if step % 100 == 0: print(step, round(loss.item(), 2))

out = torch.tensor([[chars.index(c) for c in "the shop "]])
with torch.no_grad():
    for _ in range(40):
        best = m(out[:, -T:])[:, -1].argmax(-1, keepdim=True)
        out = torch.cat([out, best], 1)
print("".join(chars[c] for c in out[0]))
```
The first loss must be near ln(V). Here V is about 20, so about 3.

@live What the interviewer asks while you write
I: You wrote `out[:, -T:]`. Why?
Y: The position table has only T rows. After 32 letters, I must cut the beginning, or it crashes. A real model has the same limit, only larger.
I: How would you make the writing faster?
Y: Now each new letter reads everything again. With a KV cache, only the new one. With learned positions and a moving window, the cache is wrong after 32 letters, because the positions of the old letters change. With rotary positions, this problem disappears.
I: Your loss is 0.1. Is the model good?
Y: It has learned this small text by heart, and that was the goal of the test. For "good", I need text that it has not seen.
N: The candidate explained a detail of the own code before it became a bug. That is the best thing that can happen in this round.
@end

## Plan for 40 minutes {must}
| Minutes | What you do |
|---|---|
| 0 to 5 | Repeat the task, ask: NumPy or PyTorch? batch? mask? Say how you will test |
| 5 to 25 | Simple version with shapes as comments |
| 25 to 32 | Run the test. If it fails, print the shapes first |
| 32 to 40 | Follow-ups: cost, numbers that are too large, a faster version |

**Practice:** each day one program, without looking, with a timer. After three weeks, you have written each of them twice.

## Short tasks to try next {extra}
- Beam search with 3 ways, and stop at the end token
- Logistic regression with your own gradient, checked by a small change of each weight
- Precision, recall and AUC without a library
- Rotary positions, with the test: move the whole text by 7 places, and the scores stay the same
- The InfoNCE loss from [Training embedding models](#embedding-training), for a batch of pairs
