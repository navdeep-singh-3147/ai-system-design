# One replica: a 70B model in FP8 on 4 x H100. Hardware figures are datasheet values.
WEIGHTS_GB = 70
KV_BYTES   = 2 * 80 * 8 * 128 * 2          # K and V, layers, KV heads, head size, bytes
READ_GBPS  = 4 * 3350 * 0.6                # memory bandwidth we really get (60% assumed)
PREFILL    = 4 * 1979e12 * 0.4 / (2 * 70e9)  # tokens/s at 40% of peak compute (assumed)
KV_ROOM_GB = 4 * 80 * 0.9 - WEIGHTS_GB - 10

def step_ms(streams, ctx):                 # one decode step reads weights + every KV cache
    return (WEIGHTS_GB + streams * ctx * KV_BYTES / 1e9) / READ_GBPS * 1000 + 3

rps, tok_in, tok_out, cached = 1000, 2000, 300, 0.40
streams, ctx = 96, tok_in + tok_out / 2

step    = step_ms(streams, ctx)
decode  = streams * 1000 / step            # tokens/s from one replica
need_p  = rps * tok_in * (1 - cached) / PREFILL
need_d  = rps * tok_out / decode
total   = (need_p + need_d) / 0.70

print(f"KV per token          {KV_BYTES/1e6:.3f} MB")
print(f"KV room per replica   {KV_ROOM_GB:.0f} GB, used {streams*ctx*KV_BYTES/1e9:.0f} GB")
print(f"Decode step           {step:.1f} ms -> {decode:,.0f} tokens/s per replica")
print(f"Prefill speed         {PREFILL:,.0f} tokens/s per replica")
print(f"Prefill needs         {need_p:.0f} replicas")
print(f"Decode needs          {need_d:.0f} replicas")
print(f"At 70% utilization    {total:.0f} replicas = {total*4:.0f} GPUs")
usd = total * 4 * 2.50
mtok = rps * (tok_in + tok_out) * 3600 / 1e6
print(f"Cost at $2.50/GPU-h   ${usd:,.0f}/h = ${usd/mtok:.2f} per million tokens at peak")
