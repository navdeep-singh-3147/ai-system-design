"""Why do image models draw in many small steps, and not in one?

Page:      Image generation
Run:       python3 draw_from_noise.py    (about 20 seconds)

The smallest possible "picture" is one number. The real data has only two kinds:
near -2 and near +2, each in half of the cases.

    Example: -2 means "the dog looks left", +2 means "the dog looks right".
    A 0 would be a grey spot in the middle. It never appears in the real data.

Two models learn to make such numbers from noise:
    direct   noise -> number, in one step
    flow     learns in which direction to move, and is then used for 1, 2, 4 ... steps

What to look for: "direct" always answers about 0, the average of both. The flow with a few steps
reaches -2 or +2, and it chooses both sides equally often.
"""

import torch
import torch.nn as nn

torch.manual_seed(0)


def real_numbers(count):
    """Half near -2, half near +2. Example: -2.04, 1.91, 2.13, -1.88"""
    side = torch.randint(0, 2, (count, 1)) * 4 - 2.0  # -2 or +2
    return side + torch.randn(count, 1) * 0.15


def improve(optimizer, loss):
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()


# --- Model 1: direct, in one step ----------------------------------------------------------------
# For the same noise, the right answer is sometimes -2 and sometimes +2. The guess with the
# smallest average error is 0. So the model does exactly what we asked for, and it is useless.

direct = nn.Sequential(nn.Linear(1, 64), nn.SiLU(), nn.Linear(64, 1))
optimizer = torch.optim.Adam(direct.parameters(), lr=1e-3)
for _ in range(3000):
    noise = torch.randn(512, 1)
    improve(optimizer, ((direct(noise) - real_numbers(512)) ** 2).mean())

drawn = direct(torch.randn(5000, 1))
print(f"Direct, one step: average {drawn.mean():.2f}, spread {drawn.std():.2f}")


# --- Model 2: flow, in small steps ---------------------------------------------------------------
# Take a noise value and a real one, and a point on the straight line between them.
#   Example: noise 0.4, real 2.0, time 0.25  ->  point = 0.75 x 0.4 + 0.25 x 2.0 = 0.8
#   The model sees the point (0.8) and the time (0.25). It must say the direction: 2.0 - 0.4 = 1.6

flow = nn.Sequential(
    nn.Linear(2, 128), nn.SiLU(), nn.Linear(128, 128), nn.SiLU(), nn.Linear(128, 1)
)
optimizer = torch.optim.Adam(flow.parameters(), lr=1e-3)
for _ in range(8000):
    noise, real, time = torch.randn(1024, 1), real_numbers(1024), torch.rand(1024, 1)
    point = (1 - time) * noise + time * real
    direction = flow(torch.cat([point, time], dim=1))
    improve(optimizer, ((direction - (real - noise)) ** 2).mean())


@torch.no_grad()
def draw(start, steps):
    """Walk from noise to a number. Return all points of the way, the start included."""
    way = [start]
    for step in range(steps):
        now = way[-1]
        time = torch.full_like(now, step / steps)
        way.append(now + flow(torch.cat([now, time], dim=1)) / steps)
    return way


print("\nFlow       near a real value     on the left side")
for steps in (1, 2, 4, 8, 20, 50):
    result = draw(torch.randn(20_000, 1), steps)[-1]
    near_real = ((result.abs() - 2).abs() < 0.5).float().mean().item()
    left = (result < 0).float().mean().item()
    print(f"{steps:>2} steps{near_real:>17.0%}{left:>22.0%}")

# Follow two starting points. The first steps do almost nothing, then each one chooses a side.
print("\nTwo starting points and their way in 10 steps")
way = draw(torch.tensor([[0.3], [-0.8]]), steps=10)
for row in (0, 1):
    print("  ".join(f"{point[row].item():5.2f}" for point in way))
