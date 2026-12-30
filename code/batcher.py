import asyncio, time

class Batcher:
    def __init__(self, run_batch, max_batch=100, max_queue=400):
        self.run_batch, self.max_batch = run_batch, max_batch
        self.q = asyncio.Queue(max_queue)

    async def submit(self, x, timeout):
        fut = asyncio.get_running_loop().create_future()
        try: self.q.put_nowait((time.monotonic() + timeout, x, fut))
        except asyncio.QueueFull: raise RuntimeError("429 queue full")   # fail fast
        return await asyncio.wait_for(fut, timeout)

    async def loop(self):
        while True:
            batch = [await self.q.get()]              # sleep until there is work
            while len(batch) < self.max_batch and not self.q.empty():
                batch.append(self.q.get_nowait())     # take what is waiting, never wait for more
            now = time.monotonic()
            batch = [b for b in batch if b[0] > now and not b[2].done()]   # user gone
            if not batch: continue
            try:
                outs = await self.run_batch([x for _, x, _ in batch])
                for (_, _, f), o in zip(batch, outs):
                    if not f.done(): f.set_result(o)
            except Exception as e:
                await self.isolate(batch, e)

    async def isolate(self, batch, err):
        """One bad input must not fail 99 good ones: split in half and try again."""
        if len(batch) == 1:
            if not batch[0][2].done(): batch[0][2].set_exception(err)
            return
        for half in (batch[:len(batch)//2], batch[len(batch)//2:]):
            try:
                outs = await self.run_batch([x for _, x, _ in half])
                for (_, _, f), o in zip(half, outs):
                    if not f.done(): f.set_result(o)
            except Exception as e: await self.isolate(half, e)

calls = []
async def gpu(xs):
    calls.append(len(xs)); await asyncio.sleep(0.01)
    if "bad" in xs: raise ValueError("bad input")
    return [x.upper() for x in xs]

async def main():
    b = Batcher(gpu); t = asyncio.create_task(b.loop())
    out = await asyncio.gather(*[b.submit("bad" if i == 5 else f"r{i}", 2) for i in range(16)],
                               return_exceptions=True)
    print("answers:", out[:7]); print("GPU batches run:", calls); t.cancel()
asyncio.run(main())
