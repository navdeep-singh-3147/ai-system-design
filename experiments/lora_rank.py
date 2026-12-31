"""How large must a LoRA be? Test it with a change that needs exactly two directions.

Page:      LoRA and other small additions
Run:       python3 lora_rank.py    (about 20 seconds)

LoRA freezes the large weight table and learns only two thin ones. Their product is added.

    Example: a table with 256 x 128 = 32,768 numbers.
    LoRA with rank 2: 2 x 128 + 256 x 2 = 768 numbers. That is 2% of it.

The experiment:
    1. A small network learns task A.
    2. The task changes to B. We build this change so that it has exactly 2 independent directions.
    3. We adapt the network: with LoRA of rank 1 to 32, and by training all weights.

What to look for: rank 1 is too small, rank 2 is enough, and more rank brings nothing.
"""

import copy

import torch
import torch.nn as nn
import torch.nn.functional as F

INPUTS, CLASSES = 128, 10
STEPS = 1500


class LoRA(nn.Module):
    """A frozen linear layer plus a small change that can be learned."""

    def __init__(self, layer, rank):
        super().__init__()
        self.layer = layer
        self.down = nn.Parameter(torch.randn(rank, layer.in_features) / rank**0.5 * 0.1)
        # "up" begins with zeros. So at the start, the change is 0 and the model is unchanged.
        self.up = nn.Parameter(torch.zeros(layer.out_features, rank))
        self.layer.requires_grad_(False)

    def forward(self, x):
        change = (x @ self.down.T) @ self.up.T  # 128 numbers -> rank -> 256 numbers
        return self.layer(x) + change * 2


def right_class(x, task):
    """A task is a table with one column for each class. The highest score is the right class."""
    return (x @ task).argmax(1)


def train(model, x, y, weights, learning_rate):
    optimizer = torch.optim.AdamW(weights, lr=learning_rate)
    for _ in range(STEPS):
        rows = torch.randint(0, len(x), (256,))
        loss = F.cross_entropy(model(x[rows]), y[rows])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


def share_right(model, x, y):
    return (model(x).argmax(1) == y).float().mean().item()


def print_result(name, numbers, share):
    print(f"{name:<24}{numbers:>10,}{share:>12.0%}")


torch.manual_seed(0)
base = nn.Sequential(nn.Linear(INPUTS, 256), nn.ReLU(), nn.Linear(256, CLASSES))
x_train = torch.randn(20_000, INPUTS)
task_a = torch.randn(INPUTS, CLASSES)
x_test = torch.randn(4_000, INPUTS)  # never used for training

# 1. Learn task A
train(base, x_train, right_class(x_train, task_a), base.parameters(), learning_rate=1e-3)
print(f"Task A: {share_right(base, x_test, right_class(x_test, task_a)):.0%} right\n")

# 2. Change the task. (128 x 2) times (2 x 10) gives a full table, but with only 2 directions in it.
task_b = task_a + torch.randn(INPUTS, 2) @ torch.randn(2, CLASSES) * 0.8
y_train, y_test = right_class(x_train, task_b), right_class(x_test, task_b)

# 3. Adapt to task B
print(f"{'Task B':<24}{'Trained':>10}{'Right':>12}")
print_result("No training", 0, share_right(base, x_test, y_test))

full = copy.deepcopy(base)
train(full, x_train, y_train, full.parameters(), learning_rate=1e-3)
full_result = share_right(full, x_test, y_test)

for rank in (1, 2, 4, 8, 16, 32):
    torch.manual_seed(1)
    model = copy.deepcopy(base)
    model[0], model[2] = LoRA(model[0], rank), LoRA(model[2], rank)
    weights = [w for w in model.parameters() if w.requires_grad]
    train(model, x_train, y_train, weights, learning_rate=3e-3)
    print_result(
        f"LoRA, rank {rank}", sum(w.numel() for w in weights), share_right(model, x_test, y_test)
    )

print_result("All weights", sum(w.numel() for w in base.parameters()), full_result)

# How simple is the change that the FULL training made? Split it into directions, largest first.
# Example: 71% at 2 means that the two largest directions carry 71% of the whole change.
change = (full[0].weight - base[0].weight).detach()
strength = torch.linalg.svdvals(change) ** 2
carried = strength.cumsum(0) / strength.sum()
print("\nShare of the full change that the largest directions carry")
for count in (1, 2, 4, 8, 16, 32, 64):
    print(f"   {count:>2} direction(s): {carried[count - 1].item():.0%}")
