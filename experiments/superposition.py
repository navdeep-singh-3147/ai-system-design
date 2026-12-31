"""Can a model store 20 things in only 5 numbers?

Page:      Looking inside a model
Run:       python3 superposition.py    (about 20 seconds)

The model packs 20 numbers into 5, and must then give all 20 back.

    Example: "things" are facts such as "the text is about Mumbai" or "this is an error message".
    Each one is present (a number between 0 and 1) or not (0).

The only setting that changes is how OFTEN each thing is present.

What to look for: if everything is always present, the model keeps 5 things and throws away 15.
If things are rare, it stores nearly all 20, mixed over the same 5 places. Two rare things almost
never meet, so the mix does little harm.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

THINGS = 20
PLACES = 5


def things_stored(chance_present):
    """Train the small model. Return how many of the 20 things it stores."""
    torch.manual_seed(0)
    directions = nn.Parameter(torch.randn(PLACES, THINGS) * 0.1)  # one column for each thing
    bias = nn.Parameter(torch.zeros(THINGS))
    optimizer = torch.optim.Adam([directions, bias], lr=3e-3)

    # Thing 0 is the most important one, thing 19 the least: 1.00, 0.95, 0.90, ... 0.38
    importance = 0.95 ** torch.arange(THINGS)

    for _ in range(6000):
        # Example of one row with chance 10%: 0  0  0.71  0  0  0  0  0.24  0 ...
        size = torch.rand(1024, THINGS)
        present = torch.rand(1024, THINGS) < chance_present
        things = size * present

        packed = things @ directions.T  # 20 numbers become 5
        unpacked = F.relu(packed @ directions + bias)  # 5 numbers become 20 again
        loss = (importance * (things - unpacked) ** 2).sum(1).mean()

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    # A long column means "this thing has a place". A column near 0 means "thrown away".
    return (directions.norm(dim=0) > 0.7).sum().item()


print(f"{THINGS} things, {PLACES} places")
print("Each thing is present in    Stored")
for chance in (1.0, 0.3, 0.1, 0.03, 0.01):
    print(f"{chance:>14.0%}{things_stored(chance):>16} of {THINGS}")
