"""A model learned with 64 tokens. How do you get it to work with 256?

Page:      Positions and long context
Question:  Does it help to turn the RoPE clocks slower? How much new training is needed?
Run:       python3 longer_than_training.py    (about 3 minutes on 2 processor cores)

Three steps:
    1. Train with 16 to 64 tokens, then test up to 256.
    2. Turn all clocks four times slower, without new training.
       Example: position 256 now has the angle that position 64 had before.
       So no angle is larger than before. But neighbors are closer together:
       1 step is now only 0.25.
    3. Train a little more, with up to 256 tokens. Once with normal clocks, once with slow ones.

What to look for: step 1 falls off a cliff after 64. Step 2 makes everything worse. In step 3,
60 more steps (6% of the first training) repair almost everything.
"""

import copy

import torch

from small_transformer import SmallTransformer, print_row, random_even_length, training_step

FIRST_LENGTHS = (32, 64, 96, 128, 256)
LATER_LENGTHS = (32, 64, 128, 256)


def train(model, optimizer, steps, longest, clock_speed=1.0):
    rows = 64 if longest <= 64 else 24  # long texts need more time, so take fewer of them
    for _ in range(steps):
        length = random_even_length(16, longest)
        training_step(model, optimizer, length, rows, clock_speed)


def print_header(title, lengths):
    print(f"\n{title}")
    print(f"{'':<28}" + "".join(f"{length:>6}" for length in lengths))


torch.set_num_threads(8)
torch.manual_seed(1)

# Step 1: the first training, with short texts only
model = SmallTransformer("rope")
optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3)
train(model, optimizer, steps=1000, longest=64)

print_header("Trained with up to 64 tokens", FIRST_LENGTHS)
print_row("normal clocks", model, FIRST_LENGTHS)

# Step 2: only turn the clocks slower
print_row("four times slower clocks", model, FIRST_LENGTHS, clock_speed=0.25)

# Step 3: a little more training. Both ways begin with the same weights from step 1.
weights_after_step_1 = copy.deepcopy(model.state_dict())
for name, clock_speed in (("normal clocks", 1.0), ("slower clocks", 0.25)):
    model.load_state_dict(weights_after_step_1)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    print_header(f"More training with up to 256 tokens, {name}", LATER_LENGTHS)
    for extra_steps in (60, 120, 180):
        train(model, optimizer, steps=60, longest=256, clock_speed=clock_speed)
        print_row(f"after {extra_steps} extra steps", model, LATER_LENGTHS, clock_speed)
