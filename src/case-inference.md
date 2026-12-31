group: Cases · Rank 1
title: Design an LLM inference API
lead: You build the door through which thousands of programs talk to a language model. This is the design question reported most often at Anthropic.
meta: 45-minute design round
---
## 1. The question {must|1}
> "We have a trained model and a set of GPUs. Design the API that serves it to customers. Make good use of the GPUs without making users wait."

A second version is just as common:

> "You have one GPU that processes a batch of up to 100 inputs in 100 ms. Users send one input at a time and wait for the answer. Design the service."

**What it really tests.** The second version contains no AI at all. It tests three things: queues, many things happening at once, and what you do when something fails. The first adds what is special about LLMs: nobody knows how long a request will take, and each one holds gigabytes of memory. Good answers solve the simple version first and then say what changes.

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [How LLMs generate text](#llm-basics) | A model reads the whole prompt at once (**prefill**), then writes one token at a time (**decode**). Its notes about the text so far are the **KV cache**. Nobody knows before how long an answer will be. | Everything in the design |
| [GPU and capacity math](#capacity) | Count tokens and not requests. Our example copy of a 70B model (a **replica**, 4 GPUs) reads 22,600 tokens a second and writes 4,770. Plan with 70% use. | The number of GPUs |
| [KV cache and batching](#kv-batching) | Many users share a GPU and join or leave after each token. Two things limit how many: the memory for their KV cache, and the time that each step may take. | What is in the batch |
| [Prompt caching](#prompt-caching) | If two prompts have exactly the same *beginning*, that part is not calculated again. So fixed text stands first, and one changed letter at the start destroys the gain. | Which replica gets a request |

**Helpful for deeper questions, not required:** [Latency and cost](#latency-cost), [Smaller and faster models](#smaller-faster), [Streaming](#streaming), [Models across many GPUs](#multi-gpu).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: We have a trained 70B model and a pool of GPUs. I would like you to design the API that serves it to our customers. Take it wherever you want.
W: "Sure. I would put a load balancer in front, then Kubernetes with autoscaling, a Redis cache and Kafka between the services."
S: "Before I draw anything, let me pin down the work. I will assume 1,000 requests a second at peak, about 2,000 tokens in and 300 out, and people are waiting for the text. Some customers also send jobs that can finish overnight. Is that close? ... Good. I will design for a first word within a second and 50 ms per token after that. I leave out training and billing. Stop me if you want one of those."
N: "Wherever you want" is a test of whether you can create structure. The weak answer lists tools before saying what they must do.
---
T: 6
Q: Fine, use those numbers. How many GPUs is that?
W: "One GPU handles maybe 10 requests a second, so 100 GPUs."
S: "Reading and writing cost differently, so I do them apart. Reading: 2 million tokens a second, minus 40% that I expect from the prompt cache, so 1.2 million. One replica of 4 GPUs reads about 22,000 a second, so 53 replicas. Writing: 300,000 tokens a second, at about 4,800 per replica, so 63. Together 116 at 100% busy. I plan for 70%, so 166 replicas, about 660 GPUs. The efficiency figures are assumptions. One load test could move this by 25%."
N: The interviewer cannot check 660, but can check the method. Saying how wrong it may be makes the number believable.
---
T: 9
Q: You assumed 40% from a cache. What if it is zero?
W: "Then we need more GPUs."
S: "Then reading needs 88 replicas and not 53. The total grows from 166 to about 216 replicas, which is 200 GPUs more. That happens for a few minutes after every release, because a new model version empties the cache. So I release in small groups and outside the peak. I also set an alarm on the cached share, because a sudden drop means we are short of GPUs."
N: The question was about calculation. The strong answer turns it into an operational risk that the interviewer did not mention.
---
T: 12
Q: Let us make it simple. One GPU, 100 inputs per batch, 100 ms per batch. How do you batch?
W: "I wait 20 ms to collect requests, then run the batch."
S: "I would not wait at all. While the GPU works for 100 ms, the next requests collect by themselves. When it is free, I take whatever is there, up to 100. A waiting time only helps if the GPU is idle, and then I have no load problem. The normal worst case is 200 ms: 100 waiting for the running batch and 100 for my own."
N: Almost everyone says "wait 20 ms". Explaining why it does not help is a clear senior signal.
---
T: 14
Q: Now you have 20 API servers and 50 of those GPU workers. A user waits on API server 7, and a worker somewhere finishes the batch. How does the answer find its way back?
W: "The worker writes the result to a database, and the API server polls for it."
S: "I would avoid the problem. API server 7 picks a worker, sends the input over an open connection and waits on that same connection. The worker does the batching for all 20 servers. The answer comes back the way it went. To pick a worker, I look at two random ones and take the one with less work. If the connection breaks, server 7 still has the input and sends it to another worker, if the user's time allows."
N: Expect this follow-up whenever you draw more than one server. The weak answer invents a new system, with a delay and a clean-up job, for something a connection does for free.
---
T: 17
Q: Now real LLM traffic. A customer sends a 16,000-token prompt while 90 people are reading their answers. What do those 90 people see?
W: "Nothing, the requests are independent."
S: "If I read it in one go, all 90 freeze for 0.7 seconds, because they share the GPU. So I cut the prompt into pieces of 512 tokens and add one piece to each step. Their text gets slower, from 20 to about 43 ms per token, but it never stops. The price is on the new customer: first word after about 1.4 seconds. So I promise one second only for prompts with up to 4,000 new tokens, and two seconds up to 16,000."
N: The strong answer describes what people see, chooses, and admits that a promise is broken for one group.
---
T: 21
Q: You have 166 replicas. A request arrives. Where does it go?
W: "Round robin, or least connections."
S: "Connections say little, because one request can cost a hundred times another. I compare tokens. For each replica: how many tokens of this prompt are already there, minus half of the tokens waiting. Highest wins. So a returning user goes back to the replica that knows the conversation, unless that one is busy."
N: One formula in one unit. It is easy to defend because every part has a meaning.
---
T: 25
Q: Your router gets reports every 200 ms. At 1,000 requests a second, 200 requests see the same report. What happens?
W: "I could send reports more often."
S: "They would all choose the same 'best' replica, and it would get far too much work. Faster reports make the problem smaller, but do not solve it. Instead the router adds its own decisions at once: after sending 1,200 tokens to replica 37, it counts them as waiting there, without waiting for the report. The next report corrects the estimate. If there are several routers, each one only knows its own decisions. So each looks at a few random replicas, plus the ones that already hold the prompt."
N: This is the hardest question of the round. It separates people who read about cache-aware routing from people who thought it through.
---
T: 28
Q: You have only 8 GPUs, and two models. The large one needs 4 GPUs, the small one needs 1. How do you use them?
W: "I load whichever model the next request needs."
S: "Loading takes about 20 seconds, so if requests alternate, the GPUs only load. I keep both in memory: the large one on 4 GPUs, the small one on the other 4, each with its own queue. In the evening the small model gets more traffic. Then I also start a copy of it on the large model's GPUs. It only needs 8 GB on each. It runs with a strict limit, so the large model keeps its speed."
N: The interviewer waits for the word "loading". Whoever ignores the loading time designs a system that spends its day copying weights.
---
T: 31
Q: It is the evening of a cricket final. Traffic goes from 1,000 to 1,800 in a minute. Talk me through the first three minutes.
W: "Autoscaling adds more replicas."
S: "New replicas need minutes, so they do not help yet. At the start, waiting time grows. At 200 ms I stop batch work, which frees 40 replicas that already hold the model. That lifts the maximum from 1,430 to about 1,770. We are still 30 short, so free users get shorter answers, and I reject about 2% with a time to retry. In parallel I start new replicas for the next hour. Nobody waits longer than a second, and 98% notice nothing."
N: A timeline with numbers. The interviewer can feel that this person has been on call.
---
T: 35
Q: A GPU server dies in the middle of 70 answers. What do those people see?
W: "They get an error and retry."
S: "A pause of a few seconds. The text so far is in the stream buffer. The router sends the original prompt plus that text to other replicas, which read it and continue with the next token. I spread the 70 over many replicas, because together they are 150,000 tokens to read. If the same request kills two servers, I stop retrying it and return an error, because then the request is probably the cause."
N: The last sentence is the difference between senior and staff. A retry without a limit can stop all servers.
---
T: 40
Q: What would you build first, and what would you not build?
W: "I would build everything I described."
S: "First: gateway, limits, simple routing by waiting tokens, streaming, and an existing engine. That serves customers. Then I measure real prompts, because my assumptions will be wrong. Next comes cache-aware routing, since it is worth about 200 GPUs. I would not build my own engine, and I would not separate prefill until the 50 ms target fails. If I had more time today, I would look at a second region."
N: End with priorities. It shows that you can lead the work and not only draw it.
@end

## The answer in one minute {must|1}
Say this first if the interviewer asks for an overview. Everything after it is the detail.

@say
"Requests enter through a gateway that checks limits counted in tokens. A router picks a GPU replica by three things: does it already hold this prompt's start, how much work is waiting, and whose turn it is. Each replica runs continuous batching, so users join and leave the batch after every token. Tokens stream back through a small buffer, so a slow or broken connection never slows a GPU. For 1,000 requests a second I estimate about 660 GPUs. Three things are hard: long prompts slow down other users, the router must weigh a stored prompt against a short queue, and sometimes there is simply too much traffic."
@end

## Requirements {must|5}
### What to ask
Ask these five, and state an assumption if the interviewer says "you decide".

1. How long are prompts and answers?
2. What is the peak traffic?
3. Which delay do users feel: the first word, or the whole answer?
4. Can some of the work wait for hours?
5. One model, or many?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Load | 1,000 requests/s at peak, 2,000 tokens in, 300 out | Given or assumed. Keep it on the board | Number of GPUs |
| First token | p95 under 1 s with up to 4,000 new tokens, under 2 s up to 16,000 | After about a second, people feel a wait. Longer prompts need longer to read, so one number for all would be a false promise | Queue limit, prompt cache |
| Token speed | p95 under 50 ms per token | Faster than people read, with some margin | Largest batch, prompt chunks |
| Availability | 99.9% per month, about 43 minutes down | Customers build products on it. 99.99% would need a second region ready at all times | Spare replicas, how releases are done |
| Accepted requests | Fewer than 0.1% lost after the first token | A broken half-answer is worse than a clear rejection | Stream buffer, continuing elsewhere |
| Isolation | One customer cannot slow the others | It is a shared service | Fair queue, token limits |
| Patient work | 20% may take up to 24 hours | Fills quiet hours | Two priority classes |

**Out of scope:** training, billing details, the user interface. Offer to come back to safety.

## 3. Warm-up: one GPU, batches of 100 {must|5}
Solve this in five minutes, because the full design grows out of it.

@flow The single-GPU batcher. Click a box.
col: h|Request handler|one per user|b|Puts the input in the queue with a deadline and a place for the result, called a future. Then it waits.
col: q|Bounded queue|max 400|a|400 inputs are 4 batches, so the longest wait is about 0.4 s. When it is full, answer 429 at once.
col: w|Batch worker|one loop|t|Takes up to 100 inputs, drops those whose user has gone, and runs them together.
col: g|GPU|100 ms per batch|r|Same time for 1 input or 100, so a half-empty batch is wasted money.
edge: h>q:put, q>w:take, w>g:run, w>h_:result to each user's future
@end

### The first number
100 inputs every 100 ms is at most **1,000 inputs per second**. Above that, no design helps: reject or add GPUs.

### When should a batch start?
Most candidates say: "Wait up to 20 ms to fill the batch." Test that idea before you defend it.

Here is a simulation of the batcher, with and without a waiting window:

| Requests per second | Wait 0 ms: p50 / p99 | Wait 50 ms: p50 / p99 | Inputs per batch |
|---|---|---|---|
| 100 | 150 / 199 ms | 150 / 199 ms | 10 |
| 500 | 150 / 199 ms | 150 / 199 ms | about 50 |
| 900 | 151 / 201 ms | 151 / 200 ms | 90 |
| 980 | 169 / 257 ms | 173 / 287 ms | 98 |

Three things to read from this:

1. **The waiting time hardly matters.** The GPU works for 100 ms on one batch. In that time, new inputs arrive by themselves and form the next batch. Waiting only helps when the GPU has nothing to do. But then you have no load problem anyway.
2. **p99 is about 200 ms.** This is the normal worst case. You arrive just after a batch has started. You wait 100 ms for it to end, and then your own batch takes 100 ms.
3. **Close to 1,000 per second, it gets worse quickly.** At 980, the p99 grows by a quarter or more. In a longer test it would grow further. So plan for about 800 per second.

@say
"I would start the next batch as soon as the GPU is free, with whatever is waiting, up to 100. A wait window does not fill batches better, because requests collect while the GPU is busy."
@end

### What to write on the board
Ten lines of plain words are enough. Nobody expects running code here.

```text file="The batch worker"
loop:
    batch = wait for the first request
    add whatever else is waiting, up to 100
    drop requests whose user has gone
    run the batch on the GPU
    send each result to its own user
    if the batch fails: split it in half and try each half
```

The last line is important. One bad input can make a whole batch of 100 fail. If you split the batch in half again and again, you find the bad input after a few runs. The other 99 users still get their answers. It is cheaper to check inputs *before* the GPU, so use the splitting only as a second line of defence.

If you also have a coding round, practise the full version on [Systems coding practice](#coding-practice).

## The same batcher on many machines {must|6}
One process is the easy version. The natural next question is: "Now you have many API servers and many GPU workers." Two new problems appear. Where is the batch formed? And how does a result get back to the one server where the user is waiting?

### Where to form the batch
```text file="Why not in the API servers?"
40,000 inputs per second, 20 API servers, 50 workers
Each API server sees        2,000 per second
In the 100 ms of one batch    200 inputs, spread over 50 workers = 4 per worker and server

A batch formed in one API server holds 4 inputs. The GPU is 96% empty.
A batch formed in the worker holds 80, because it collects from all 20 servers.
```
So the batch must be formed **where the streams of all servers meet**. That is either the worker or a shared queue.

### How the result comes back
@flow Two ways to connect API servers and workers. Click a box.
col: a|API server 7|the user waits here|b|Keeps the input and an empty box for the result, until the answer arrives or the time is over.
col: q|Shared queue|only in option 1|a|Every server writes here, and free workers take up to 100. Balance is perfect. But the result needs its own way back, for example a reply channel named after server 7.|Workers never sit idle while work is waiting.|Redis Streams or a similar queue.|The queue is one more system that can fail, and every input crosses the network twice.
col: w|GPU worker|forms the batch|r|In option 2 it holds an open connection to every API server and one local queue for all of them. It batches across servers and answers on the connection the input came from.|Nothing has to be looked up. The connection is the address.|20 x 50 = 1,000 connections, which is not a problem.|A slow worker collects waiting work, unless the senders notice.
edge: a>q:1. write, q>w:1. take up to 100, a>w^:2. or send directly, w>a_:result, with 2 on the same connection
@end

### Which worker?
If the API server sends directly, it must choose a worker. I simulated 50 workers at 80% load. In the first test all workers were healthy. In the second test, 5 of them were three times slower:

| Rule | All healthy: p99 | 5 slow workers: p99 |
|---|---|---|
| A random worker | 199 ms | **8,184 ms** |
| Best of two random workers | 199 ms | 565 ms |
| Shared queue | 197 ms | 395 ms |

Remember this table. **When all workers are healthy, the rule does not matter.** So a test on a good day tells you nothing. When a few workers are slow, random sending still gives them the same amount of work. The work piles up there, and some users wait 8 seconds, although other workers are free.

**Choice:** direct connections, and best of two. On a bad day the shared queue is 170 ms better. But it is one more system to run, and the results need a second way back. We also stop sending to a worker when its batches take twice the normal time. That should remove most of the difference. The simulation does not include this rule.

**When I would choose the queue:** if inputs may wait for minutes, or if they must not get lost when an API server crashes. That is the case for batch jobs, further down.

### A worker dies while it holds a batch
| Time | API server 7 | Worker 12 | Worker 31 |
|---|---|---|---|
| 0 ms | Sends the input to worker 12. The user's limit is 1,000 ms | Queues it | |
| 40 ms | | Starts a batch of 80 | |
| 90 ms | | The machine loses power | |
| 90 to 390 ms | Hears nothing. A dead machine does not say goodbye | | |
| 390 ms | Three small "are you alive?" messages, sent every 100 ms, got no answer. Connection closed | | |
| 391 ms | 609 ms left, and a normal answer needs up to 200. Sends the input to worker 31 | | Queues it |
| 560 ms | Gets the result, fills the box, the user is answered | | Done |

What to say about this table:

- **The input was never lost**, because the API server kept it. No queue and no disk was needed.
- **Running it twice is harmless here.** The model has no side effects. Count usage by request id, so the customer pays once.
- **Try again once, not forever.** All 80 inputs come from the dead worker. If they fail a second time, one of them may be the reason for the crash.
- **If the API server dies**, its users lose their connection anyway. The workers notice that and drop its inputs from their queues.

@live The interviewer pushes on the details
I: Best of two needs to know how much work a worker has. Who tells the API server?
Y: From two places. First, the server knows what it has sent and not yet got back. Second, each result also carries the length of the worker's queue. So the information comes with the normal traffic, at no extra cost.
I: Why two workers? Why not look at all 50 and take the best?
Y: Because all 20 servers would see the same best worker, and all would send to it at the same moment. With two random ones, they rarely choose the same. And two is enough: going from one to two gives most of the benefit.
I: How do you update the workers without losing requests?
Y: The worker tells the servers: "Send me nothing new." It finishes its queue, which takes less than a second, and stops. I update 5 of the 50 at a time. So 10% of the capacity is missing, and the others go from 80% to 89% load. That is just acceptable. I would not do it in the evening.
N: The update question came without warning. The answer has a procedure and checks it against the load.
@end

## What changes for an LLM {must|2}
| Simple batcher | LLM |
|---|---|
| Every batch takes 100 ms | A request takes 0.2 to 60 seconds, unknown at the start |
| The batch starts and ends together | Requests join and leave after every token |
| The limit is a count, 100 | The limit is KV memory |
| One result at the end | A stream of tokens |

## 4. Capacity {must|4}
The full calculation is on [GPU and capacity math](#capacity). For our numbers, one replica is 4 H100 GPUs with 8-bit weights.

```text file="The result, in the order you would say it"
Read      1,000/s x 2,000 tokens x 60% not cached = 1.2 million tokens/s   ->  53 replicas
Write     1,000/s x 300 tokens                    = 300,000 tokens/s       ->  63 replicas
Total     116 replicas busy all the time, / 70% utilization                -> 166 replicas, 662 GPUs
Memory    96 streams x 2,150 tokens x 0.33 MB = 68 GB of 208 GB            -> not the limit
Open      about 11 s per request x 1,000/s                                 -> 11,000 streams
Cost      662 x $2.50 (assumed)                                            -> about $1,660 per hour
```

**So what?** The limit is time on the GPU, and reading and writing need about the same share. The cheapest way to improve is to find more prompts in the cache. If the cached share grows from 40% to 80%, we need about 200 GPUs less.

## 5. Architecture {must|5}
@flow The full design. Click a box.
col: c|Client|SSE stream|bx|Sends a request with a key and reads tokens as they arrive.
col: g|Gateway|checks, limits|b|Checks the key, counts input tokens, applies the customer's limits, holds the open connection. No GPU work.|Bad and excess requests are stopped before they cost GPU time.|Put these checks inside the router. Fewer parts, but thousands of open connections then share a process with the most critical logic.|A slow check here, such as a database read per request, is added to every first token. Keep limits in memory or Redis.
col: r|Router|picks a replica|t|Knows each replica's queue, free KV memory and cached prompt starts. Holds the waiting queue per priority class.|Requests differ 100 times in cost, so ordinary load balancing by connections fails.|Let each replica pull work from one shared queue. Simple and even, but it ignores where a prompt is cached.|Its view of the replicas is up to 200 ms old. Without a correction, many requests go to the same best replica. ;; m|Control|scale, roll out|bx|Watches queues, adds and removes replicas, rolls out new versions. Not in the request path.|Adding a replica takes minutes, so something must decide early.|Kubernetes autoscaling on GPU use. That figure is near 100% even at half load.|Scaling down too fast after a spike, then needing minutes to come back.
col: e1|Replica 1|engine + 4 GPUs|r|The engine runs continuous batching over one model copy. It reports its state several times a second.|This is where batching, KV memory and prompt chunks are managed.|Write your own engine. Only worth it at the scale of a model lab.|It can look healthy and still give wrong text, after a bad release or on a faulty GPU. ;; e2|Replica 2|engine + 4 GPUs|r|Identical. A failure removes 1 of 166 copies. ;; e3|Batch replicas|spare capacity|a|Run the 20% patient work. They can be taken over by live traffic within seconds.|They are the warm reserve for spikes and pay for themselves with batch work.|Keep idle replicas as a reserve. Safer, and much more expensive.|If batch jobs cannot be stopped quickly, the reserve is not a reserve.
col: s|Stream buffer|tokens by number|a|Short-lived. Lets a client reconnect through any gateway.|Separates the speed of the GPU from the speed of the user's network.|Send tokens directly from engine to gateway. One hop less, but a broken connection loses the answer.|It holds customers' text. Delete it a few minutes after the answer ends.
edge: c>g, g>r:admitted, r>e1, r>e2, r>e3, m>e3:scale, e1>s, e2>s, e3>s, s>g_:tokens back to the open connection
@end

In words:

@steps
1. The **gateway** decides whether this request may enter. It is cheap and has no state worth keeping.
2. The **router** decides where it runs and in which order. This is the brain of the design.
3. The **engine** runs on each replica. Before every step it decides who is in the batch. We use an existing engine, such as vLLM or TensorRT-LLM. We do not write our own.
4. The **stream buffer** carries tokens back, so slow clients never slow a GPU.
5. The **control** part adds and removes replicas. If it is down, serving continues.
@end

### Which technology, and why
Name a tool only after you have said what the part must do.

| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Gateway | Envoy, or a small service in Go or Rust | Built for many open connections | You need special checks per customer |
| Limits | Redis | One shared counter, answers in about 1 ms | Several regions: split the limit per region |
| Router | An open-source LLM router, extended | Caching and load rules already exist | Your fairness rules do not fit |
| Engine | vLLM, SGLang or TensorRT-LLM | Years of work on batching and memory | You run a model they support badly |
| Stream buffer | Redis Streams | Short-lived, ordered, read by number | Volume passes one cluster: split by request id |
| Usage records | Kafka, then a warehouse | Billing must not lose events or slow requests | Small service: a database table is enough |
| Customers and keys | PostgreSQL, cached in the gateway | Small, important, rarely changed | - |

## 6. One request, start to finish {must|3}
```json file="POST /v1/generate"
{
  "model": "llama-3.1-70b-instruct",
  "messages": [
    {"role": "system", "content": "You are a support assistant for Swiggy. ..."},
    {"role": "user", "content": "My order is 40 minutes late. What can I do?"}
  ],
  "max_output_tokens": 500,
  "temperature": 0.3,
  "stream": true,
  "priority": "interactive"
}
```

@steps
1. **Gateway, 10 ms.** The key is valid. The prompt has 2,041 tokens. The customer has 180,000 tokens left this minute. The gateway reserves 2,041 + 500, the worst case.
2. **Router, 1 ms.** Replica 37 already holds 1,488 tokens of this prompt and has a short queue. It is chosen.
3. **Queue, 0 to 200 ms.** The engine admits the request when its remaining 553 tokens and expected growth fit in KV memory.
4. **Prefill, about 65 ms.** 553 tokens are new. The engine reads them in two chunks, while it also writes tokens for other users. After the last chunk, the first token is ready.
5. **First token.** The user sees text after about 150 ms, plus any time in the queue.
6. **Decode, about 8 s.** 211 tokens, one per step, at about 37 ms each while the replica also reads other prompts.
7. **End.** The engine frees the memory of this request, but keeps the start of the prompt in the cache. The gateway had reserved 500 output tokens and only 211 were used. So it gives 289 back to the customer's limit.
@end

```json file="The last event of the stream"
{
  "id": "req_7f3a",
  "finish_reason": "stop",
  "usage": {"input_tokens": 2041, "cached_tokens": 1488, "output_tokens": 211},
  "timing_ms": {"queue": 34, "first_token": 148, "total": 7960}
}
```

### Where the first second goes
| Step | Typical | At the limit | What you do if it is too slow |
|---|---|---|---|
| Network | 30 ms | 80 ms | Serve from a nearer region |
| Gateway and router | 11 ms | 20 ms | Keep limits in memory |
| Queue | 30 ms | 500 ms | Reject earlier, add replicas |
| Reading in chunks | 113 ms (1,200 new tokens, 3 chunks) | 338 ms (4,000 new tokens, 8 chunks) | Raise the cached share, shorten prompts |
| **Total** | **about 185 ms** | **about 940 ms** | The queue is the largest and the least predictable part |

Check this table against your own design, because interviewers will. At full speed, 22,600 tokens per second, reading 4,000 tokens would take 177 ms. But we read in chunks, one per step, while other users are served. So it takes 338 ms. This is also why the target depends on the length of the prompt:

| New tokens | Chunks | Reading | With network and a full queue |
|---|---|---|---|
| 1,200 | 3 | 0.11 s | 0.7 s |
| 4,000 | 8 | 0.34 s | 0.94 s |
| 8,000 | 16 | 0.68 s | 1.3 s |
| 16,000 | 32 | 1.35 s | 1.95 s |

### Edge cases on this path
| Case | What happens |
|---|---|
| Prompt longer than the model allows | 400 at the gateway, before any GPU work |
| No capacity | 429 with `Retry-After`. Never a silent 60-second wait |
| User presses stop | Cancel reaches the engine, and KV memory is free within one step |
| Replica dies after 100 tokens | The router sends prompt + 100 tokens to another replica, which continues. See the deep dive on failures |
| Same request sent twice after a timeout | With an `Idempotency-Key`, the second call joins the first one's stream |

## 7. API and data model {extra|2}
```text file="Endpoints"
POST   /v1/generate            one answer, streamed or not
DELETE /v1/requests/{id}       cancel
POST   /v1/batches             a file of requests, answers within 24 hours
GET    /v1/batches/{id}        progress and link to the results
```

Very little is stored. The state that matters is live and in memory:

```json file="What a replica reports to the router, about 5 times per second"
{
  "replica": "r-37", "model": "llama-3.1-70b-instruct", "version": "2026-12-18",
  "running_streams": 71, "queued_tokens": 4100,
  "kv_pages_free": 24100, "kv_pages_total": 39600,
  "step_ms_p50": 24, "cached_prefixes": ["9f1c", "a07b", "e55d"], "state": "ready"
}
```
Only a little is stored for a long time: customers, keys and limits in a database, usage records for billing, and the batch jobs with their status.

## 8. Deep dive: what is in the batch? {must|3}
**The problem.** Up to 96 users share one machine. Now somebody sends a prompt with 16,000 tokens. Reading it takes 0.7 seconds, and in that time all the others would see their text stop.

| Option | First token for the new user | Active users |
|---|---|---|
| Read the whole prompt at once | Fast, 0.7 s | Freeze for 0.7 s |
| Chunks of 512 tokens beside decode | About 1.4 s | Steps rise from 20 to about 43 ms |
| Separate prefill GPUs | Fast | Not affected |

**Choice:** chunks. We stay below 50 ms per token and need only one group of servers. **What we give up:** very long prompts start later. So our 1-second target is only true up to about 4,000 new tokens. Say this openly. One number for all prompt lengths would be wrong.

@why
Separate GPUs for prefill would give a more even speed. But then you have two groups of servers, you must send the KV cache over the network, and you must keep both groups in balance. We already meet our targets without this, so users would not notice any difference.
@end

**When to change:** if long prompts are more than about a third of all tokens, or if a customer pays for a very even speed. Then use separate GPUs for prefill.

```text file="One prompt with 16,000 tokens, and Asha who reads her answer"
Read at once       step 1: 700 ms.  Asha's next token is 0.7 s late. The text stops, and she sees it
Chunks of 512      32 steps of 43 ms = 1.4 s.  Asha gets a token in each step, every 43 ms and not every 20
Chunks of 2,048    8 steps of about 110 ms = 0.9 s.  The new user is faster, but Asha's text becomes jerky
```
@live The interviewer pushes on the batch
I: Why 512? Why not 256 or 1,024?
Y: I start from the promise: at most 50 ms for each token. A step with only writing takes 20 ms. So 30 ms are left for reading, and at 22,600 tokens per second, that is about 680 tokens. 512 is below that, with a small margin. If the promise were 100 ms, I would take about 1,500.
I: Two long prompts arrive at the same time. Do both get 512?
Y: No, 512 is for the whole step, for all together. The first one is read to the end, then the second. If I divide it, both finish late. If I serve the shorter one first, the average gets better. But then a very long prompt could wait forever, so each prompt gets a higher value the longer it waits.
I: What do you do with the space in the batch when nobody reads?
Y: Nothing. The step is then 20 ms and not 43, so everybody gets a faster text. I do not fill it by force.
N: The number 512 came out of a calculation and not from a habit. That is what the "why" was looking for.
@end

## 9. Deep dive: which replica? {must|4}
**The problem.** We have two wishes, and they fight each other. We could always choose the machine with the least work. But then a user often lands on a machine that does not know their conversation, and everything must be read again. Or we could always choose the machine that knows the conversation. But then a popular one gets too much work.

**Choice:** we calculate one number for each machine. How many tokens do we *save* there, because it already knows them? From that we subtract half of the tokens that are *waiting* there. The highest number wins. [Prompt caching](#prompt-caching) explains this rule.

```text file="Example: a 2,041-token prompt, 1,488 of them cached on r-37"
Replica   Cached    Waiting tokens    Score = cached - 0.5 x waiting
r-37      1,488        400            1,488 - 200   =  1,288   <- chosen
r-12          0          0                0 - 0     =      0
r-37 with 6,000 waiting               1,488 - 3,000 = -1,512   -> r-12 is chosen instead
```
Look at the last case. The request goes to r-12, so now r-12 also knows this prompt. In this way, a popular prompt spreads to as many replicas as it needs. You do not need a special rule for it.

@alt
**One customer, always the same replicas.** This is easy and good for the cache. But one large customer can overload its replicas while others have nothing to do. **Two random replicas, take the better one.** This is very safe, but it only finds the cache by luck. The rule above combines the good parts of both.
@end

### Follow three requests through the router
Asha is in the middle of a chat, and her conversation is on r-37. Ravi is new, and uses the same assistant. A bank sends a long contract.

| Request | r-12 (idle) | r-37 (2,000 waiting) | r-51 (300 waiting) | Goes to |
|---|---|---|---|---|
| Asha: 3,000 tokens, 2,928 on r-37, 1,488 on r-51 | 0 | 2,928 - 1,000 = **1,928** | 1,488 - 150 = 1,338 | r-37 |
| Ravi: 1,560 tokens, 1,488 on r-37 and r-51 | 0 | 1,488 - 1,000 = 488 | 1,488 - 150 = **1,338** | r-51 |
| Contract: 16,000 tokens, nothing cached | **0** | 0 - 1,000 = -1,000 | -150 | r-12 |

Each request lands where a careful person would send it, and there is only one rule.

### Four caches, easily confused
| Cache | What it keeps | Saves | Risk |
|---|---|---|---|
| Prompt cache | The model's work for a prompt start | Prefill time | Timing can reveal text, so keep it per customer |
| Exact response cache | The full answer to an identical request | The whole request | Only right when repeats are truly identical and temperature is 0 |
| Semantic cache | The answer to a *similar* question | The whole request | Wrong answers. Not in a general API |
| Limits and keys | Customer settings in the gateway | A database read | A removed key works until the copy expires, so keep it under a minute |

We use the first and the last one. A similar question does not always need the same answer, and our API cannot know when it does. So a semantic cache belongs in the customer's application, not here.

**The router's information is always a little old.** Each replica reports every 200 ms. In that time 200 new requests arrive, and all of them see the same report. So all of them choose the same "best" replica. I simulated this with 10 replicas. In the end, one had 241,000 tokens waiting and another only 1,700. When the router also counted what it had just sent, all ten ended near 28,000.

So there are two fixes. First, the router adds its own new decisions to its numbers at once, and does not wait for the next report. Second, if there are several routers, each one looks at only a few random replicas, plus the ones that already know the prompt.

@live The interviewer pushes on the router
I: Why subtract *half* of the waiting tokens? Why not all?
Y: The number is a balance. With 0, only the cache counts, and popular replicas get too full. With 1, the queue counts as much as the reading that I save, and conversations move too often. I tested 0.25, 0.5 and 1 with real traffic of one day, played again. 0.5 was best for the first word at p95. With other traffic, it could be another number, so it is a setting.
I: A replica was restarted and is empty. What does the router do with it?
Y: It has no cache, so the value is 0. It has no queue either. Compared with a full replica at minus 1,500, it wins often, so it fills by itself. The danger is the first second: all routers see it empty and send everything there. So a new replica gets a limit that rises over 30 seconds.
I: You have three routers. Each knows only its own decisions.
Y: Right. Each one adds what it sent itself, and gets the reports for the rest. So they are wrong for at most 200 ms about the two others. To keep them from choosing the same one, each looks at the replicas with a cached beginning plus three random ones, and not at all 166.
N: A number with a test behind it, and two moments where the simple rule breaks: a new replica, and several routers.
@end

## 10. Deep dive: fairness and overload {must|5}
**The problem.** One customer sends 50,000 long requests in a minute. Everyone else waits.

@flow Three lines of defence. Click a box.
col: a|Limits per customer|at the gateway|b|A budget of tokens per minute, refilled continuously. Counted in tokens, because one request can cost 100 times another.
col: b|Fair queue|at the router|t|Each customer has a line. The router takes from the customer who has received the fewest tokens recently. A flood only makes its own line longer.
col: c|Priority|interactive first|a|Batch work runs only when the interactive queue is empty. Under pressure it is stopped and resumed later.
col: d|Refuse early|429|r|If the expected wait is above the deadline, say so now.
edge: a>b, b>c, c>d
@end

### How the token limit works, with numbers
Each customer has a bucket of tokens. It refills all the time, and each request takes some out.

```text file="A customer with 600,000 tokens per minute = 10,000 per second, bucket size 100,000"
Time     Event                                      In the bucket
0.0 s    quiet all morning, the bucket is full         100,000
0.1 s    30 requests of 2,500 tokens (75,000)           25,000      all accepted: short bursts are fine
0.2 s    20 more (50,000)                                1,000      the first 10 accepted, 10 get 429
         Retry-After: 2.4 s  =  (25,000 - 1,000) / 10,000
2.6 s    the 10 come back                                    0      accepted
```
Interviewers often ask about two details. First, nobody knows how long the answer will be. So reserve the maximum, and give back the rest at the end. Second, several gateways may use the same limit. Then checking and taking must be *one* step in Redis. If not, two gateways can both read "3,000 left", and both say yes.

### How the fair queue works, with names
A limit stops one customer from sending too much. But it does not decide who is served first. Suppose three customers wait at once: A with six requests of 2,000 tokens, B with two of 1,000, C with one of 4,000. The router always takes from the customer who has received the fewest tokens so far.

| Turn | Takes from | A has received | B | C |
|---|---|---|---|---|
| 1 | A | 2,000 | 0 | 0 |
| 2 | B | 2,000 | 1,000 | 0 |
| 3 | C | 2,000 | 1,000 | 4,000 |
| 4 | B | 2,000 | 2,000 | 4,000 |
| 5 to 9 | A, five times | 12,000 | 2,000 | 4,000 |

With "first come, first served", B would wait behind all 12,000 tokens of A. Here, B is finished after four turns. Customer A does not lose anything: when the others are done, A gets everything.

There is one trap. A customer who was away for an hour has received almost nothing. With this rule, that customer would be first for a long time. So when a customer comes back, we do not start at zero. We start at the same level as the lowest active customer.

**Why reject at all?** Say we can serve 1,000 per second, and 1,300 arrive. The queue grows by 300 every second. After 30 seconds, new users wait 9 seconds. Most of them leave, and the GPUs write answers that nobody reads. If we reject 300 per second instead, the other 1,000 get a good service.

```text file="Example: the refusal rule"
expected wait = tokens waiting ahead / tokens this pool reads per second
If expected wait > 0.5 s for an interactive request, return 429 with Retry-After
(1 s target - 0.1 s network and gateway - 0.34 s reading leaves about 0.5 s for the queue)
```

### What gives way first
Agree on this order before the first bad day. Then overload costs a little quality, and not the whole service.

| Step | Starts when | What users notice |
|---|---|---|
| 1. Pause batch work | Expected wait above 200 ms | Batch results come later |
| 2. Take over the batch replicas | Still above 200 ms after 10 s | Nothing |
| 3. Shorter maximum answer for free users | Expected wait above 350 ms | Some answers end early, with a clear reason |
| 4. Reject free, then paid requests | Expected wait above 500 ms | 429 with a time to retry |

Never switch to a smaller model silently. The customer tested their product on the one they chose.

@live The interviewer pushes on overload
I: The customer who gets 429 is your largest one. Their boss calls your boss.
Y: Then two things matter. Was the limit in the contract? And did we tell them early? At 80% of the limit, they get a message. For a contract like this, I offer reserved replicas: they pay for them the whole month, and nobody can take them. What I would not do is raise the limit for one customer in the middle of a bad evening, because all others pay for that.
I: Why not let everybody wait a little longer instead of refusing some?
Y: Because waiting does not make the work smaller. If 1,300 arrive and I can do 1,000, the queue grows by 300 every second, forever. After a minute, *everybody* waits 18 seconds, and most have left. A queue helps against a short peak. Against too much work, only refusing or more machines help.
I: How do you test this before the evening comes?
Y: I play the traffic of a normal day at double speed against ten replicas. I look at one thing: does the number of *finished* requests stay at the maximum when I send more, or does it fall? If it falls, the system breaks under load, and I must find out why.
N: "Does it fall when I send more?" is the best single question about any overloaded system.
@end

## 11. Deep dive: failures {must|4}
With 662 GPUs, something is always broken. Plan each case.

| What fails | How you notice | What happens to users | What you do |
|---|---|---|---|
| A GPU or its server | Step time stops, health check fails in 2 to 5 s | 60 to 100 streams stop | Continue them elsewhere |
| Slow GPU, not dead | Step time twice as long as usual | Slow text | Stop sending new work, let it finish, replace |
| Router | Health check | New requests fail for seconds | Several routers. State is rebuilt from reports within a second |
| Bad model version | Quality checks, error rate | Wrong answers | Release to 1%, then 10%, then all, with instant return |
| A whole region | Regional checks | Everything there | Move traffic, if the other region has room. Reserve that room or accept refusals |

### One evening, minute by minute
This is the story to tell when they ask "what happens under load?"

@story The cricket final
At the peak there are 166 replicas for live traffic, at most 1,430 requests per second. 40 more replicas run batch work. At 19:30 the match ends and everybody orders.
@end

| Time | Requests/s | What happens | Expected wait |
|---|---|---|---|
| 19:29 | 1,000 | Normal evening, 70% busy | 20 ms |
| 19:30:10 | 1,500 | Above the maximum. The queue starts to grow | 120 ms |
| 19:30:20 | 1,800 | Step 1: batch work pauses, its progress is saved | 250 ms |
| 19:30:35 | 1,800 | Step 2: the 40 batch replicas join. They already hold the model. Maximum is now 1,770 | 300 ms |
| 19:31 | 1,800 | Step 3: free users get at most 200 output tokens. Decode work falls by some percent | 350 ms |
| 19:32 | 1,900 | Step 4: about 5% are rejected, free users first, with a random retry time | 500 ms |
| 19:36 | 1,700 | The first new replicas are ready. Rejections stop | 200 ms |
| 20:15 | 1,100 | Steps go back in reverse order, slowly, each only after 5 quiet minutes | 20 ms |

Without these steps, people would wait 15 seconds after only one minute. The table on [Latency and cost](#latency-cost) shows this. It is also important to go back slowly. If you undo a step too early, the problem returns, and the system jumps back and forth every few seconds.

### Continuing a broken stream
When a machine dies, its notes about the conversation are lost. But the *text* that was already written is safe, because it is in the stream buffer. So another machine can continue.

@steps
1. The router sees the replica fail and lists its open streams.
2. For each, it sends the original prompt **plus the tokens already written** to another replica.
3. That replica reads them as one prompt, about 0.1 s, and writes the next token.
4. The client sees a pause of a few seconds, and no error.
@end

This is not perfect. The new machine may continue with other words than the first one would have used. That is fine, because the text still fits. But 100 broken answers together are 215,000 tokens to read again. So send them to many different replicas.

**Do not try again forever.** If one prompt crashes the engine, it will crash the next replica too, and the next. So count the crashes for each request. After two, return an error and keep the prompt for a closer look.

@live The interviewer pushes on failures
I: The health check says "fine", but the replica writes nonsense.
Y: That happens with a damaged GPU memory or a wrong file. So the check is not only "are you alive?". Every minute, each replica gets one fixed prompt with temperature 0, and the first 20 tokens are compared with the expected ones. One prompt per minute costs nothing. If they are different two times, the replica is taken out.
I: A user has paid for an answer that broke in the middle twice.
Y: They pay only for a complete answer, or for one that they stopped themselves. The event has the reason of the end. If it was our fault, the price is zero. And the stored text is still there, so they can continue from it.
I: 30% of all replicas fail at the same time.
Y: Then it is not hardware, it is something common: a release, a certificate that has expired, a bad prompt that travels from replica to replica. So first I stop all releases and look at what is the same in the failed ones. New servers would only fail too. In the meantime, the order from "what gives way first" protects the paying customers.
N: "30% at once means a common cause" shows experience. Many candidates would start to replace servers.
@end

## Deep dive: two models on eight GPUs {must|5}
**The problem.** You own exactly 8 GPUs. The large model needs 4 of them. The small one needs 1. Both must answer quickly, and their traffic changes during the day.

```text file="What we know, from a load test (assumed values)"
Large model    one copy on 4 GPUs    8 requests/s      70 GB of weights
Small model    one copy on 1 GPU    30 requests/s       8 GB of weights

              Large        Small
Morning       6 /s         70 /s
Evening       2 /s        110 /s
```

### Three ways to share
| Option | Morning | Evening | Problem |
|---|---|---|---|
| **Fixed groups:** 4 + 4 | Large 75% busy, small 58% | Large 25%, small **92%** | The evening is too full on one side, while the other side is idle |
| **Load on demand** | - | - | About 20 s to load the large model. See below |
| **Side by side:** a small copy *also* on the large model's GPUs | As fixed | Small spreads over more GPUs, about 65% | The two slow down each other, so it needs a limit |

### Why loading on demand fails
```text file="Requests alternate: large, small, large, small"
Load large 20 s, work 1 s, load small 3 s, work 1 s, load large 20 s ...
Useful work: 2 of 25 seconds = 8%
```
Loading only pays when a model stays for a long time. Say loading may cost at most 5% of the time, and the model needs 20 s to load. Then it must stay for at least 20 / 0.05 = 400 s. That is about 7 minutes. So move models by the hour, on a forecast. Never move them per request.

### The choice
@steps
1. The large model runs on GPUs 0 to 3, and the small one on GPUs 4 to 7. Each model has its own queue. Two models can never be in the same batch.
2. The small model is *also* loaded on GPUs 0 to 3. Its 8 GB per GPU fit beside the large model's 17.5 GB.
3. Small requests go there only if their own group is above 80%, and only while the large model meets its token speed.
4. If the large model gets slower than its target, the small copy stops at once and finishes nothing new.
@end

**What we give up:** 32 GB of the memory for KV cache on the large model's GPUs. There are 208 GB, and we use only a third of it. So this does not hurt.

### One GPU of the eight dies
**If GPU 5 dies,** the small model has three GPUs left. They can do 90 requests per second. That is enough in the morning. In the evening, the extra copies on GPUs 0 to 3 help.

**If GPU 2 dies,** the *whole* large model stops, because it needs all four. Then GPU 4 leaves the small model and takes the place of GPU 2. Loading takes about 20 seconds. The small model keeps three GPUs, plus the free space on GPUs 0, 1 and 3.

Which model should suffer first? That is a business decision. Ask for it before it happens.

@live The interviewer pushes on many models
I: And if I have 200 models? Each customer has a slightly tuned version.
Y: If they are 200 really different models, they do not fit on 8 GPUs. We would load models all day. But "slightly tuned" usually means LoRA adapters: small additions to the same base model. Then I load the base model once. The adapters are often under 1 GB each, so I keep them in CPU memory. Requests with different adapters can even be in the same batch.
I: One of them is used once a day.
Y: Then its first request waits about a second until the adapter is loaded. I would tell the customer. For a full model it would be 20 seconds or more, so I would offer that only for batch work.
N: The candidate first asked what "different" means. That turned an impossible problem into an easy one.
@end

## 12. Deep dive: adding replicas takes minutes {extra|2}
A web server starts in a second. A model replica needs much more: a free GPU server, the container, 70 GB of weights and a warm-up. That takes 2 to 10 minutes. By then the traffic peak is often over.

- **Scale on the right signal.** Use waiting tokens and free KV memory. GPU utilization is near 100% even at half load.
- **Scale early.** Daily traffic repeats, so follow the forecast and correct it with live signals.
- **Use the batch replicas as a reserve.** They already have the model in memory, so they can help within seconds. This is why the 20% of work that can wait is so valuable.
- **Make starting faster.** Keep weights on local disks. See [Case 6](#case-weights).

### The release that was fast and wrong
@story All dashboards are green
On Tuesday a new engine version goes to all replicas. Speed improves by 12%. On Wednesday a customer writes: "Your model has become stupid. It ignores our instructions." No errors, no alarms.
@end

The reason was the **chat template**. This is the text that marks where the system message ends and the user's message begins. The new version used a slightly different marker. The model still wrote good sentences, but it no longer knew which part was the instruction.

| What would have caught it | When |
|---|---|
| 200 fixed prompts with known good answers, compared between old and new | Before the release |
| Compare the exact tokens that both versions send to the model | Before the release, in seconds |
| 1% of traffic for an hour, with quality measured, not only speed | During the release |
| A rise in user corrections and repeated questions | After it, within hours |

Tell a story like this when they ask how you release a new version. It shows that you know the special danger of language models: when they fail, the text still looks good.

```text file="A normal weekday: what the forecast does (100 = the load at 09:00)"
Time       Load      Replicas by live signal only        Replicas by forecast + signal
17:30      100       100                                 100
17:45      110       100  (alarm at 17:46)               130  (ordered at 17:35, because it is a weekday)
18:00      130       110  (first ones are ready)         145
18:15      145       125   <- too few, users wait        150
18:30      150       150                                 150
```
Without the forecast, the new replicas always arrive ten minutes too late. The live signal is for surprises, the forecast is for every normal day. And surprises are rarer than people think.

## Deep dive: batch jobs {extra|3}
A customer uploads a file with 500,000 requests and wants the results tomorrow. This needs a different design. Nobody is waiting at the screen, but no request may get lost.

@steps
1. **Upload.** The file goes to object storage, directly from the customer. The API only stores a job: id, path, state.
2. **Split.** A worker cuts it into 500 tasks of 1,000 lines and writes them to a table. The table is the progress.
3. **Run.** Each batch replica takes one task and holds it for 10 minutes. If it needs longer, it asks for more time. It sends lines to the engine whenever there is a free place.
4. **Save.** The results of each task go into one file with the name of the task. If a task runs twice, the second file replaces the first. So no result appears twice.
5. **Finish.** When all tasks are done, the parts are joined and the customer is told. Lines that failed twice go to a separate error file. One bad line never fails the job.
@end

```text file="How long does it take?"
One replica does about 8.6 requests per second when it is fully busy
40 batch replicas x 8.6 = 344 per second      500,000 / 344 = 24 minutes, if nobody interrupts
On a match night the replicas are taken away. The leases run out, and the tasks wait. Nothing is lost.
```
Batch replicas can be 100% busy, not only 70%, because nobody minds a queue here. That is why batch work can be cheaper for the customer.

## Deep dive: a second region {extra|3}
**First ask what it is for.** Shorter distance to users, or surviving the loss of a region? The second one costs much more.

```text file="Surviving the loss of one of two regions, at 1,000 requests per second"
Normal           500 per region. Needs 83 replicas each at 70%.
One is lost      1,000 arrive at one region. 83 replicas can do 715 at the very most.
With reserve     100 live + 20 batch replicas per region: 120 x 8.6 = 1,034. Just enough, at 100% busy.
But              the arriving users have no cached prompts here, so reading costs more for some minutes.
                 Expect to refuse 10 to 20% at first.
```
So "we have two regions" does not mean "we survive if one is lost". Either you pay for more reserve, or you decide in advance which requests you will not serve.

| State | Across regions |
|---|---|
| Keys and customer settings | Copied everywhere, a few seconds late |
| Token limits | Split: each region gets its share and adjusts it every minute. A global counter would add 100 ms or more to each request |
| Prompt cache, open streams | Not copied. A lost region means a new start for its open answers |
| Batch jobs | Stay in their region |

Users stay in one region for a whole conversation, because their cache is there.

## Deep dive: abuse {extra|2}
| Attack | What it looks like | Defence |
|---|---|---|
| Expensive requests on purpose | Many 100,000-token prompts with 1-token answers | Limits in tokens and in *running* requests, not in requests per minute |
| Stolen key | A quiet customer suddenly uses 50 times more, from new places | Spending limit per key, alarm on sudden change, keys that can be replaced in seconds |
| Copying the model through its answers | Millions of varied prompts from many accounts | Limits per account, detection across accounts, terms of use. It can be made expensive, not impossible |
| Guessing other customers' prompts by timing | Same prompt start, small variations, measuring the first token | Cache per customer |
| Making the engine crash | Unusual inputs at the limits | Check lengths and characters at the gateway, count crashes per request |

@live The interviewer pushes on abuse
I: How do you notice that somebody copies your model?
Y: Single requests look normal. The pattern does not: 40 accounts, created in the same week, each just under the limit, 24 hours a day, prompts that cover every possible topic evenly. Real customers have *their* topic and sleep at night. I compare the spread of topics for each account and look for groups that pay from the same place.
I: And then?
Y: Not a block at once. First I look if it is an honest customer, for example a company that tests models. If not, the terms of use forbid it, and the accounts are closed together. Closing them one by one only teaches the other side what we look for.
N: "All together, not one by one" is a small sentence with much experience behind it.
@end

## 13. Quality, safety and cost {must|2}
**Is the output still right?** A change in serving can make the answers worse without any error message. Examples are a new engine version, 8-bit weights or a wrong chat template. So before each release, run a fixed set of prompts on the old and the new version, and compare. In production, run a small set on every replica each hour. One faulty GPU can write nonsense, and this is how you find it.

**Safety.** Check the input while the request waits in the queue, so it costs no extra time. Check the output in small pieces before the user sees them. Do not log prompts by default, because they contain customer data. Keep a separate cache for each customer.

**Dashboard.** Four numbers show most problems:

| Number | Why |
|---|---|
| First-token p95, by prompt length | What users feel |
| Time per token p95 | Batch too large, or slow hardware |
| Cached share | A fall means a capacity loss |
| Cost per million tokens | The business view of everything above |

## Your turn: review this design {must|10}
Anthropic is reported to ask this format as well: you get a design written by a colleague, and you say what you would change. I wrote the one below for practice, and it has ten problems. Read it, write down what you find, sort your list by damage, and only then open the answers.

```text file="Design proposal: Inference service v1, by a junior colleague"
 1.  Goal: serve our 70B model to customers. Average latency under 2 seconds.
 2.  API servers put each request into one Redis list. GPU workers take from it.
 3.  A worker waits until it has 32 requests, then runs them until all 32 are finished.
 4.  Prompts are padded to the longest one in the batch.
 5.  Results go to PostgreSQL. API servers check every 500 ms whether theirs is ready.
 6.  Each customer may send 100 requests per minute.
 7.  If a worker crashes, the request is put back into the list and tried again.
 8.  Kubernetes adds workers when GPU utilization is above 80%.
 9.  Full prompts and answers are logged for debugging.
10.  New model versions: replace the file and restart all workers at night.
```

@q Line 1: what is wrong with the goal?
The average hides the users with bad luck. And one number is not enough for an answer that appears word by word. Ask for two times at p95, first token and time per token, for each prompt length. Also, an answer with 1,000 tokens can never be finished in 2 seconds here. So the goal is impossible from the first day.
@end
@q Line 2: what happens when a worker takes a request and dies?
A simple list forgets a request as soon as a worker takes it. If the worker dies, the request is gone, and the user waits for nothing. Use a queue that gives requests out only for a limited time, or let the API server keep the request. Line 7 promises to try again, but with line 2 that is not possible.
@end
@q Line 3: find two separate problems.
First, it waits for 32 requests. At 3 in the morning, that can take minutes. Second, it runs until all 32 are finished. One long answer keeps 31 places empty. Continuous batching solves both problems. **This is the most expensive line**, because it can waste two thirds of the GPU time.
@end
@q Line 4: why is padding a problem?
Say one prompt has 16,000 tokens and 31 are short. Then all 31 are filled up to 16,000 with empty tokens, and these cost memory and time. Modern engines do not need this. So the author may be planning to write an own engine. Ask why.
@end
@q Line 5: what does polling cost?
It adds 250 ms on average, and streaming is impossible, because the user sees nothing until the end. With 11,000 waiting requests, the database also gets 22,000 questions per second, and the answer is almost always "not yet". Send the tokens back over the open connection.
@end
@q Line 6: which customer gets around this limit?
A customer who sends 100 requests with 100,000 tokens each. That is 10 million tokens in one minute. Another customer sends 100 short questions and reaches the same limit. So count tokens, not requests.
@end
@q Line 7: how can this line take down everything?
One request crashes a worker. It goes back into the list, and the next worker takes it and crashes too. This continues until all are down. So count the tries, stop after two, and put the request aside. **This is the most dangerous line**, although it looks like good work.
@end
@q Line 8: why will this scaling not work?
GPU utilization is almost always above 80%, even with few users. So the system adds workers until the maximum and never goes back. Look at the waiting tokens and the free KV memory instead. And a new worker needs minutes to start, so it does not help against a sudden peak.
@end
@q Line 9: who will object?
Customers, and your legal team. Prompts contain personal data and company secrets. Log ids, lengths and times. Store text only with permission, for a short time, with limited access.
@end
@q Line 10: name three things that go wrong.
First, all workers restart together, so nobody is served. Second, a bad version reaches everybody at once, without any test. Third, the old file is gone, so you cannot go back quickly. Release in small groups, and keep the old version on disk.
@end

### How to give the review
What you say first matters as much as what you find.

@say
"The structure is reasonable, and a queue in front of the GPUs is the right idea. Three things I would change before we build. First, line 7 can take down all servers with one bad request. Second, line 3 wastes most of our GPU time. Third, polling makes streaming impossible, and I think customers expect that. The limits, scaling and logging I would fix before launch, and I am happy to do them with you. One question: line 4 sounds as if we write our own engine. Is there a reason not to use an existing one?"
@end

This review begins with something good. It names the most dangerous problems first, not the first line first. It says what must change before building, and what can wait until the launch. And it asks a question before it judges, because the author may know something that you do not.

## Decision log {must|2}
Close the design with the choices, not with the boxes. This table is also the best thing to revise from.

| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Batching | Continuous, with prompt chunks | Answers differ in length, and long prompts must not freeze others | Long prompts pass a third of the tokens |
| Weights | 8-bit | Half the memory to read, more room for users | The evaluation set shows a real loss |
| Replica size | 4 GPUs | Fits, with room for 200+ users, and a failure is small | Customers need faster tokens |
| Routing | Cached tokens minus waiting tokens | Both are counted in tokens, so they can be compared | The cached share is under 20% |
| Limits | Tokens per minute | Requests differ 100 times in cost | - |
| Overload | Reject at 0.5 s of expected wait | Late answers are wasted work | Customers prefer waiting: offer a queue option |
| Broken streams | Continue on another replica | The text is in the buffer already | - |
| Engine | Use an existing one | Not our advantage | We control a very large group of servers |

## Rolling it out {extra|1}
@steps
1. **First version.** One region, one model, gateway, simple routing by waiting tokens, streaming, limits. Measure real prompt lengths. They will differ from the assumptions.
2. **Then efficiency.** Cache-aware routing, prompt chunks, the batch class. Measure each change alone.
3. **Then reliability.** Continuing broken streams, automatic replacement of slow GPUs, practice failures during working hours.
4. **Then growth.** Second region, more models, separate prefill GPUs if the numbers ask for them.
@end

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Targets | "I assume 2,000 tokens in and 300 out. Is that close?" |
| 5 to 10 | Tokens, replicas, GPUs | "Time on the GPU is the limit, not memory" |
| 10 to 18 | Six boxes and one request through them | "The router is where the difficult decisions are" |
| 18 to 35 | Long prompts, routing, overload | Options, choice, what I give up |
| 35 to 40 | Dead GPU, slow GPU, bad release | "The user sees a pause, not an error" |
| 40 to 45 | Decision log | "With more time I would look at a second region" |

## 14. Follow-up questions {extra|6}
@q A customer complains that answers are slower since yesterday. The dashboard looks normal. What now?
The average of all customers hides one customer. So look only at this one. Split the time into queue, prefill and decode. Compare the prompt length and the cached share with last week. Often the reason is on their side: they changed the system prompt, so the cache no longer works, or their prompts became longer. If only some requests are slow, look for one slow replica. If all of them wait in the queue, check whether they reached their limit.
@end
@q Why not let Kubernetes balance and scale this like any other service?
Kubernetes can run the containers. But it counts connections, and here one connection can cost 100 times more than another. It also scales by CPU use, which says nothing about a GPU. So we use Kubernetes to start and restart things. The router and the rule for scaling are our own.
@end
@q Can you guarantee the same output for the same input?
Almost, but not completely. Set the temperature to 0 and do not change the version. Small differences can still appear, because the exact numbers depend on which other requests are in the batch. You can avoid this with special settings, but then everything is slower. Offer it only to customers who really need it.
@end
@q How would you handle a request with 100,000 input tokens?
It needs 33 GB of KV memory. Reading it takes at least 4.4 seconds on a free replica, and closer to 9, because very long prompts also need much more work to [compare all tokens](#llm-basics). So read it in chunks, and allow only one or two such requests per replica. If there are many of them, give them their own small group. Tell the customer two things: the first word comes later for long prompts, and a second question on the same document is fast, because it is in the cache.
@end
@q How would you cut the cost by half?
In this order. First, fix the order of the prompts, so that more comes from the cache. Second, move work that can wait into quiet hours. Third, send easy requests to a smaller model, if the customer agrees and the quality is measured. Fourth, try speculative decoding when the load is low. Fifth, test newer GPUs and compare the cost per token, not the price per hour. Do one at a time, because each step changes the load for the next.
@end

## 15. How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Batching | Collects requests with a time window | Continuous batching, and shows that the window does not help | Links batch size to the token-speed target and to cost |
| Capacity | "Autoscale the GPUs" | Tokens to replicas to GPUs, and names the limit | Shows what each lever is worth in GPUs and in dollars |
| Overload | A bigger queue | Token limits, fair queue, early rejection | Agrees with product on what degrades first, and for whom |
| Failures | Retry on another server | Continues the stream from the buffer | Also stops poison prompts, plans regional loss, tests both |
| Scope | Builds everything | Uses an existing engine | Says what should not be built this year |

@keys Remember these five
- Solve the simple batcher first, then say what an LLM changes.
- Work in tokens, never in requests.
- The router is where most of the design lives: cache, load and fairness.
- Reject early when you cannot meet the deadline.
- Starting a replica takes minutes, so spare capacity must already be warm.
@end
