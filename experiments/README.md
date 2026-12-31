# Experiments

Small programs behind the measured numbers on the site. All of them run on a normal computer, without a GPU.

```bash
pip install -r requirements.txt
python3 superposition.py          # any of the Python programs

npm install                       # only for tokenizers.js
node tokenizers.js
```

Start with `lock_time.py` or `rate_limit_windows.py`. They are short and need no extra packages.

| Program | Question | Page | Time |
|---|---|---|---|
| `tokenizers.js` | How are words, numbers and languages cut? | Tokenizers | 1 s |
| `transformer_signal_and_cost.py` | Why do blocks add their input? Which part costs the most? How do the RoPE clocks turn? | The transformer, step by step | 2 s |
| `position_methods.py` | What happens after the longest text of the training? | Positions and long context | 5 min |
| `longer_than_training.py` | How much more training repairs it? | Positions and long context | 3 min |
| `adam_and_rounding.py` | What does Adam do in three steps? Why do small updates disappear? | How a network learns | 3 s |
| `lora_rank.py` | How large must a LoRA be? | LoRA and other small additions | 20 s |
| `preference_and_voting.py` | Which pairs and tasks teach something? When does voting help? | RLHF, DPO and GRPO; Reasoning models | 1 s |
| `hard_negatives.py` | Larger batch or harder examples? | Training embedding models | 35 s |
| `vector_index_and_filters.py` | How many candidates, how many bits, and where does the filter go? | Embeddings and vector search | 15 s |
| `tabular_traps.py` | Five classic mistakes with tables | Machine learning basics | 1 min |
| `superposition.py` | Can a model store 20 things in 5 numbers? | Looking inside a model | 30 s |
| `draw_from_noise.py` | Why do image models draw in many steps? | Image generation | 20 s |
| `rate_limit_windows.py` | Fixed minutes or a bucket? | Rate limits and many customers | 1 s |
| `lock_time.py` | How long should a worker own a job? | Saving state and recovery | 1 s |

`small_transformer.py` prints nothing. It is the model that the two position programs share.

## How each file is built

1. **The text at the top:** the question, an example, how to run it, and what to look for in the result.
2. **Comments before each part:** what it does, with a small example that you can follow by hand.
3. **The output:** a table with the same numbers as on the page.

The random start is fixed, so you get the same results each time. Another version of a library can change the last digit, and the times depend on your computer.
