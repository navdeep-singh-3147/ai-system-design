"""Three ways to tell a model the position of a token, and what each does with longer texts.

Page:      Positions and long context
Question:  All three models are trained with 16 to 64 tokens. What happens with 128 or 512?
Run:       python3 position_methods.py        (about 5 minutes on 2 processor cores)

The three ways:
    none    no position at all
    table   one learned vector for each position (row 0, row 1, row 2 ...)
    rope    query and key are turned, and the angle depends on the position

What to look for: up to 64 tokens, "rope" is the best. After 64, ALL of them fall, and no error
message appears. For "table", the rows after 64 were never trained, so they are still random.
For "rope", the slow clocks reach angles that the model has never seen.
"""

import torch

from small_transformer import SmallTransformer, print_row, random_even_length, training_step

LENGTHS = (32, 64, 128, 256, 512)
TRAINING_STEPS = 700

torch.set_num_threads(8)

print("Right tokens, by length of the text (trained with 16 to 64)")
print(f"{'':<28}" + "".join(f"{length:>6}" for length in LENGTHS))

for method in ("none", "table", "rope"):
    torch.manual_seed(1)  # the same start and the same data for each method
    model = SmallTransformer(method)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3)
    for _ in range(TRAINING_STEPS):
        training_step(model, optimizer, random_even_length(16, 64))
    print_row(method, model, LENGTHS)
