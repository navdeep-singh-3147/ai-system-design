"""Three steps of the Adam optimizer by hand, and why small updates disappear in 16 bits.

Page:      How a network learns
Run:       python3 adam_and_rounding.py    (a few seconds)
"""

import torch

# --- 1. Three steps of Adam ----------------------------------------------------------------------
#
# A model with one weight: answer = weight x 3. The right answer is 12, so the weight must become 4.
# We start with 2.
#
#   Step 1 by hand:   answer = 2 x 3 = 6,  error = 6 - 12 = -6
#                     gradient of the squared error = 2 x (-6) x 3 = -36
#                     Adam moves by about the learning rate (0.1), and NOT by 0.1 x 36 = 3.6
#
# What to look for: the last column is always 0.1. With Adam, the learning rate is nearly the size
# of the step, no matter how large the gradient is.

LEARNING_RATE = 0.1
KEEP_DIRECTION = 0.9  # called beta1
KEEP_SIZE = 0.999  # called beta2

weight = 2.0
direction = 0.0  # average of the gradients (called m)
size = 0.0  # average of the squared gradients (called v)

print("1. Adam")
print(f"{'step':>5}{'weight':>9}{'gradient':>10}{'direction':>11}{'root of size':>14}{'change':>9}")
for step in range(1, 4):
    gradient = 2 * (weight * 3 - 12) * 3
    direction = KEEP_DIRECTION * direction + (1 - KEEP_DIRECTION) * gradient
    size = KEEP_SIZE * size + (1 - KEEP_SIZE) * gradient**2

    # Both averages begin with 0, so they are too small at first. This corrects it.
    # Example, step 1: direction = -3.6, and -3.6 / (1 - 0.9) = -36, the real gradient.
    direction_corrected = direction / (1 - KEEP_DIRECTION**step)
    root_of_size = (size / (1 - KEEP_SIZE**step)) ** 0.5

    change = -LEARNING_RATE * direction_corrected / (root_of_size + 1e-8)
    print(
        f"{step:>5}{weight:>9.3f}{gradient:>10.1f}"
        f"{direction_corrected:>11.1f}{root_of_size:>14.1f}{change:>+9.3f}"
    )
    weight += change


# --- 2. Updates that disappear -------------------------------------------------------------------
#
# bf16 is a number format with 16 bits. It has only 2 to 3 exact digits. After 1.0, the next number
# that it knows is 1.0078. Everything between them is rounded.
#
#   Example: 1.0 + 0.0001 = 1.0001 -> rounded to 1.0. The update is lost.

one = torch.tensor(1.0, dtype=torch.bfloat16)

print("\n2. Add a small number to 1.0 in bf16")
for update in (0.0001, 0.001, 0.003, 0.005):
    result = (one + torch.tensor(update, dtype=torch.bfloat16)).item()
    print(f"   1.0 + {update:<7} = {result:<10} {'lost' if result == 1.0 else 'changed'}")

# This is why training keeps a copy of the weights in 32 bits.
in_16_bits, in_32_bits = torch.tensor(1.0, dtype=torch.bfloat16), torch.tensor(1.0)
for _ in range(1000):
    in_16_bits = in_16_bits + 0.0001
    in_32_bits = in_32_bits + 0.0001

print("\n   Add 0.0001 one thousand times. The right result is 1.1")
print(f"   16 bits: {in_16_bits.item():.4f}")
print(f"   32 bits: {in_32_bits.item():.4f}")
