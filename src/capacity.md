group: Concepts: foundations
title: GPU and capacity math
lead: How many machines do you need? A pencil, a few simple numbers and five minutes are enough for a good answer.
meta: 1 simulator
---
<!--use-->

**Used in cases [1](#case-inference), [13](#case-multimodal).** Also helpful for [3](#case-chat), [4](#case-gpu-scheduler), [6](#case-weights), [11](#case-api). Each of these cases has a short version of what you need, so this page is optional for them.

<!--/use-->

## The question behind this page
The interviewer says: "We expect 1,000 requests per second. How many GPUs?" You do not need the exact answer. You need a method. It should give an answer that you can explain, and show what the limit is.

@html
<div id="lvUI"></div>
@end

## The machine {must}
These are the figures to remember for one NVIDIA H100 (SXM version), from the datasheet.

| What | Value | Why you need it |
|---|---|---|
| Memory | 80 GB | Weights and KV cache must fit |
| Memory speed | 3.35 TB/s | Limits decode |
| Calculation, 8-bit | 1,979 trillion operations/s | Limits prefill |
| Link between GPUs in one server | 900 GB/s | Splitting a model across GPUs |

The newer H200 has 141 GB at 4.8 TB/s with the same calculation speed. It helps decode and long contexts, and does not speed up prefill.

@note About the calculation figure
NVIDIA's table shows 3,958 for 8-bit, but that assumes *sparsity*, a trick that ordinary LLM serving does not use. Use half. Quoting the doubled figure is a common mistake.
@end

## Three formulas {must}
### 1. Do the weights fit?
```text file="Example: a 70B model"
bytes = parameters x bytes per parameter

16-bit   70 billion x 2 = 140 GB    needs at least 2 GPUs, with almost no room left
 8-bit   70 billion x 1 =  70 GB    fits on 1 GPU, with no room left for users
```
Weights that fit are not enough. Users' KV caches need the rest of the memory.

### 2. How much memory does each user hold?
Each token stores a key and a value in every layer of the model.

```text file="Example: KV cache per token, Llama 3.1 70B"
2 (key and value) x 80 layers x 8 KV heads x 128 numbers per head x 2 bytes
= 327,680 bytes = 0.33 MB per token

A user with 2,150 tokens holds 705 MB.
```

### 3. How fast is each phase?
```text file="Speed of one replica: 4 x H100, 8-bit weights"
Prefill   A token needs about 2 operations per parameter: 2 x 70 billion = 140 billion
          4 x 1,979 trillion x 40% (assumed) / 140 billion       = 22,600 tokens per second

Decode    One step reads the weights and every active user's KV cache
          (70 GB + 68 GB for 96 users) / 8 TB/s + 3 ms overhead  = 20 ms
          96 users x 1 token / 20 ms                             = 4,770 tokens per second
```
A **replica** is one full copy of the model with its GPUs. You scale by adding replicas.

The 40% and 60% efficiency figures are assumptions. Real values depend on the software, so measure them before you buy hardware.

## The method, from requests to GPUs {must}
@flow From traffic to a number of GPUs. Click a box.
col: a|Requests|per second, at peak|b|Use the peak, not the average. For a consumer product, peak is often 2 to 3 times the average.
col: b1|Tokens in|x prompt length|a|Subtract the share served from the prompt cache. Those tokens need no prefill. ;; b2|Tokens out|x answer length|a|Nothing can be subtracted here. Every output token is written.
col: c1|Prefill replicas|/ prefill speed|t|How many replicas would be busy only with reading prompts. ;; c2|Decode replicas|/ decode speed|t|How many would be busy only with writing answers.
col: d|Add, then headroom|/ 0.7|r|One replica does both jobs, so add them. Then divide by the target utilization. At 100% the queue grows without limit.
col: e|Check memory|KV must fit|bx|Users per replica x tokens each x KV per token must fit in the free memory. If not, memory is the limit, not time.
edge: a>b1, a>b2, b1>c1, b2>c2, c1>d, c2>d, d>e
@end

```text file="Worked through for 1,000 requests per second"
Prefill needs     1,000 x 2,000 x 60% not cached / 22,600    =  53 replicas
Decode needs      1,000 x 300 / 4,770                        =  63 replicas
With headroom     (53 + 63) / 0.70                           = 166 replicas = 662 GPUs
Memory            96 users x 2,150 tokens x 0.33 MB          =  68 GB of 208 GB free
Cost              662 x $2.50 per hour (assumed)             = $1,656 per hour
                  / 8,280 million tokens per hour            = $0.20 per million tokens at peak
```

Read the result aloud: "About 660 GPUs. Reading prompts and writing answers cost about the same. Memory is not the limit: we use 68 of 208 GB."

@live The interviewer checks if you understand your own sum
I: You added the replicas for reading and for writing. Why add? They run on the same GPUs.
Y: Exactly because they are the same GPUs. While a GPU reads a prompt, that time is not free for writing. If reading needs 53 replicas of time and writing needs 63, one replica cannot do both at once, so I need 116.
I: But reading is limited by calculation, and writing by memory speed. Could they not overlap?
Y: Partly, yes. When a step reads a chunk and writes tokens together, some of the work overlaps. So adding is the careful estimate, and a real system may be better. I would not promise that before a load test.
I: Then what is the best case?
Y: If they overlapped completely, the larger one would decide: 63 replicas, or 90 with headroom. The truth is between 90 and 166, and I plan with the safe number.
N: The candidate knew which way the method is wrong. An estimate that is wrong in a known direction is much more useful than an exact-looking one.
@end

## Where 1,000 per second comes from {must}
Interviewers often give users, not requests. Practise the step before the GPUs.

@story A food delivery app on a normal day
An app like Swiggy or Zomato adds a support assistant. Suppose 1.5 million chats a day, with 4 questions in each. These volumes are invented for practice.
@end

```text file="From chats to peak requests"
Requests per day    1.5 million x 4                     = 6 million
Average             6 million / 86,400 seconds          = 69 per second
But nobody orders at 4 in the morning. Lunch and dinner carry most of the day.
Peak                about 3 x the average               = 208 per second
Match night         a cricket final during dinner: 2 x a normal peak = about 420 per second
```
The three numbers answer three different questions. The **average** gives the monthly bill. The **normal peak** gives the number of servers you own. The **match night** decides what you do in an emergency: borrow, queue or reject.

@live The interviewer pushes on the peak
I: Why 3 times? You made that up.
Y: Yes, it is an assumption from the shape of the day. If most orders fall in two meal windows of about 3 hours, those 6 hours carry around 70% of the traffic. That alone is almost 3 times the average. I would replace it with the hourly order curve, which this company already has.
I: And if I tell you it is 6 times?
Y: Then I would not buy GPUs for 6 times. They would be idle 20 hours a day. I would own enough for about 3, and cover the rest with batch capacity, shorter answers and, at the very end, a waiting message.
N: The candidate admits the guess, shows where it comes from, and knows what changes if it is wrong. That is worth more than a correct number.
@end

## Which GPU, and which number format? {must}
The same method compares different machines. Change one input, do the sum again, and look at which of the two halves got smaller.

| Setup, 70B model | Reading | Writing | Replicas | GPUs |
|---|---|---|---|---|
| 4 x H100, 16-bit weights | 106 | 90 | 280 | 1,122 |
| **4 x H100, 8-bit weights** | **53** | **63** | **166** | **662** |
| 4 x H200, 8-bit weights | 53 | 47 | 143 | 570 |
| 2 x H200, 8-bit weights | 106 | 84 | 272 | 544 |

How to read this table:

1. **From 16 to 8 bits, both halves shrink.** The H100 calculates twice as fast in 8 bits, and there is only half as much to read from memory. This saves about 460 GPUs. No other change on this page saves so much.
2. **The H200 helps only with writing.** Its memory is faster, but it does not calculate faster. So 53 replicas for reading stay 53.
3. **Two H200 are enough for one replica,** because they have more memory. This saves a few more GPUs, but each user gets a new token every 27 ms, and before it was 20.

```text file="Is the H200 worth its price?"
662 H100 do the same work as 570 H200.     662 / 570 = 1.16
So the H200 is cheaper only if it costs less than 16% more per hour.
```
Say it like this: "I do not choose a GPU by its speed. I choose it by the cost for *our* mix of reading and writing."

## Own, rent, or fill the gaps? {extra}
The peak decides how many GPUs you need. But the peak lasts only a few hours.

```text file="One day: how busy the 662 GPUs are"
Hours    Load, as a share of the peak
  8       15%      night
  8       50%      day
  4       80%      lunch
  4      100%      dinner
Average    52%, so 7,700 GPU-hours a day are free
```

| Choice | Cost per day | What can go wrong |
|---|---|---|
| Own enough for the peak | 662 GPUs x 24 h x $2.50 = $39,700 | Half of it is not used |
| Own half, rent the rest at $4 | $19,900 + 2,118 GPU-hours x $4 = $28,300 | At dinner time, everybody wants to rent. Maybe you get nothing |
| Own enough, and sell the free hours as batch work | $39,700, minus what batch customers pay | You need batch customers, and jobs that can stop quickly |

The prices are assumed. The second row looks best on paper, but it depends on something you do not control. That is why large providers sell cheap batch processing: it pays for the machines that must be there at dinner time.

@live The finance director joins the interview
I: You use half of these GPUs on average. Give half of them back.
Y: Then dinner time fails, because at that hour we need all of them. But I agree that the free hours cost too much. So I would move work into the night: documents, summaries, tests. That is work we pay for today in other places.
I: And if there is no such work?
Y: Then we compare the prices. If we can rent GPUs reliably for four hours, I would own about half. I would first test for a month whether we really get them at 19:30.
I: What is the cheapest thing you would do on Monday?
Y: Raise the cached share. If it goes from 40% to 80%, we need about 200 GPUs less, and nobody has to buy or rent anything.
N: The candidate did not defend the number. They separated "needed at the peak" from "paid all day", and then offered something cheap.
@end

## How wrong can the answer be? {must}
Two inputs were assumed: how much of the memory speed (60%) and of the calculation (40%) we really get. Change them and see what happens to the 662 GPUs.

| | 30% of the calculation | 40% | 50% |
|---|---|---|---|
| **50% of the memory speed** | 825 | 724 | 663 |
| **60%** | 764 | **662** | 602 |
| **70%** | 720 | 619 | 558 |

So the honest answer is "between 550 and 830, and my best guess is 660". This is how you say it without sounding unsure:

@say
"My estimate is 660 GPUs. The two efficiency assumptions move it by about 25% either way. I would settle that with one load test on a single replica before ordering anything."
@end

### The load test that replaces the guess
@steps
1. Take one replica and **real prompts from your logs**, not one repeated prompt. Repeated prompts hit the cache and make the result look far too good.
2. Send traffic at a fixed rate, for example 2 requests per second. Do not wait for one answer before sending the next, because real users do not wait for each other.
3. Raise the rate in steps of 10 minutes. Note first-token and per-token p95 at each step.
4. Stop when a target breaks. The last good rate is the capacity of a replica.
5. Repeat with your longest 5% of prompts, since they decide the p95.
@end

```text file="Example result, invented"
Rate      First token p95    Per token p95
4 /s         0.21 s             24 ms
6 /s         0.38 s             31 ms
8 /s         0.95 s             41 ms     <- last rate inside both targets
9 /s         3.80 s             47 ms     the queue has started to grow
```
Notice the shape. From 8 to 9 the first-token time does not rise a little. It jumps. That is the edge of capacity, and it is why you plan at 70% of it.

## Why 70% and not 95% {must}
Many people answer "because of queues" and stop. The interviewer will ask: which queue? A replica is not one desk with one line. It has 96 places, and somebody leaves almost every tenth of a second.

I simulated a replica with 96 places, where each answer takes 11 seconds on average. First the users arrive evenly. Then the same number of users arrive in bursts: for 20 seconds of each minute twice as many as usual, and for 40 seconds half as many.

| Average load | Even arrivals, p95 wait | With bursts, p95 wait |
|---|---|---|
| 60% | 0 s | 1.4 s |
| 70% | 0 s | 4.6 s |
| 80% | 0 s | 8.4 s |
| 90% | 2.1 s | 12.9 s |

@steps
1. **With even arrivals, 80% is no problem.** With so many places, one becomes free all the time.
2. **With bursts, 70% on average means 140% for 20 seconds.** The queue grows, and it needs the quiet time to become empty again.
3. **So the average is not the problem. The short peaks are.** The more your traffic jumps, the more room you need.
@end

Why do we still plan with 70%, if this table shows a wait of 4.6 seconds? Because one replica does not get such bursts when the router spreads users over 166 replicas. Bursts of one customer are mixed with the quiet moments of others. What remains are bursts of *everybody*, such as the end of a cricket match, and for those we have batch replicas and the steps in [Case 1](#case-inference).

The 30% is also used for other things: a server that fails, a release, a router that is not perfect, and prompts that are longer than planned.

@live The interviewer pushes on the 70%
I: Everybody says 70%. Why not 60 or 85?
Y: 70 is my starting point, not a law. I look at how much the traffic changes within one minute. If the busiest ten seconds have 1.3 times the average, then 70% on average means about 90% in these seconds. That still works.
I: And if the busiest ten seconds have twice the average?
Y: Then 70% is too much for this product, and I have three choices: more replicas, batch work that stops at once, or a short queue with a clear limit.
I: What would let you go to 85%?
Y: Work that can wait. If 15% of the load is batch work, the live users only see 70%, and the GPUs are busy at 85%.
N: The candidate explained the rule with something that can be measured, the busiest ten seconds. "Best practice" would have been a weak answer.
@end

## Try it {extra}
@html
<div class="w"><header>Capacity calculator<small>70B model, 4 × H100 per replica, same formulas as above</small></header><div class="wb" id="capSim"></div></div>
@end
Three things to try:

1. Raise the cached share from 40% to 80%. Prefill falls to a third, with no new hardware.
2. Raise output tokens to 1,000. Decode now takes most of the time, and caching no longer helps much.
3. Raise input tokens to 16,000. The batch no longer fits in memory.

## What goes wrong in production {must}
@story An invented incident: the load test said 8, production gives 5
A team tests one replica. It serves 8 requests per second within the targets. They buy GPUs for 8. After the launch, the first word becomes slow at 5 requests per second, and nobody understands why. The machines are the same, and the model is the same.
@end

They compared the test with one day of real traffic:

| | Load test | Real traffic |
|---|---|---|
| Average prompt | 2,000 tokens | 2,100 tokens |
| Longest 5% of prompts | 2,400 tokens | 14,000 tokens |
| Found in the cache | 70%, because the same 500 prompts were repeated | 31% |
| Average answer | 300 tokens | 420 tokens |

The average prompt was almost right. The other three rows were wrong, and each one makes the replica slower. The fix is not a better formula. It is a better test: copy one real day, with real gaps between requests, and never repeat a prompt that users did not repeat.

| What you see | Likely cause | What you do |
|---|---|---|
| Fast in the test, slow in production | Test prompts were repeated or too equal | Test with a copy of real traffic |
| First word slow, text then fast | Not enough reading capacity | Cached share first, then replicas |
| Everything slow after a release | The cache is empty after the restart | Release in small groups, outside the peak |
| Some replicas out of memory, others half empty | A few very long prompts | Limit by tokens, and send long prompts to their own group |
| Enough GPUs on paper, but not at 19:30 | Replicas missing: broken, restarting, or in another region | Count only replicas that answer, and keep a few spare |

### How many spare replicas?
Plan for two things at the same time: one server fails, and one group is being updated.

```text file="166 replicas at the peak"
One server fails           8 GPUs            2 replicas gone
A release in groups of 5%                    8 replicas gone
Left                                       156 replicas, busy at 74% and not at 70%
```
That is fine. But losing 30% of the replicas, for example a whole building, means 100% use, and then the queue grows without end. So the 30% headroom covers daily accidents. It does not cover the loss of a data center. Say this openly, because it is a business decision.

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Unit of the estimate | Tokens in and tokens out, apart | They cost different things | Never |
| Target use | 70% at the peak | Room for bursts, failures and releases | You have batch work that can stop at once |
| Number format | 8 bits | Both halves shrink | The quality test fails |
| GPU type | Cost per token for our mix | A faster memory helps only with writing | Prices or prompt lengths change |
| Free hours | Batch work | The machines are paid for anyway | Renting is cheap *and* reliable |

### Research and sources
@refs
1. Pope et al., "Efficiently Scaling Transformer Inference", MLSys 2023. Google's authors built a simple model on paper to choose how to split a 540B-parameter model over many chips, and then measured it. With large batches, reading prompts used 76% of the possible calculation speed. With small batches and 8-bit weights, a token took 29 ms. What it means for you: simple formulas like the ones above are how experts start, too. And our 40% for reading is careful, because well-tuned systems can do better. [Paper](https://arxiv.org/abs/2211.05102)
2. NVIDIA, H100 and H200 datasheets, the source of the memory and calculation figures. [H100](https://www.nvidia.com/en-us/data-center/h100/), [H200](https://www.nvidia.com/en-us/data-center/h200/)
@end

## Little's law: how many users at once? {must}
**Little's law** is a simple rule. Multiply how many people arrive per second by how long each one stays. The result is how many are inside at the same time.

```text file="Example: streams open at the same time"
1,000 requests per second x 11 seconds each = 11,000 open streams

You need this number for connections, KV memory and rate limits.
```

@say
"I size it in tokens, not requests. Input tokens after caching, divided by prefill speed, gives one number of replicas. Output tokens divided by decode speed gives another. I add them, divide by 70% to leave room for bursts and failures, and then check that the KV caches fit in memory. The efficiency figures are assumptions I would replace with a load test."
@end

@warn Traps
- **Using averages.** Sizing for the average means failing every evening.
- **Forgetting the KV cache.** "70 GB fits on an 80 GB GPU" leaves room for almost no users.
- **One speed for all tokens.** Input and output tokens differ by about 5 times on this replica.
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "70 GB of weights and an 80 GB GPU: it fits, so one GPU per replica."
The engine keeps some memory for itself, about 10%. That leaves about 2 GB for users, which is roughly 6,000 tokens in total: three short chats.
@end
@q "We have 86 million requests a day. That is 1,000 per second, so we size for 1,000."
That is the average. The peak may be two or three times higher, and the night is almost empty. Size for the peak that you agreed to serve.
@end
@q "The benchmark says 20,000 tokens per second per GPU, so we need far fewer GPUs."
Ask which tokens, which prompt length and how many users. Input tokens are far cheaper than output tokens, a cached prompt is almost free, and a huge batch gives great throughput with slow answers for everyone.
@end
@q "At 70% utilization we waste 30% of our money."
The 30% is for bursts, failures and releases. In the simulation above, the same average load is harmless with even arrivals and painful with bursts. You can still use the free part for batch work that may be interrupted.
@end

@q "The H200 has 43% faster memory, so we need 43% fewer GPUs."
Only writing gets faster. Reading prompts is limited by calculation, and that is the same on both. In our example we save 14%, not 43%.
@end

## Check yourself {extra}
@q The model moves from 16-bit to 8-bit weights. What improves?
Weights halve, so decode steps read less and get faster, and more memory is left for users. Prefill also gains on hardware with fast 8-bit calculation. The price is a possible small quality loss, so run your evaluation set before switching. The KV cache does not shrink unless you compress it separately.
@end
@q Traffic is the same, but prompts grow from 2,000 to 8,000 tokens. What breaks first?
Prefill work grows 4 times, from 53 to 212 replicas at the same cache share. Each user also holds about 4 times the KV memory: 96 users would need about 256 GB, and only 208 GB is free. So both time and memory break. First check whether the added text is shared between requests, because then caching removes most of it.
@end

@q "Two services have the same average, 2,000 tokens in. Can they need different fleets?"
Yes. In service A every prompt has 2,000 tokens. In service B, 90% have 500 and 10% have 15,500. The total tokens are equal, so the *number* of GPUs is similar. But in B, one request in ten needs 0.7 seconds of prefill and holds 5 GB of KV memory. Its p95 is much worse, other users are slowed down more often, and some servers run out of memory while others have room. So ask for the distribution, at least p50 and p95, and not only the average.
@end
@q "Finance asks for the cost of one support chat." How do you get there from here?
At peak, all servers together cost $1,656 an hour and handle 3.6 million requests, so $0.00046 per request. A chat of 4 requests costs about $0.002 at peak. But the group of servers also runs at night. If the average load is a third of the peak, the real cost is about three times that, $0.006. Always say which of the two you quote. Then compare with the alternative, such as the cost of a human reply, because that decides whether the project makes sense.
@end
