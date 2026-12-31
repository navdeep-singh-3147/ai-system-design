group: Concepts: serving
title: KV cache and batching
lead: How one machine can serve almost a hundred people at the same time, and what happens when it runs out of space.
meta: 1 simulator
---
<!--use-->

**Used in case [1](#case-inference).** This case has a short version of what you need, so this page is optional for it.

<!--/use-->

## The question behind this page
Imagine one user has a whole machine with four GPUs. The answer comes fast, about 85 tokens per second. But the machine costs $10 an hour, for one person. Nobody can pay for that. So many users must share the same machine. This page explains how that works, and where it stops working.

@html
<div id="lvUI"></div>
@end

## Why sharing is almost free {must}
To write the next word, the GPU must read the whole model from its memory. The good news is that it does this only **once per step**, for everybody together. With one user or with fifty, the model is read once. Each extra user adds only a small amount: their own KV cache, which holds the notes about their text.

```text file="Example: one decode step, 2,000 tokens held per user"
Users    Weights    KV read    Step time    Each user gets    Replica total
1        70 GB      0.7 GB     11.8 ms      85 tokens/s          85 tokens/s
32       70 GB       21 GB     14.3 ms      70 tokens/s       2,235 tokens/s
96       70 GB       63 GB     19.5 ms      51 tokens/s       4,915 tokens/s
```
Compare the first and the last row. With 96 users, each person gets their words 40% slower. But the machine produces 58 times more words in total. That is a very good deal.

@html
<div class="w"><header>Batch size simulator<small>70B model, 8-bit weights, 4 × H100</small></header><div class="wb" id="batchSim"></div></div>
@end

## Static and continuous batching {must}
The simple way is called **static batching**. You collect 16 requests, start them together, and wait until all 16 are finished. The problem: some answers are short and some are long. If one answer has 400 tokens, the other 15 places stay empty until it is done.

**Continuous batching** is better. After *every* word, the system looks again. Is somebody finished? Then the place is free, and the next person in the queue takes it immediately.

@flow The loop that runs before every decode step. Click a box.
col: a|Step ends|one token each|b|Every active stream has one new token. This happens about 50 times a second.
col: b|Remove finished|free their KV|t|End token, length limit, or the user disconnected. Their memory is free immediately.
col: c|Admit waiting|if memory allows|a|Take the next request from the queue only if its prompt fits in free KV memory, with some reserve for growth.
col: d|Run a mixed step|decode + a prefill chunk|r|All active streams decode one token. Any spare time in the step is used to read part of a new prompt.
edge: a>b, b>c, c>d, d>a_:repeat
@end

A simulation with 400 requests and 16 slots, where answers are 20 to 400 tokens long:

| Method | Steps needed | Slots doing useful work |
|---|---|---|
| Static | 10,000 | 32% |
| Continuous | 3,420 | 93% |

In this example continuous batching finishes the same work in a third of the steps. The gain grows when answer lengths vary more.

### Follow four users through the batch
A tiny replica with 3 slots. Each cell is one decode step, about 20 ms.

```text file="Continuous batching, step by step"
Step        1    2    3    4    5    6    7    8
Slot 1    Asha Asha Asha Dev  Dev  Dev  Dev  Dev   Asha: 3 tokens. Then Dev
Slot 2    Ravi Ravi Ravi Ravi Ravi Ravi Ravi Ravi   a long recipe
Slot 3    Tara Tara   .    .    .                  2 tokens, then empty

Dev arrives in step 3.
Continuous batching: Dev starts at step 4, less than 20 ms after he arrives.
Static batching: Dev starts at step 9, after Ravi's recipe. With a real recipe that is 10 seconds.
```

Between two steps the engine has only a few milliseconds to do all of this:

@steps
1. Read the chosen token of each stream. If it is the end token, mark the stream as finished.
2. Send the tokens to the stream buffer. Never wait for a client here.
3. Free the pages of finished and cancelled streams.
4. Look at the waiting line: does the next request fit in the free pages, with the reserve?
5. If yes, give it pages and plan its first prompt chunk.
6. Start the next step.
@end

If step 4 is slow, all 96 streams wait. That is why routing, fairness and limits belong in front of the engine, and only this small decision belongs inside.

@live The interviewer pushes on batching
I: You say a request joins within 20 ms. But it has not been read yet. How can it join a decode step?
Y: It does not decode yet. It joins as a prefill chunk. The step then does two things: one token for each active stream, and up to 512 prompt tokens for the new one. After its last chunk it produces its first token and becomes an ordinary stream.
I: Then the step takes longer. Who pays?
Y: Everyone who is active. About 20 ms becomes 43 while a chunk is read. That is inside our 50 ms target, and the target is what sets the chunk size.
I: What if ten long prompts arrive together?
Y: They share the chunk budget, 512 tokens per step in total, not each. Active users are protected, and the ten newcomers wait longer. If that happens often, we have too little prefill capacity, and no chunk size will fix it.
N: Each answer says who benefits and who pays. The last one also says when the trick stops working.
@end

### How many users are too many?
There are two limits. Work out both, and the smaller one wins.

```text file="Our replica, 2,150 tokens per user, target 50 ms per token"
Limit 1: memory
  208 GB / 0.705 GB per user                                   = 295 users

Limit 2: speed, while long prompts are being read
  50 ms - 23 ms for one prompt chunk - 3 ms overhead           = 24 ms for reading memory
  24 ms x 8 GB per ms = 193 GB, minus 70 GB of weights         = 123 GB of KV cache
  123 GB / 0.705 GB per user                                   = 174 users
```
So the speed limit comes first: about 170 users. We planned with 96, because real chats have different lengths and the GPUs never reach the paper values. Do this calculation in the interview, and then say: "I would start at 96 and raise it step by step, as long as the time per token stays below 50 ms."

@live The interviewer pushes on the batch size
I: You have room for 295 users in memory, and you use 96. That is a waste.
Y: Memory is only one of two limits. With 174 users, each step takes 50 ms when a prompt is read at the same time. With 295 users we would miss our target.
I: And if the customer does not care about speed? A batch job, for example.
Y: Then only the memory limit is left. I would fill it almost completely, with a small reserve. Nobody is waiting, so 80 ms per token is fine, and we get more tokens for the same money.
I: Can both run on the same replica?
Y: Yes. The engine takes live users first and fills the free places with batch work. But I would stop the batch work as soon as the time per token comes close to 50 ms.
N: The same machine has different limits for different customers. The candidate asked "who is waiting?" before choosing a number.
@end

## Long prompts stop everyone {must}
Now a new user sends a very long prompt, 16,000 tokens. The GPU needs about 0.7 seconds to read it. If it reads everything in one go, it cannot do anything else in that time. So the other 96 users see their text stop.

The solution is to cut the long prompt into small pieces, for example 512 tokens each. In every step the GPU reads one piece, *and* writes one word for everybody else. This is called **chunked prefill**. (Prefill means reading the prompt.)

```text file="Example: a 16,000-token prompt arrives while 96 users are reading"
All at once     every stream freezes for 707 ms, then continues
Chunks of 512   32 steps, each about 23 ms longer: 20 ms becomes 43 ms per token
                nobody sees a freeze, and the new user waits about 1.4 s for a first token
```
You choose the size of the pieces. Small pieces are good for the people who are already reading their answers. Large pieces are good for the new user, who gets the first word sooner.

### Which chunk size?
| Chunk | Extra time per step | Time per token for the others | First word of a 16,000-token prompt |
|---|---|---|---|
| 128 tokens | 6 ms | 26 ms | 3.2 s |
| **512 tokens** | 23 ms | 43 ms | 1.4 s |
| 2,048 tokens | 91 ms | 111 ms | 0.9 s |
| No chunks | 708 ms once | all others stop | 0.7 s |

We take 512, because it is the largest size here that keeps the others below 50 ms. With a target of 30 ms we would need a smaller chunk, and long prompts would wait longer.

@alt
- **Separate GPUs for reading.** The other users are never disturbed, but you need a second group of servers. See [Models across many GPUs](#multi-gpu).
- **Change the chunk size with the load.** Few active users: large chunks. Many active users: small ones. This is a good second step, but it is harder to test.
- **A limit for the prompt length.** The simplest one. It is honest if your product does not need long texts.
@end

## Where the KV cache lives: pages {must}
Each user needs some memory for the KV cache. Early systems did not know how long an answer would be. So they kept enough space for the longest possible one. Most of that space was never used.

```text file="Example: 208 GB of KV memory, limit 8,192 tokens, real use 2,150 tokens"
Reserve the maximum    2.7 GB each     77 users, 26% of the memory really used
Pages of 16 tokens     0.7 GB each    295 users, almost all of it used
```
The better way is to give out memory in small pieces, called pages. A user gets one page, and later one more when the text grows. A table remembers which pages belong to whom. This is called **PagedAttention**. It has a second advantage: if two prompts start with the same text, both users can use the same pages. That is the idea behind [prompt caching](#prompt-caching).

### Follow the pages of two users
One page holds 16 tokens, which is 5.2 MB on this model. Asha and Ravi use the same assistant, with 1,500 tokens of instructions.

```text file="Page table, after both have asked a question"
Pages 1 to 93       instructions             used by Asha and Ravi     count = 2
Pages 94 to 98      rest + Asha's question   used by Asha              count = 1
Pages 99 to 103     rest + Ravi's question   used by Ravi              count = 1

Together: 103 pages, 540 MB.   Without sharing: 196 pages, 1,028 MB.
```
- **Asha's answer grows.** Every 16 tokens she gets one new page. The pages need not be neighbors, because the table remembers the order.
- **Asha finishes.** Her count on pages 1 to 93 falls from 2 to 1. The pages stay, because Ravi uses them. Pages 94 to 98 have count 0. They are kept as cache for her next question, and are the first to go when memory is needed.
- **Someone needs to change a shared page.** This happens when one request produces several answers. The page is copied first, then changed. This is called copy-on-write.

## When memory runs out in the middle {must}
Every answer gets longer with each word, so each user needs more and more memory. At some moment the memory can be full, in the middle of the work. Then one user must pause and give the memory back.

| Choice | What happens | Use it when |
|---|---|---|
| Recompute | Drop the KV cache, put the request back in the queue, read prompt and partial answer again later | Pauses are rare, or the start is still in the prompt cache. Simple, with nothing to manage |
| Swap | Copy the KV cache to CPU memory and bring it back | Contexts are long, or pauses happen often |

Either way one user sees a pause. If it happens often, admit fewer requests: keep a reserve, for example 10% of the pages.

@story A bad afternoon with a good-looking dashboard
A team raises the limit from 96 to 200 streams, because memory was only a third full. Throughput rises for an hour. Then a customer starts to send long contracts. Memory fills, and the engine removes streams to make room. Each removed stream is read again from the start, which creates more work, which keeps memory full. The GPUs are 100% busy and answers per second fall by half.
@end

This is called **thrashing**: the machine is busy repeating work. You see it as *many prompt tokens read, few answers finished*. Stop it by admitting fewer requests, not more. Then set the limit in pages, so that contracts and short questions are counted by what they really hold.

### Read again, or copy away?
```text file="One paused user, on our replica"
Context             Read it again      Copy to CPU memory and back, at 50 GB/s
   500 tokens          22 ms               7 ms
 2,150 tokens          95 ms              28 ms
16,000 tokens         708 ms             210 ms
```
On paper, copying is always faster. Still, many systems read again, for three reasons. The start of the prompt is often still in the cache, so less must be read. Copying needs free CPU memory and must happen on all four GPUs together. And if pauses are rare, the simple way is good enough. If you see pauses every minute, first admit fewer users. Only then think about copying.

**Who has to pause?** The user who came last. That one has the least finished work, and everybody else can continue. Batch work always pauses before live users.

## Admission: count memory, not requests {must}
"At most 100 requests per GPU" is a poor rule, because one request can hold 500 tokens and another 100,000.

```python file="admission.py (the rule, simplified)"
def can_admit(req, free_pages, total_pages, page=16):
    need    = (req.prompt_tokens - req.cached_tokens) / page     # shared pages cost nothing
    growth  = req.expected_output / page                         # from past traffic of this customer
    reserve = 0.10 * total_pages                                 # room for active answers to grow
    return need + growth <= free_pages - reserve
```

@live The interviewer pushes on admission
I: Your rule uses the expected length of the answer. You told me nobody knows it.
Y: Right, nobody knows it for one request. But I know the past of this customer. If their answers usually have 200 to 400 tokens, I plan with 400 and keep 10% of the pages free.
I: And when many answers are longer than expected?
Y: Then the reserve gets used up, and the newest user has to pause. That is the price of not planning with the maximum. With the maximum I would never pause anybody, but I would serve about a quarter of the users.
I: So what do you watch?
Y: The number of pauses per minute. Zero for days means that I am too careful. More than a few per minute means that I admit too many.
N: A wrong guess is planned for. The candidate knows who pays when it is wrong, and has one number that shows it.
@end

## What to measure, and what goes wrong {must}
| What you see | What it means | What you do |
|---|---|---|
| Users in the batch far below the limit, and a queue | Memory is full, or the limit is too low | Look at the free pages. If many are free, raise the limit |
| Time per token rises slowly over the day | Chats get longer, so more KV cache is read | Limit or shorten old chats |
| Time per token jumps up and down | Long prompts are read in pieces that are too large | Use smaller chunks |
| Many pauses, few finished answers | Too many users admitted (thrashing) | Admit fewer, and keep a larger reserve |
| Free pages go down all day and never come back | A leak: cancelled requests keep their pages | Restart that replica, then fix the cancel path |

@story An invented incident: the replica that forgot to clean up
Every evening the replicas become slow, and a restart helps. The team thinks that the traffic is the reason. Then somebody draws the free pages and the active users in one picture. The users go down after dinner. The free pages do not.
@end

The reason: when a user closed the app, the gateway closed the connection but told the engine nothing. The engine wrote until the length limit, and in some cases never freed the pages. The picture that shows it is simple: **pages in use, divided by active users**. This number should stay almost the same all day. Put it on the dashboard before you need it.

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Batching | Continuous | Places never stay empty | Almost never |
| Long prompts | Chunks of 512 | Largest size that keeps 50 ms | The target or the GPU changes |
| Memory | Pages of 16 tokens | Little waste, and shared starts | Your engine offers something better |
| Admission | By pages, with a 10% reserve | Requests have very different sizes | Many pauses, or none for days |
| Memory is full | The newest user pauses and is read again | Simple and rare | Pauses are common, or contexts very long |

@say
"I would use continuous batching, so slots are refilled after every step and short answers never wait for long ones. The KV cache is stored in small pages, so memory is not wasted. Long prompts are read in chunks next to decode, to protect the token speed of active users. I admit requests by free KV memory, not by count."
@end

@warn Traps
- **"Bigger batch, always better."** It is, until ITL breaks your target or the KV cache is full.
- **Confusing the KV cache with a response cache.** The KV cache holds the model's internal state for a prompt. It never returns an old answer.
- **Waiting to fill a batch.** With continuous batching there is nothing to wait for. A request joins at the next step, within about 20 ms.
@end

### Research and sources
@refs
1. Yu et al., "Orca", OSDI 2022. The authors built a serving system that schedules after each step, not after each batch, and compared it with NVIDIA FasterTransformer on a 175B-parameter model. At the same latency it reached 36.9 times the throughput. The lesson: the scheduling rule matters more than faster calculation. [Paper](https://www.usenix.org/conference/osdi22/presentation/yu)
2. Kwon et al., "Efficient Memory Management for LLM Serving with PagedAttention", SOSP 2023. This is the paper behind vLLM. The authors stored the KV cache in pages and compared with FasterTransformer and Orca. Throughput was 2 to 4 times higher at the same latency, with more gain for long sequences and large models. The lesson: wasted memory was limiting the batch size. [Paper](https://arxiv.org/abs/2309.06180)
3. Agrawal et al., "Sarathi-Serve", OSDI 2024. The authors split prompts into chunks so that active streams never stop, and measured how much load a system can carry within its latency targets. On Falcon-180B split over several GPUs, capacity rose up to 5.6 times. The lesson: the freeze caused by long prompts is a real capacity limit. [Paper](https://www.usenix.org/conference/osdi24/presentation/agrawal)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The KV cache is only 40% full, so we can admit twice as many users."
Memory is one limit, token speed is the other. With twice the users each step reads more, and the time per token may pass its target long before the memory is full.
@end
@q "Continuous batching makes each request faster."
It makes *waiting* shorter and the GPU fuller. A single request that is already running usually gets slightly slower, because it shares the step.
@end
@q "If memory runs out, we return an error to the user."
The engine can pause a stream and read it again later, or move its cache to CPU memory. The user sees a short pause. An error is the last resort.
@end
@q "We set the maximum to 100 users per GPU, as in the blog post."
The blog used other prompts. 100 users with 500 tokens hold 16 GB, 100 users with 20,000 hold 655. Limit by pages.
@end

@q "Copying the KV cache to CPU memory is faster than reading the prompt again, so we always copy."
Faster for one user, yes. But it needs memory, more code and all GPUs at the same time. If a pause happens once an hour, nobody will notice the difference. First count the pauses.
@end

## Check yourself {extra}
@q What is the KV size per token for an 8B model with 32 layers and 8 KV heads of size 128?
2 x 32 x 8 x 128 x 2 bytes = 131,072 bytes, or 0.13 MB. That is 40% of the 70B model's size, although the model is 9 times smaller. KV size follows layers and heads, not the parameter count.
@end
@q Throughput is low, but the KV cache is only 30% full. What do you check?
Whether enough requests arrive to fill the slots, whether a "maximum streams" setting is too low, and whether prefill takes most of the time. If prefill takes most of the time, the problem is long prompts that are not in the cache. It is not memory.
@end

@q "Why not give every user a private GPU at night, when traffic is low?"
At night the batch becomes small by itself, and each user gets faster tokens: 85 per second alone against about 50 in a full batch. But you pay the same for the replica. The better move is to switch off replicas, or fill the empty slots with batch work, and keep the remaining ones reasonably full.
@end
@q "KV memory is my limit. Give me four ways to fix it, from cheap to expensive."
First, share more: a stable prompt start costs memory once. Second, shorten what is kept: smaller contexts and output limits. Third, store the KV cache in 8 bits instead of 16, which halves it, after a quality check. Fourth, GPUs with more memory, or a model with fewer KV heads. Say the first two before the hardware.
@end
