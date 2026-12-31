"""Three small calculations about the inside of a transformer.

Pages:     The transformer, step by step; Positions and long context
Run:       python3 transformer_signal_and_cost.py    (a few seconds)

    1. Why do blocks ADD their result to the input (residual connection)?
    2. Which part of a block costs the most, for short and for long texts?
    3. How fast do the clocks of RoPE turn, and what do two positions look like to each other?
"""

import math

import torch
import torch.nn as nn

# --- 1. Learning signal at the first block -------------------------------------------------------
#
# Learning goes backwards: from the error at the end to the first block. Each block multiplies
# the signal. Example: if each block keeps 10%, then after 12 blocks 0.1^12 is left: nothing.
# With adding (y = x + block(x)), there is always a direct way back, and the signal survives.


def signal_at_first_block(blocks, add_input, normalize, width=64):
    """Build a network with random weights. Return the size of the gradient at its first block."""
    torch.manual_seed(0)  # the same random start for each variant
    layers = nn.ModuleList(
        [
            nn.Sequential(nn.Linear(width, 4 * width), nn.GELU(), nn.Linear(4 * width, width))
            for _ in range(blocks)
        ]
    )
    norms = [nn.LayerNorm(width) if normalize else nn.Identity() for _ in range(blocks)]

    x = torch.randn(64, width)
    for layer, norm in zip(layers, norms):
        change = layer(norm(x))
        x = x + change if add_input else change

    (x**2).mean().backward()  # any simple error is enough, we only want to see the signal
    return layers[0][0].weight.grad.norm().item()


print("1. Learning signal at the first block (near 0 = this block learns nothing)")
print(f"{'blocks':>8}{'without adding':>18}{'with adding':>14}{'adding + norm':>16}")
for blocks in (4, 12, 30):
    plain = signal_at_first_block(blocks, add_input=False, normalize=False)
    adding = signal_at_first_block(blocks, add_input=True, normalize=False)
    both = signal_at_first_block(blocks, add_input=True, normalize=True)
    print(f"{blocks:>8}{plain:>18.1e}{adding:>14.2f}{both:>16.2f}")


# --- 2. Cost of one block, by length of the text -------------------------------------------------
#
# Comparing all tokens with all tokens grows with length x length. The rest grows with length.
# Example: twice the text = 4 times the comparing, but only 2 times the rest.
# The sizes are those of Llama 3.1 8B.

WIDTH = 4096
INNER_WIDTH = 14336  # inside the feed-forward network
KEY_VALUE_WIDTH = WIDTH // 4  # keys and values are shared by 4 heads, so they are smaller

print("\n2. Calculations in one block")
print(
    f"{'tokens':>8}{'comparing':>14}{'tables q,k,v,o':>18}{'feed-forward':>16}{'share of it':>14}"
)
for tokens in (1_000, 4_000, 16_000, 64_000, 128_000):
    # Two times: compare query with key, then collect the values. Half of it is hidden by the mask.
    comparing = 2 * tokens**2 * 2 * WIDTH / 2
    # Four tables: query and output are full size, key and value are smaller.
    tables = 2 * tokens * (2 * WIDTH * WIDTH + 2 * WIDTH * KEY_VALUE_WIDTH)
    # Three tables in the feed-forward network (SwiGLU).
    feed_forward = 2 * tokens * 3 * WIDTH * INNER_WIDTH
    share = comparing / (comparing + tables + feed_forward)
    print(f"{tokens:>8}{comparing:>14.1e}{tables:>18.1e}{feed_forward:>16.1e}{share:>14.0%}")


# --- 3. The clocks of RoPE -----------------------------------------------------------------------
#
# A vector with 128 numbers has 64 pairs, so 64 clocks. The first one makes a full turn in about
# 6 tokens, the last one in about 54,000. It is like the hands for seconds, minutes and hours.

SIZE = 128
speed = 1 / 10_000 ** (torch.arange(0, SIZE, 2) / SIZE)

print("\n3. Tokens for one full turn")
for clock in (0, 8, 16, 32, 48, 63):
    print(f"   clock {clock:>2}: {2 * math.pi / speed[clock].item():>8,.0f}")

print("\n   How similar do two positions look? (1 = the same)")
for distance in (0, 1, 2, 5, 20, 100, 1_000, 8_000, 32_000):
    similarity = torch.cos(distance * speed).mean().item()
    print(f"   {distance:>6} tokens apart: {similarity:>6.2f}")
