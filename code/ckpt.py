import math
# Llama 3 405B: 419 unexpected stops in 54 days on 16,384 GPUs
per_gpu_day = 419 / 54 / 16384
for gpus in (8, 256, 1024, 4096, 16384):
    hours = 24 / (per_gpu_day * gpus)              # mean time between failures of the whole job
    save  = 60                                     # seconds to write one checkpoint (assumed)
    every = math.sqrt(2 * save * hours * 3600)     # Young's formula
    lost  = save / every + every / 2 / (hours * 3600)
    print(f"{gpus:6} GPUs   fails every {hours:8,.1f} h   save every {every/60:5.0f} min   {lost:.1%} of time lost")
