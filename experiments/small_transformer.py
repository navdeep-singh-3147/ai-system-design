"""A very small transformer and one simple task, shared by two experiments.

This file prints nothing. It is used by:
    position_methods.py       compares three ways to give the model positions
    longer_than_training.py   what happens with texts longer than in training

The task: a random sequence comes twice, and the model must continue the second copy.

    Example with 8 tokens:   5 9 2 7 | 5 9 2 7
    The first half is random, so nobody can predict it.
    The second half is easy, if the model looks back: "What came after the 5 last time? A 9."

So only the second half is scored. Guessing is right in 1 of 32 cases, about 3%.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

VOCABULARY = 32  # the tokens are the numbers 0 to 31


def rotate(x, positions, base=10_000):
    """Rotary positions (RoPE): turn each pair of numbers by an angle that depends on the position.

    Each pair is like the hand of a clock. The first pair turns fast, the last one very slowly.

    Example: the first pair turns by 1 radian for each position.
        position 0: (1, 0) stays (1, 0)
        position 1: (1, 0) becomes (cos 1, sin 1) = (0.54, 0.84)
    """
    size = x.shape[-1]
    speed = 1 / base ** (torch.arange(0, size, 2) / size)  # one speed for each pair
    angle = positions[:, None] * speed  # shape: (positions, pairs)
    cos, sin = angle.cos(), angle.sin()

    first, second = x[..., ::2], x[..., 1::2]  # the two numbers of each pair
    turned = torch.stack((first * cos - second * sin, first * sin + second * cos), dim=-1)
    return turned.flatten(-2)


class Block(nn.Module):
    """One transformer block: attention, then a small network. Both are added to the input."""

    def __init__(self, width, heads, position_method):
        super().__init__()
        self.heads = heads
        self.position_method = position_method
        self.norm_attention = nn.LayerNorm(width)
        self.norm_network = nn.LayerNorm(width)
        self.query_key_value = nn.Linear(width, 3 * width)
        self.output = nn.Linear(width, width)
        self.network = nn.Sequential(
            nn.Linear(width, 4 * width), nn.GELU(), nn.Linear(4 * width, width)
        )

    def forward(self, x, positions):
        batch, length, width = x.shape

        # Make query, key and value, and split them over the heads.
        # Shape of each one: (batch, heads, length, width / heads)
        qkv = self.query_key_value(self.norm_attention(x))
        qkv = qkv.view(batch, length, 3, self.heads, width // self.heads)
        query, key, value = qkv.permute(2, 0, 3, 1, 4)

        # RoPE turns only query and key. The value carries the content and is not turned.
        if self.position_method == "rope":
            query, key = rotate(query, positions), rotate(key, positions)

        # is_causal=True: a token may only look back, never forward.
        attended = F.scaled_dot_product_attention(query, key, value, is_causal=True)
        attended = attended.transpose(1, 2).reshape(batch, length, width)

        x = x + self.output(attended)
        return x + self.network(self.norm_network(x))


class SmallTransformer(nn.Module):
    """position_method is "none", "table" (one learned vector for each position) or "rope"."""

    def __init__(self, position_method, width=96, heads=4, blocks=3):
        super().__init__()
        self.position_method = position_method
        self.token_table = nn.Embedding(VOCABULARY, width)
        # Always created, but only used with "table". So all three models start with equal weights.
        self.position_table = nn.Embedding(1024, width)
        self.blocks = nn.ModuleList([Block(width, heads, position_method) for _ in range(blocks)])
        self.norm = nn.LayerNorm(width)
        self.to_scores = nn.Linear(width, VOCABULARY)

    def forward(self, tokens, clock_speed=1.0):
        """clock_speed=0.25 turns all RoPE clocks four times slower: position 100 looks like 25."""
        length = tokens.shape[1]
        positions = torch.arange(length) * clock_speed

        x = self.token_table(tokens)
        if self.position_method == "table":
            x = x + self.position_table(torch.arange(length))
        for block in self.blocks:
            x = block(x, positions)
        return self.to_scores(self.norm(x))


def make_batch(length, rows=64):
    """Random sequences that come twice. Example with length 6: [4, 1, 9, 4, 1, 9]"""
    half = torch.randint(0, VOCABULARY, (rows, length // 2))
    return torch.cat((half, half), dim=1)


def random_even_length(shortest, longest):
    """The length must be even, because it has two equal halves. Example: 37 becomes 36."""
    return int(torch.randint(shortest, longest + 1, (1,))) // 2 * 2


def training_step(model, optimizer, length, rows=64, clock_speed=1.0):
    """One step: predict the next token, score only the second half, change the weights."""
    tokens = make_batch(length, rows)
    half = length // 2

    # Input: all tokens but the last. Right answer: the same tokens, moved by one place.
    scores = model(tokens[:, :-1], clock_speed)[:, half:]
    right_answers = tokens[:, half + 1 :]
    loss = F.cross_entropy(scores.flatten(0, 1), right_answers.flatten())

    optimizer.zero_grad()
    loss.backward()
    nn.utils.clip_grad_norm_(model.parameters(), 1.0)  # one bad batch must not break the model
    optimizer.step()
    return loss.item()


@torch.no_grad()
def share_right(model, length, clock_speed=1.0):
    """Share of right tokens in the second half, on 32 new sequences. 1.0 is perfect."""
    tokens = make_batch(length, rows=32)
    half = length // 2
    guesses = model(tokens[:, :-1], clock_speed).argmax(-1)
    return (guesses[:, half:] == tokens[:, half + 1 :]).float().mean().item()


def print_row(name, model, lengths, clock_speed=1.0):
    """Print one line of the result table."""
    cells = [f"{share_right(model, length, clock_speed):>6.0%}" for length in lengths]
    print(f"{name:<28}" + "".join(cells), flush=True)
