group: Concepts: foundations
title: Latency and cost
lead: What people feel when they wait, what an answer costs, and what to change first.
---
<!--use-->

**Used in case [10](#case-search).** Also helpful for [1](#case-inference), [7](#case-coding), [11](#case-api). This case has a short version of what you need, so this page is optional for it.

<!--/use-->

## Two times, not one {must}
When an answer appears word by word, the user starts to read at the first word. So the total time does not tell you much. You need two times.

| Name | Meaning | A good target for chat |
|---|---|---|
| **TTFT**, time to first token | From sending the request to seeing the first word | p95 under 1 second |
| **ITL**, inter-token latency | Gap between two tokens | p95 under 50 ms |
| End to end | TTFT + ITL x output tokens | Matters for agents and batch work |

People read about 5 words a second, or roughly 7 tokens. An ITL of 50 ms gives 20 tokens a second, already faster than reading. Going faster mainly helps when software reads the answer, as in agents and coding tools.

```text file="Example: two services with the same total time"
Service A   TTFT 0.4 s, then 300 tokens at 30 ms = 9.4 s in total    feels fast
Service B   TTFT 6.4 s, then 300 tokens at 10 ms = 9.4 s in total    feels broken
```

@html
<div id="lvUI"></div>
@end

## Where the first token's time goes {must}
@flow A first-token budget for a 2,000-token prompt. Click a box.
col: n|Network|30 ms|bx|One round trip to a nearby region. Use a region close to the user and keep connections open.
col: g|Gateway|10 ms|b|Check the key and limits, choose a replica. Keep slow checks out of this path or run them in parallel.
col: q|Queue|0 to 1,000+ ms|r|The only part without an upper limit. At high load this is most of the p99.
col: p|Prefill|90 ms|a|2,000 tokens at 22,600 per second on an idle replica. A cached prompt start cuts this.
col: d|First decode|20 ms|t|One step, shared with the other streams on the replica.
edge: n>g, g>q, q>p, p>d
@end

If nobody is waiting and the machine is free, this takes about 150 ms. If the first word takes 3 seconds, the reason is usually the queue. A faster model does not help much then. You need more machines, or you must accept fewer requests at the same time.

### The same prompt on a busy replica
The 90 ms above are for a replica that reads only this prompt. In a real service it reads in chunks of 512 tokens beside other users' decode steps, one chunk per step of about 43 ms.

```text file="First token for 2,000 new tokens"
                    Idle replica       Busy replica, chunks of 512
Network, gateway        40 ms              40 ms
Queue                    0 ms              30 ms
Reading                 88 ms             169 ms      (4 chunks)
First word            about 0.13 s       about 0.24 s
```
Use the busy figure when you promise something to a customer. The first figure is what a vendor's benchmark shows, and the second is what users get on a Friday evening.

## Averages hide the problem {must}
```text file="Example: 100 requests"
95 requests take 0.3 s, 5 requests take 8 s
Average   0.69 s     looks fine
p95       0.3 s      looks great
p99       8 s        1 user in 20 is about to leave
```
Report p50, p95 and p99 together, and split them by prompt length. A long prompt is *allowed* to take longer.

### One number is not enough
Look at the same evening in three ways. The product and the data are invented.

| Prompt length | Share of requests | First word, p95 | Within the promise? |
|---|---|---|---|
| Up to 1,000 tokens | 72% | 0.4 s | Yes, 1 s promised |
| 1,000 to 4,000 | 24% | 0.8 s | Yes, 1 s promised |
| 4,000 to 16,000 | 3% | 3.1 s | **No, 2 s promised** |
| More than 16,000 | 1% | 9 s | No promise given |
| **All together** | 100% | 0.9 s | It looks fine |

The last row hides the third one. And the third group is often your best customers, because companies send long documents. So make one promise for each group, and one alarm for each group.

## Choosing the promise {must}
How do you decide that one second is right, and not two? Work from the person to the machine.

@steps
1. **Ask what the person does while waiting.** In a chat, they look at the screen. Up to one second feels like an answer. After a few seconds they do something else.
2. **Ask what the text is for.** If a person reads it, 50 ms per token is enough. If a program reads it, the total time counts.
3. **Check it against the machine.** Reading 16,000 tokens in chunks takes 1.35 seconds. So "one second for every prompt" cannot be true.
4. **Count only good answers.** An answer that was too slow did not help the user, even if it was correct.
@end

The last step has a name: **goodput**. It counts only the requests that meet *all* promises.

```text file="Two settings for the same replica, invented numbers"
                       Requests per second     Within both promises     Goodput
Larger batch                 9.5                      62%                 5.9
Smaller batch                8.4                      98%                 8.2
```
The first setting wins every benchmark and loses the users. When somebody shows you "requests per second", ask: "How many of them were in time?"

@live The interviewer questions your promise
I: You promise the first word within one second at p95. Why not p99?
Y: I can promise p99, but it costs more. The slowest 1% are requests that met a queue or a long prompt. To bring them under one second, I need more spare capacity all day.
I: How would you decide?
Y: By what the user feels over a week. With 20 questions a week, p95 means about one slow answer a week. For a support chat I accept that. For an agent with 20 calls in each task, one call in each task would be slow. There I need p99.
I: And who decides, you or the product team?
Y: The product team chooses the promise. I bring them the price of each one: "p99 costs about this many more GPUs." Then it is a real decision.
N: The candidate turned a technical number into something a person feels, and gave the decision to the right people, with a price.
@end

## Watch a queue grow, second by second {must}
@story Friday, 19:30, a cricket final
Traffic to the assistant jumps from 1,000 to 1,800 requests per second within a minute. Your servers can do 1,430 at the very most. Nothing crashes. Every GPU is healthy.
@end

| Time after the jump | Requests waiting | A new user waits | What the dashboard shows |
|---|---|---|---|
| 0 s | 0 | 0 s | Everything green |
| 10 s | 3,700 | 2.6 s | First-token p95 is red |
| 30 s | 11,100 | 7.8 s | Users press "try again", which adds more requests |
| 60 s | 22,300 | 15.6 s | Most people in the queue have already left |
| 120 s | 44,600 | 31 s | GPUs 100% busy, writing answers for closed screens |

Each second adds 1,800 and removes 1,430. The remaining 370 stay. The lesson has two parts. A queue does not solve overload, it only hides it for a few seconds. And the retry button makes it worse, so tell clients *when* to retry and let them wait a random extra time. [Case 1](#case-inference) shows how to survive this evening.

@live The interviewer pushes on the queue
I: The spike lasts one minute. Why not simply let people wait?
Y: After that minute 22,000 requests are waiting, and new ones keep coming at 1,000 per second. Only 430 per second of capacity is free to clear them, so the queue needs another 52 seconds. For almost two minutes everyone gets a bad experience, including people who arrived after the spike.
I: So you would throw users away?
Y: I would tell about 370 of every 1,800 at once that we are busy, so that 1,430 get a normal answer. Without that, all 1,800 get a bad one.
N: The second answer names both sides with numbers. "We should not reject users" sounds kind, but it is the worse choice for more people.
@end

## Why one slow call in a hundred ruins an agent {extra}
An agent that books a trip makes 20 model calls one after another. Each call is slow only 1% of the time. How many users meet at least one slow call?

```text file="Chance of at least one slow call"
 1 call      1%
 5 calls     1 - 0.99^5   =  5%
20 calls     1 - 0.99^20  = 18%
```
Almost one trip in five. So for agents you design for the p99 of a single call, even if your target for the whole trip is only p80. Ways out: make fewer calls, run independent calls side by side, and give each call a time limit with a second attempt on another replica.

### A second try on another replica
You can also send the same call twice, but only when the first one is late. This is called a **hedged request**.

```text file="One slow call in an agent"
0 ms        call goes to replica 12
800 ms      still no first word. 95% of calls are faster than this
800 ms      the same call goes to replica 71 as well
950 ms      replica 71 sends its first word. The agent uses it
950 ms      the call to replica 12 is cancelled, so its GPU time is free again
```
Only 5% of the calls are sent twice, so the extra work is small. If both replicas are slow only by chance, both fail together once in 10,000 calls. Then only 0.2% of trips meet a slow call, and before it was 18%.

But there are two traps. **First, never do this when the system is full.** Then all calls are late, all are sent twice, and you double the load at the worst moment. So allow at most 5% extra calls. **Second, only for calls that change nothing.** A second "book this ticket" can book two tickets.

## What a request costs {must}
The GPU is rented by the hour, so cost is time on the GPU.

```text file="Example: one request, 2,000 tokens in and 300 out, nothing cached"
Replica price     4 GPUs x $2.50 per hour (assumed) = $10 per hour = $0.0028 per second
Prefill           2,000 / 22,600 = 0.088 s of the whole replica   = $0.00025
Decode            300 / 4,770    = 0.063 s of the whole replica   = $0.00017
Total             $0.00042, or $0.0006 at 70% utilization

Per million tokens    input $0.18    output $0.83, at the same utilization
```
Output costs about five times more per token than input here. That matches how most providers price their APIs.

### Cost per token is not cost per result
A cheaper model can be more expensive. Take a support chat. If the assistant cannot solve the problem, a person takes over. All figures here are invented.

| | Large model | Small model |
|---|---|---|
| Cost of the chat | $0.010 | $0.003 |
| Problems solved | 90% | 60% |
| A person takes over, $1 each | 10% x $1 = $0.10 | 40% x $1 = $0.40 |
| **Cost per chat, everything included** | **$0.11** | **$0.40** |

The small model is three times cheaper per chat and almost four times more expensive for the company. So first ask what a wrong answer costs. Only then compare tokens.

### Easy questions to the small model
You can use both. A **router** decides for each question which model gets it.

```text file="70% of the questions are easy, and the small model solves 90% of the easy ones"
Easy, 70%     small model    $0.003 + 10% x $1 = $0.103
Hard, 30%     large model    $0.010 + 10% x $1 = $0.110
Average                                          $0.105 per chat, and before it was $0.110
```
The saving is small: about 5%. Almost all of the cost is the person, not the model. In this product, better answers save more money than cheaper tokens. In a product without people behind it, such as sorting emails, the result is the opposite.

@live The interviewer wants lower cost
I: Our bill is too high. Cut it by half.
Y: First I would look at where the tokens go. Per feature: how many tokens in, how many out, how much from the cache.
I: Say 80% of the cost is one feature, a chat with a long system prompt.
Y: Then I check the cached share. If the system prompt is stable, it should be read only once. If the share is low, something at the start changes, often a date or a user name. Moving that to the end costs nothing.
I: Done. We are 30% down, you need 20% more.
Y: Next is the length of the answers, because one output token costs almost five times more than one input token. I would ask for shorter answers and check that people do not ask again. Then I would test a smaller model for easy questions, with a quality check first.
N: A fixed order: measure, then what is free, then what needs a quality test. The candidate never started with "use a cheaper model".
@end

## The cost of a conversation is not 8 times one question {must}
Every turn sends the whole conversation again. Suppose 1,500 tokens of instructions, questions of 60 tokens and answers of 300.

| Turn | Tokens sent | Read without a cache | Read with a cache |
|---|---|---|---|
| 1 | 1,560 | 1,560 | 1,560 |
| 2 | 1,920 | 1,920 | 60 |
| 3 | 2,280 | 2,280 | 60 |
| 8 | 4,080 | 4,080 | 60 |
| **All 8 turns** | | **22,560** | **1,980** |

The user typed 480 tokens in total. Without a cache you read 22,560, which is 47 times more. With it you read 91% less. This single table explains why chat products care so much about caching, and why long conversations need [context limits](#prompt-caching).

## Levers, in the order to pull them {must}
@steps
1. **Send fewer tokens.** Trim the system prompt, retrieve fewer documents, limit the answer length. It is free and helps both latency and cost.
2. **Cache the shared start of prompts.** See [prompt caching](#prompt-caching). It helps TTFT and prefill cost.
3. **Batch better.** See [KV cache and batching](#kv-batching). It cuts the cost of decode several times over.
4. **Use a smaller model where it is good enough.** Route easy requests to it, and check quality with an evaluation set.
5. **Use smaller weights (quantization).** Going from 16 to 8 bits halves the memory read at each step.
6. **Speculative decoding.** It lowers ITL when the GPU has spare calculating time.
7. **Move patient work to quiet hours.** Batch jobs fill the capacity that you keep for peaks.
@end

### How much does each step bring?
All rows start from the same service with 662 GPUs.

| Change | GPUs | Saved |
|---|---|---|
| Nothing | 662 | - |
| Answers of 200 tokens, before 300 | 543 | 18% |
| 500 fewer *new* tokens in each prompt | 536 | 19% |
| Cached share from 40% to 80% | 461 | 30% |
| 80% cached and answers of 200 tokens | 341 | 49% |

Three things to notice. The best single step needs no new hardware and no new model. Two easy steps together save half. And removing 500 tokens only helps if they are *new* tokens: shortening a part that is already in the cache saves almost nothing.

```text file="Before: long, and the changing part comes first"
Today is 31 December 2026, 19:42. User: Priya, Bangalore, member since 2021.
You are a helpful assistant for ... (1,500 tokens of rules)
Here are the 20 most similar help articles: ... (2,400 tokens)
```
```text file="After: the stable part comes first, and there is less of the rest"
You are a helpful assistant for ... (1,500 tokens of rules, always the same)
Here are the 5 best help articles: ... (600 tokens)
User: Priya, Bangalore. Today is 31 December 2026.
```

How speculative decoding and 8-bit weights work, and when they do *not* help, has its own page: [Smaller and faster models](#smaller-faster).

## What goes wrong in production {must}
@story An invented incident: the dashboard is green, the users are angry
Customers write that the assistant is slow. The team looks at the dashboard. The p95 of the first word is 0.7 seconds, as always. "It must be your internet connection", they answer. After two days they find four problems with the *measurement*.
@end

| What the dashboard did | Why it was wrong | Better |
|---|---|---|
| Started the clock when the GPU took the request | The time in the queue was missing | Start at the gateway, and also measure in the user's app |
| Counted only finished requests | People who gave up after 10 seconds were not in the data | Count cancelled requests as slow |
| Took the average of the p95 of 20 servers | An average of p95 values is not a p95 | Put all measurements together, then calculate |
| Showed one line for all customers | One large customer with long prompts was hidden | Split by customer, prompt length and region |

The second one is dangerous. When the service gets worse, more people leave, and the numbers get *better*. If your p95 improves on a day with many complaints, look at the cancelled requests first.

### From a slow answer to its cause
```text file="What to look at, in this order"
First word slow,  queue long            too few replicas, or too much traffic
First word slow,  queue short           long prompts, or the cache is not used
First word fast,  text slow             too many users in the batch, or long chats
First word fast,  text stops and goes   long prompts without chunks, or a slow network
Only some users slow                    one bad replica. Compare the replicas with each other
```

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| What to promise | First word and time per token, by prompt length | One number hides the long prompts | A new kind of customer arrives |
| Which percentile | p95 for people, p99 for agents | Agents make many calls in a row | Tasks get more steps |
| Overload | Refuse early | Most users still get a good answer | You can add capacity within seconds |
| Slow single calls | A second try, for at most 5% | It hides one bad replica | The system is full: then switch it off |
| Saving money | Fewer tokens first, smaller model last | The first is free, the last can lose quality | A quality test says the small model is enough |

### Research and sources
@refs
1. Dean and Barroso, "The Tail at Scale", Communications of the ACM, 2013. Two Google engineers explain why large systems have slow requests even when every server is healthy, and how to hide them. One of their methods is the second request after a short wait, as shown above. What it means for you: you cannot remove every slow server, so design a system that does not wait for one. [Paper](https://research.google/pubs/the-tail-at-scale/)
2. NVIDIA H100 specifications, the source of the memory and calculation figures on this site. [Product page](https://www.nvidia.com/en-us/data-center/h100/)
@end

@say
"I track time to first token and time between tokens separately, at p95 and p99. First-token time is mostly queue and prefill, so I fix it with admission control and prompt caching. Token speed is about batch size and memory. For cost, I first send fewer tokens, then cache, then batch, and only then change the model."
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We reduced the average latency by 20%, so users are happier."
Perhaps only the fast requests became faster. Look at p95 and p99 before you celebrate. A change that speeds up short prompts and slows down long ones can improve the average and lose your best customers.
@end
@q "p95 of the whole request is the p95 of the queue plus the p95 of prefill plus the p95 of decode."
The p95 values do not add up, because the same request is rarely unlucky in all three. The sum is too high. Measure the total directly, and use the parts only to find the cause.
@end
@q "Speculative decoding doubles the speed, so we can halve the number of servers."
It speeds up single users while the GPU has nothing else to calculate. At full batches, which decide the number of servers, the gain shrinks or becomes a loss.
@end
@q "The model is too slow. We need a faster one."
If the first word takes 3 seconds and the text then flows well, the time is lost in the queue or in reading. A faster model at the same load helps a little. Capacity or caching helps a lot.
@end

@q "The p95 of server A is 0.5 s and of server B 1.5 s, so together it is 1 s."
You cannot take the average of two p95 values. If server A has 99% of the traffic, the real value is close to 0.5. Collect all times in one place and calculate from them.
@end

## Check yourself {extra}
@q You double the batch size. What happens to TTFT, ITL and cost?
Cost per token falls, because more streams share each reading of the weights. ITL rises a little, because each step also reads more KV cache. TTFT often *improves* under load, because requests wait less in the queue. When ITL reaches your limit, stop.
@end
@q An agent makes 20 model calls in a row. Which latency matters?
End-to-end time, because no person reads the steps in between. Small delays multiply by 20. Prompt caching is very strong here, since each call repeats the earlier conversation and adds a little.
@end
