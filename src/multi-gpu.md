group: Concepts: serving
title: Models across many GPUs
lead: What to do when one machine is too small or too slow. There are four ways, and each solves a different problem.
---
<!--use-->

**Used in case [4](#case-gpu-scheduler).** Also helpful for [1](#case-inference), [18](#case-training). This case has a short version of what you need, so this page is optional for it.

<!--/use-->

## Four ways to use more GPUs {must}
@flow Which split solves which problem. Click a box.
col: q|What is the problem?|start here|bx|Name the limit first: memory, speed for one user, total traffic, or long prompts hurting token speed.
col: a|Copies|more traffic|t|Run the same model several times. No communication between copies. Always the first way to scale. ;; b|Split each layer|too big or too slow|b|Tensor parallelism: each GPU holds a slice of every layer. ;; c|Split by layers|bigger than one server|a|Pipeline parallelism: each server holds some of the layers. ;; d|Split by phase|long prompts|r|Some GPUs only read prompts, others only write answers.
edge: q>a, q>b, q>c, q>d
@end

### 1. Copies (replicas)
Two copies serve twice the traffic. Each user gets the same speed as before. Copies fail independently, which is good for reliability.

### 2. Split each layer (tensor parallelism)
A model is built in layers, one after another. Here, 4 GPUs share every layer, and each holds a quarter of it. Each GPU calculates its part. Then they put their results together, twice in each layer. All four work at the same time, so a step is almost 4 times faster.

But the GPUs must talk to each other very often. With 80 layers, that is 160 times for each step. This is only fast if they sit in the same server, where the connection between them is very quick. So keep this split **inside one server**.

#### What "combine results" means
Take a very small layer: 4 numbers in, 4 numbers out, and two GPUs.

```text file="One layer split over two GPUs"
GPU 0 holds the left half of the weights,  GPU 1 the right half.

GPU 0 computes     [ 3,  1, 4,  2 ]      its part of all four outputs
GPU 1 computes     [ 2, -1, 0,  5 ]      its part of all four outputs
Add them           [ 5,  0, 4,  7 ]      both GPUs need this sum before the next layer
```
Neither half is useful alone, so nobody can continue before the sum arrives. Adding up the parts of all GPUs and giving everyone the result is called an **all-reduce**. It happens twice per layer.

#### What it costs, inside and between servers
```text file="Rough data and time per step, 70B model, 4 GPUs"
                                     Inside one server     Between servers
                                     (about 450 GB/s       (400 Gb/s = 50 GB/s)
                                      in each direction)
One decode step, 96 users                 0.8 ms                 7.5 ms       a step takes 20 ms
Reading a 2,000-token prompt               17 ms                 157 ms       reading takes 88 ms

On top, each of the 160 exchanges has a small start delay, which is larger between servers.
```
Between servers, decode becomes about 40% slower, and reading a prompt takes more than twice as long. That is what "keep it inside one server" means in numbers.

### 3. Split by layers (pipeline parallelism)
Here, server A holds layers 1 to 40, and server B holds layers 41 to 80. A does its part and sends the result to B. That is only one small message per step, so a normal network is fast enough.

This does **not** make the answer faster, because each word still goes through all the layers, one after another. But it lets you run a model that is too big for one server.

```text file="Example: a 405B model in 16-bit, 810 GB of weights"
One 8-GPU server has 640 GB. It does not fit.

Option A   two servers: tensor split over 8 GPUs, pipeline split over the 2 servers
Option B   8-bit weights: 405 GB on one server, about 150 GB left for users

Option B is simpler and faster. Try it first, and check quality on your evaluation set.
```

#### The empty half, and how to fill it
There is a problem that many people forget. While B works, A has nothing to do.

```text file="Two servers, each needs 25 ms for its half of the layers"
One group of users
Time       0-25     25-50    50-75    75-100
Server A   step 1   empty    step 2   empty
Server B   empty    step 1   empty    step 2         both are used only half of the time

Two groups of users
Server A   group 1  group 2  group 1  group 2
Server B   (start)  group 1  group 2  group 1        both are always busy
```
With two groups, the two servers write twice as many tokens. But each user still gets a new token only every 50 ms. So splitting by layers gives you **room and total output, never speed for one user**. And you need enough users to fill both groups. At night, half of the money is wasted again.

#### Which connection for which split?
| Connection | Speed in each direction | Good for |
|---|---|---|
| Between GPUs in one server | 450 GB/s | Splitting each layer |
| Fast network between servers, 400 Gb/s | 50 GB/s | Splitting by layers, sending the KV cache |
| Normal network, 25 Gb/s | 3 GB/s | Requests and answers. Nothing between GPUs |

### 4. Split by phase (separate prefill and decode)
Prefill needs calculation. Decode needs memory speed. When they share a GPU, they slow each other down. So you can separate them. One group of GPUs only reads prompts. It sends the KV cache over the network. A second group writes the answers. The technical word for this is **disaggregation**.

```text file="Example: is moving the KV cache too slow?"
2,000 tokens x 0.33 MB = 655 MB
Over a 400 Gb/s network (50 GB/s)     13 ms
Over a 100 Gb/s network (12.5 GB/s)   52 ms
Prefill itself                        88 ms

On a fast network the move is cheap. On a slow one it adds more than half of the prefill time.
```

| | Shared GPUs with chunked prefill | Separate groups |
|---|---|---|
| Token speed | Slightly uneven | Very steady |
| Operation | One group of servers | Two groups to balance, plus a fast network |
| When the traffic mix changes | Adapts by itself | One group can sit idle |
| Best for | Most services | Large scale, long prompts, strict token speed |

#### How to size the two groups
Separate groups must be balanced for your traffic, and traffic changes.

```text file="Our service: 53 replicas' worth of reading, 63 of writing"
Monday       53 reading + 63 writing, plus headroom       = 76 + 90 replicas. Both groups about 70% busy.
Tuesday      a customer starts to send long documents, reading doubles to 106
             reading group:  106 needed, 76 present       -> a queue, first tokens take seconds
             writing group:  63 needed, 90 present        -> 30% idle
Shared fleet on Tuesday:   169 needed, 166 present        -> tight, but no idle GPUs beside a queue
```
Shared servers are just as full on Tuesday, but they adapt by themselves. So if you separate, you also need a way to move replicas from one group to the other within minutes. Say that before the interviewer asks.

@live The interviewer pushes on separation
I: A blog says that separating prefill and decode gives 7 times more. Why would you not start there?
Y: That result counts requests that meet strict limits for both first token and token speed, compared with older shared systems. Our limit is 50 ms per token, and chunked prefill already meets it with 43. So most of that gain is not available to us.
I: When would you change your mind?
Y: Two signs. The p95 per token goes above 50 ms although the chunk size is small. Or a customer pays for very steady speed, for example live coding. Then I would separate only for that traffic.
N: The candidate knows what the famous number measured. Quoting a result without its conditions is a common way to lose a senior rating.
@end

@say
"I scale with copies first. I split a layer across GPUs only inside one server, because it needs the fast link. I split by layers only if the model does not fit in one server. Separate prefill and decode groups come last, when long prompts slow down token speed and chunked prefill is no longer enough."
@end

@html
<div id="lvUI"></div>
@end

## A decision from start to finish {must}
@story Your company wants to serve a 405B model
You have servers with 8 H100 GPUs each. The product team expects 50 requests per second, 3,000 tokens in, 500 out, and wants at least 25 tokens per second for each user.
@end

@steps
1. **Does it fit?** In 16 bits the weights need 810 GB, and a server has 640. In 8 bits they need 405 GB. So 8 bits, one server per replica, if the quality test agrees.
2. **What is left for users?** 640 x 90% - 405 - 20 for the engine = 151 GB. This model has 126 layers and the same heads as the 70B one, so a token costs 126 / 80 x 0.33 = 0.52 MB. A user with 3,250 tokens holds 1.7 GB. So at most 89 users fit.
3. **How fast is a step?** Eight GPUs read about 16 TB per second. Weights 405 GB, plus 60 users x 1.7 GB = 507 GB, is 31 ms. With about 5 ms of overhead for the larger group it is 36 ms. That is 28 tokens per second for each user. The target is met with 60 users, but not with many more.
4. **How many replicas?** Writing: 50 x 500 = 25,000 tokens per second. One replica writes 60 / 0.036 = 1,670. So 15 for writing. Reading: 150,000 tokens per second, at about 7,800 per replica, is 19. Together 34, with 70% use 49 replicas, or 392 GPUs.
5. **What would you say next?** "Reading is the larger half, so I ask what the 3,000 tokens are. If 2,000 of them are shared instructions, caching removes most of that, and the number of servers falls by about 18 replicas."
@end
The same five steps work for any model. Practise them until you can do them in five minutes.

## How many GPUs for one replica? {must}
The weights need at least one GPU. But is one replica of 8 better than two of 4? Here are the numbers for our 70B model.

| GPUs per replica | Memory for users | Users | Time per token | Tokens/s for each GPU |
|---|---|---|---|---|
| 2 | 69 GB | 96 | 37 ms | 1,300 |
| 4 | 208 GB | 192 | 29 ms | 1,630 |
| 8 | 486 GB | 384 | 28 ms | 1,700 |

All rows have 48 users per GPU, 2,150 tokens per user, and no long prompts at the same time. The time for sending data between the GPUs is estimated.

@steps
1. **From 2 to 4 GPUs is a clear win.** With 2, every step reads the 70 GB for only 96 users, and the memory is completely full. One longer chat, and somebody has to pause.
2. **From 4 to 8 changes little.** The weights are read once for more users, which helps. But eight GPUs exchange more data, which costs almost the same time.
3. **So other reasons decide.** Long chats need the 486 GB. Few users who want very fast text need 8 GPUs, because each step is shorter. For normal chats, 4 GPUs are better: when one GPU fails, you lose 4 GPUs of work and not 8.
@end

@live The interviewer pushes on the size
I: Why 4 GPUs for each replica? A model of 70 GB fits on 2.
Y: It fits, but only 69 GB are left for users. That is exactly 97 chats of our average length, with no reserve. With 4 GPUs I have 208 GB, and each GPU writes about 25% more tokens.
I: By that logic, 8 is even better.
Y: Only a little: 1,700 tokens per GPU against 1,630. For that I would lose 8 GPUs when one fails, and I need 384 users at the same time to fill it. At night I do not have them.
I: When would you change to 8?
Y: When chats become much longer. At 16,000 tokens per user, 4 GPUs have room for only 39 users, and 8 GPUs for 92.
N: The candidate used the same three things each time: memory, tokens per GPU, and what is lost in a failure. The last answer named a number that would change the decision.
@end

## How the KV cache travels {extra}
If reading and writing run on different GPUs, the notes must be moved. Done badly, the user waits for the whole copy. Done well, the user waits almost nothing.

```text file="A 2,000-token prompt, network with 50 GB/s"
Simple way
  0 ms      read the prompt, all 80 layers
 88 ms      start sending 655 MB
101 ms      everything has arrived, writing can start

Layer by layer
  0 ms      start reading
  1 ms      layer 1 is finished, so send its notes while layer 2 is being read
 88 ms      reading ends, and almost everything has already arrived
 89 ms      writing can start
```
Each layer's notes are complete as soon as this layer is done, and they never change. So you can send them early. The same trick works for copying to CPU memory.

Two rules follow. First, the writing machine must have **free memory before the reading starts**. If not, the notes arrive and nobody can take them. So the router reserves a place on both sides first. Second, the reading machine keeps the notes until the other side says "received". If the writing machine dies in between, another one can take over.

## Mixture of experts {must}
Many large models are a **mixture of experts**. In each layer there are many small networks, called experts, and each token uses only a few of them. We take a model with 600 billion weights, of which one token uses 40 billion.

@flow What happens to one token in one layer. Click a box.
col: a|Attention|as always|b|The token looks at the earlier tokens. This part is the same as in a normal model.
col: b|Choose|a small network|a|It gives every expert a score for this token, and takes the best ones. This was learned in training. Nobody writes rules for it.
col: c1|Expert 3|on GPU 1|t|Works on this token. ;; c2|Expert 6|on GPU 2|t|Works on this token at the same time. ;; c3|Other experts|not used now|bx|They do nothing for this token. But they must be in memory, because the next token may need them.
col: d|Add up|one result|r|The results are added, and the token goes to the next layer.
edge: a>b, b>c1, b>c2, c1>d, c2>d
@end

### Why it needs many users
Look at what must be read from memory in each step. We use one server with 8 H200 GPUs, because 600 GB in 8 bits do not fit into 8 H100.

| Users in the batch | Weights read per step | Time for that | For each user |
|---|---|---|---|
| 1 | 40 GB | 1.7 ms | 40 GB |
| 8 | 255 GB | 11 ms | 32 GB |
| 64 | 593 GB | 26 ms | 9 GB |
| 256 | 600 GB | 26 ms | 2 GB |

With one user, the model is as fast as a small one. With 64 users, almost every expert is needed by somebody, so nearly everything is read. After that, more users cost almost nothing. So this kind of model is **cheap in a very busy service and expensive in a quiet one**. (The numbers assume that every expert is chosen equally often. The KV cache comes on top.)

| | Normal model, 600B | Mixture of experts, 600B with 40B used |
|---|---|---|
| Memory for weights | 600 GB | 600 GB |
| Reading prompts | Slow, all weights calculate | 15 times less calculation |
| Writing, few users | Very slow | Fast |
| Writing, many users | Slow | Same reading as the normal model, much less calculation |

### The popular expert
Experts are placed on different GPUs. All GPUs must finish before the next layer starts.

```text file="One layer, 96 tokens, 8 GPUs"
                 GPU 1   2   3   4   5   6   7   8
Even             12     12  12  12  12  12  12  12     the slowest has 12, so the layer takes 12 units
Real life         9     11  24   8  10  13  12   9     the slowest has 24, so the layer takes twice as long
```
Seven GPUs wait for number 3. If all users suddenly write about the same topic, or in the same language, this gets worse. There are three answers:

- **Copy the popular experts** to a second GPU, and share their tokens.
- **Move experts** from time to time, so that popular and unpopular ones are together. Use the counts of the last hours.
- **Larger batches.** With more tokens, the differences become smaller.

@live The interviewer pushes on experts
I: Only 40 of 600 billion weights are used. So I need only 40 GB of GPU memory?
Y: No, all 600. The next token can choose any expert. If it is on disk, everybody waits.
I: Then what do I gain?
Y: Calculation. Reading a prompt needs 15 times less work than a normal model of this size. And with many users, the reading from memory is shared by all of them.
I: We have a small internal tool with five users. Is it a good choice?
Y: Probably not. I would need a server with 8 GPUs for five people. A normal model with 70 billion weights fits on much less. I would only take the large one if a test shows that its answers are clearly better, or I would use it through an API, where others fill the batch.
N: The candidate separated three things that people mix up: memory, calculation and reading. Then they looked at the number of users before saying yes.
@end

## When one GPU of the group fails {must}
A replica that is split over 8 GPUs works only if all 8 work. Suppose one GPU has a problem once in 5 years, which sounds rare.

```text file="How often does something fail?"
One GPU                      once in 5 years
One replica with 8 GPUs      once in 7.5 months
49 replicas, 392 GPUs        once in 5 days
```
So in a large service, a failure is a normal event. You do not ask *if*, but *what happens then*.

| Time | What happens |
|---|---|
| 0 s | GPU 5 of replica 17 has a memory error |
| 0 to 20 s | The other 7 GPUs wait. 60 users see no new text |
| 20 s | The test prompt has failed twice. The router stops sending users to this replica |
| 21 s | The 60 answers move to other replicas, which read the chats again. The text continues |
| 25 s | A spare server starts loading. The weights are already on its disk |
| 2 min | The spare server passes the test prompt and gets users |
| Next day | The broken server is tested, repaired or replaced |

**How many spare servers?** If a repair takes one day, on average 0.2 servers are broken at any time.

| Spare servers | Chance that this is not enough |
|---|---|
| 0 | 19% |
| 1 | 2% |
| 2 | 0.1% |

One spare is good, two are very safe. They are not wasted: until they are needed, they do batch work. Plan spare *servers*, not spare GPUs, because one free GPU in another server cannot join the group.

This is also a reason against very large groups. With 16 GPUs in one replica, each failure stops twice as many users.

## What goes wrong in production {must}
| What you see | Likely cause | What you do |
|---|---|---|
| One replica is slower than all others | One slow or hot GPU. All others wait for it in every step | Compare the speed of each GPU. Remove the server, then repair it |
| A replica hangs, all GPUs show 100% | One process died, and the others wait for its data | A time limit for every exchange. If it is reached, restart the whole replica |
| First word slow after a change in traffic | The reading group is full, the writing group is not | Move replicas from one group to the other |
| Works in the test, slow in production | The GPUs of one replica are in different servers | Ask the scheduler for GPUs in the same server |

@story An invented incident: 100% busy and doing nothing
At 03:10 one of the four GPUs in a replica has a memory error, and its process stops. The other three wait for its part of the sum. While they wait, they check again and again if the data is there. So the dashboard shows 100% for all three. The health check asks "is the process alive?" and gets a yes. For 40 minutes, 96 users look at a text that does not continue.
@end

The lesson: **"busy" is not "working".** A health check must ask for work. Send a short test prompt every 10 seconds, and expect a token back within 2 seconds. If it fails twice, the router stops using this replica, moves its users to others, and restarts it.

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| More traffic | More copies | No data between copies, and failures stay small | Never |
| GPUs per copy | 4 for a 70B model in 8 bits | Enough memory, and good speed per GPU | Chats get much longer |
| Split a layer | Only inside one server | Between servers, sending takes longer than calculating | A much faster network |
| Model larger than a server | First try 8 bits, then split by layers | One server is simpler | The quality test fails |
| Separate reading and writing | Not at the start | Chunks already meet the target | Targets are missed, or prompts get long |

### Research and sources
@refs
1. Zhong et al., "DistServe", OSDI 2024. The authors placed prefill and decode on different GPUs and tested several models and applications under fixed limits for first-token time and token speed. Compared with the best systems of that time, it served up to 7.4 times more requests within the limits. Or it could keep limits that were up to 12.6 times stricter. The lesson: count only requests that meet the latency target. The comparison is older than some improvements to shared serving, so measure on your own traffic. [Paper](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We split the model over 8 GPUs, so we can serve 8 times more users."
The split makes one copy larger and faster. It does not serve 8 times more users than one GPU could, and two copies of 4 GPUs serve about as many users as one copy of 8. See the table "How many GPUs for one replica?" above.
@end
@q "With pipeline parallelism over two servers, each user gets tokens twice as fast."
No. A token still passes through all layers, one after another, plus one trip over the network. It allows larger models, not faster answers.
@end
@q "The model has 600B parameters but uses only 40B per token, so it needs little memory."
It needs little *calculation*. All 600B must be in memory, because the next token may use any of them.
@end

@q "The GPUs of this replica are 100% busy, so it must be healthy."
Waiting for another GPU also counts as busy. Ask the replica for a real token, and check that it comes in time.
@end

@q "We split the model by layers over two servers, and now each server is only half busy. The split was a mistake."
The split may be right, but the batch is wrong. Make two groups of users. While server B works on group 1, server A works on group 2.
@end

## Check yourself {extra}
@q One replica uses 4 GPUs. Would 8 GPUs per replica be better than two replicas of 4?
For the same number of users per GPU, both give about the same number of tokens. One replica of 8 has more memory for users, because the weights are stored once, and it can give a small number of users faster tokens. But a failure removes twice as much, and it needs twice the traffic to be full. Choose 8 if chats are long or token speed matters. Otherwise take two replicas of 4.
@end
@q Why not split layers across servers with tensor parallelism?
Each layer must combine partial results twice, which is 160 exchanges per step on an 80-layer model. Between servers, sending the data for one decode step takes about 7.5 ms, not 0.8. For a prompt of 2,000 tokens, sending takes longer than calculating. Splitting by layers needs only one small message per step, so that is the better cut between servers.
@end
