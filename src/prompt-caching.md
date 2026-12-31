group: Concepts: serving
title: Prompt caching
lead: Many questions start with the same words. Read them once, keep the notes, and skip the work next time.
---
<!--use-->

**Used in cases [1](#case-inference), [3](#case-chat), [13](#case-multimodal).** Each of these cases has a short version of what you need, so this page is optional for them.

<!--/use-->

## The question behind this page
A support assistant sends the same 1,500-token instructions with every question. At 1,000 requests a second, the GPUs read those same instructions 1,000 times a second. Why not once?

@html
<div id="lvUI"></div>
@end

## How it works {must}
When the model reads a token, its notes depend only on that token and on **the text before it**. The text after it does not matter. So if two prompts start with the same 1,500 tokens, the notes for these tokens are exactly the same. We can keep them and use them again.

@steps
1. Cut the prompt into blocks of tokens, for example 16 each.
2. Give each block an id: a hash of its tokens **and the id of the block before it**. So the id describes the whole start of the prompt up to that point.
3. Look up the ids from the left. Stop at the first one that is missing.
4. Reuse the stored KV pages for the blocks found. Run prefill only for the rest.
5. Keep the new blocks for the next request. When memory is needed, drop the blocks unused for longest, from the end of the chain first.
@end

```text file="Example: two requests to the same assistant"
Request 1   [instructions 1,500] [question A 40]     nothing stored: read 1,540 tokens
Request 2   [instructions 1,500] [question B 60]     1,488 found, read 72 tokens

1,488 is 93 blocks of 16. The last 12 instruction tokens share a block with the question,
so that block has a different id.
```

## Follow one conversation {must}
@story Late order, five questions
Asha writes to the assistant about a late dinner. Each turn sends everything again: instructions, all earlier messages and the new one.
@end

| Turn | What Asha writes | Prompt tokens | Found in the cache | To read |
|---|---|---|---|---|
| 1 | "Where is my order?" | 1,560 | 1,488 (instructions, from other users) | 72 |
| 2 | "It says 40 minutes late" | 1,920 | 1,856 | 64 |
| 3 | "Can I cancel?" | 2,280 | 2,208 | 72 |
| 4, after 25 minutes | "Hello?" | 2,640 | 1,488 | 1,152 |
| 5 | "OK, thanks" | 3,000 | 2,928 | 72 |

Look at turn 4. Asha was away, and her pages were removed to make room for others. The instructions survived, because hundreds of other users keep them fresh. Only her own part had to be read again. That costs 50 ms on an idle replica and about 110 ms on a busy one, and nobody notices.

So losing the notes is never a mistake. It is only a little slower. You can throw them away at any time, and you do not need complicated rules.

@live The interviewer pushes on correctness
I: You reuse old work. Can the user get an outdated answer?
Y: No. We reuse the model's reading of the exact same tokens. The answer is written new each time. If the order status changes, it arrives as new tokens at the end, and those are read.
I: And if we release a new version of the model?
Y: Then every cached value is wrong for it, because the weights changed. The model version is part of the first block's id, so nothing old can match.
I: What happens to capacity in that minute?
Y: The cache is empty, so the cached share drops to zero and prefill work jumps, here from 60% to 100% of the tokens. If I switched all replicas at once at dinner time, I would create my own overload. So I release in small groups, outside the peak.
N: The third question is the real one. Many people know that a release clears the cache. Few connect it with capacity.
@end

### How long does the cache remember?
This is the question that most candidates miss. The notes stay only until the memory is needed for somebody else. So how long is that?

```text file="One replica of our service"
Free for old notes      208 GB - 68 GB for active users              = 140 GB
New notes per request   1,200 new prompt tokens + 300 answer tokens  = 0.49 GB
Requests                1,000 per second / 166 replicas              = 6 per second
So the memory is full again after    140 / (6 x 0.49)                = about 47 seconds
```
**47 seconds.** A user who reads the answer, thinks and types for a minute comes back, and the notes are gone. The shared instructions survive, because somebody uses them every second. But the private part of a chat does not.

This one calculation explains why large services keep the notes also in CPU memory and on disk. The section "Keeping more than fits in GPU memory" below shows how.

## Only an exact start counts {must}
If one token is different, everything after it must be read again.

```text file="Before: the time at the top breaks everything"
System: Today is 30 December 2026, 16:42:07.          <- changes every second
You are a support assistant for ... (1,500 tokens)    <- never reused
User: Where is my order?
```
```text file="After: stable text first, changing text last"
System: You are a support assistant for ... (1,500 tokens)    <- reused
User: [Today is 30 December 2026.] Where is my order?
```

Order the prompt from the most shared part to the least shared:

@flow The order that gives the most reuse. Click a box.
col: a|Tools and rules|same for everyone|t|Shared by every request to this application. Change it only with a release.
col: b|Customer settings|same per company|b|Shared by all users of one customer.
col: c|Conversation|same per chat|a|Each turn adds to the end, so everything before stays valid.
col: d|New message|never shared|r|The only part that must be read.
edge: a>b, b>c, c>d
@end

Other changes that silently break the cache: JSON keys in random order, a tool list that changes per user, and removing old messages from the *front* of a conversation.

## The replica must have it {must}
The notes are kept in the memory of *one* machine. Suppose you have 100 machines and send each request to a random one. Then a user who comes back meets the right machine only 1 time in 100. So the part that sends requests to machines, the **router**, must know where the notes are.

| Routing | Reuse | Problem |
|---|---|---|
| Random or least busy | Low | Ignores the cache |
| By hash of the prompt start | High | A popular start can overload one replica |
| By hash, but skip busy replicas | High | Slightly more complex. **The usual choice** |

```python file="router.py (simplified)"
def choose(req, replicas):
    best = max(replicas, key=lambda r: r.cached_tokens(req.block_ids)      # tokens we would skip
                                       - 0.5 * r.queued_tokens)            # tokens waiting ahead of us
    return best
```
The two terms are in the same unit, tokens to read, so the trade is honest: do not wait behind 20,000 queued tokens to save 2,000. The weight is tuned by testing.

### Follow three requests to three machines
Asha has a chat of 3,000 tokens. Here is what the router sees, and what it does. For each machine it calculates: tokens already known, minus half of the tokens waiting.

| | Machine 4 | Machine 9 | Machine 23 | The router chooses |
|---|---|---|---|---|
| Quiet evening: known / waiting | 2,928 / 0 | 1,488 / 0 | 1,488 / 0 | 4, because it knows the chat |
| Machine 4 is a little busy | 2,928 / 2,000 | 1,488 / 0 | 1,488 / 0 | 4, with 1,928 against 1,488 |
| Machine 4 is very busy | 2,928 / 8,000 | 1,488 / 0 | 1,488 / 0 | 9 or 23. Reading 1,512 tokens again is faster than waiting |

In the last row, the cache is lost on purpose. That is the important idea: **the cache is a wish, and the queue is a fact.** A router that always follows the cache sends everybody to the same machine.

@live The interviewer pushes on routing
I: Why not simply send each customer always to the same machine?
Y: It is easy and it works while customers are small. But one large customer fills their machine while others are empty. And if that machine dies, all their notes are gone at once.
I: Then use three machines for each customer.
Y: That is better, and I would accept it as a first version. But the number three is a guess. A small customer needs one, a large one needs thirty. With the score, a popular prompt spreads by itself to as many machines as it needs.
I: How does the router know what each machine has?
Y: Each machine reports the ids of the blocks that it adds and removes. The router keeps a table. It may be a little old, and that is fine. If it is wrong, we read some tokens again, and nothing breaks.
N: The candidate accepted the simple idea as a first version, and said exactly when it stops working. They also said why a wrong table is harmless.
@end

## Keeping more than fits in GPU memory {must}
After 47 seconds the notes would be deleted. We can move them to a cheaper place instead.

@flow Where the notes of a chat can live. Click a box.
col: a|GPU memory|about 47 seconds|r|140 GB free for old notes on one replica. No waiting, but very small.|Notes that are used all the time, such as shared instructions.|Move them down instead of deleting them.|Do not keep one-time prompts here.
col: b|CPU memory|about 6 minutes|a|1 TB for one replica. Coming back takes about 13 ms for 2,000 tokens.|Most people answer within a few minutes, so this level catches most chats.|A larger GPU memory, at a much higher price.|Copying must not slow down the running users.
col: c|Local disk|about 1 hour|b|10 TB for one replica. Coming back takes about 65 ms for 2,000 tokens.|Chats that continue after lunch or a meeting.|Read the prompt again.|Slower disks than about 7 GB per second bring nothing.
col: d|Read it again|always possible|bx|Costs GPU time, about 88 ms for 2,000 tokens.|The notes can always be rebuilt from the text.|-|Many of these at the same time can overload the replica.
edge: a>b:move, b>c:move, c>d:deleted
@end

| Place | Size for one replica | How long notes survive | Bring back 2,000 tokens (655 MB) |
|---|---|---|---|
| GPU memory | 140 GB | 47 seconds | No time |
| CPU memory | 1 TB | About 6 minutes | About 13 ms, at 50 GB/s |
| Local disk | 10 TB | About 1 hour | About 65 ms, at 10 GB/s |
| Read again | - | - | About 88 ms |

**When is a slower place still worth it?** There is a simple rule. One token has 0.33 MB of notes, and we read 22,600 tokens per second. So reading again produces 7.4 GB of notes per second. If a disk or a network delivers more than that, loading is faster. If it delivers less, read again.

But there is a second reason to load. Loading does not use the calculating time of the GPU. At dinner time, when the GPUs are full, even a slow disk helps, because every token that you do not read again leaves time for somebody else.

```text file="Asha comes back after 25 minutes, with a chat of 2,640 tokens"
Only GPU memory         1,488 tokens found, 1,152 read again     about 110 ms on a busy replica
With a local disk       2,560 tokens found, 80 read again        about 35 ms to load + 23 ms to read
```
For one user the difference is small. For 166 replicas it means that much of the reading work disappears.

@live The interviewer pushes on the levels
I: CPU memory, disk, a table in the router. That is a lot of parts for a few milliseconds.
Y: For the user it is only milliseconds, I agree. I do it for the capacity. Reading prompts needs 53 of our 116 busy replicas. If the cached share goes from 40% to 80%, that falls to 18.
I: So would you build it in the first version?
Y: No. First the order of the prompt, which costs nothing. Then the router. Then I look at how many misses are chats that came back after 47 seconds. If that is a large share, I add CPU memory. Disk comes last.
I: What can go wrong with it?
Y: Old data. If we load notes from an older model version, the answers become nonsense. So the model version is part of every block id, and a wrong version can never match.
N: The strongest sentence was "I do it for the capacity". The candidate knew who really benefits, and had a number for it.
@end

## When is it worth keeping a prompt? {extra}
Memory used for old prompts is memory that active users cannot have. A simple comparison helps:

```text file="Example: 1,500 tokens of instructions, 491 MB"
Used 200 times per minute    saves 200 x 66 ms = 13 s of GPU time per minute     keep it on every replica
Used once per hour           saves 66 ms per hour                                 let it go
```
You do not need to compute this in code. Dropping the least recently used page gives almost the same result. But know the numbers, because the next question is often "why not cache everything?" 

## Agents: many calls with the same start {extra}
An agent calls the model again after each tool. Each call sends everything that happened before, plus one new result.

```text file="An agent that books a trip, 20 calls, instructions of 3,000 tokens, 500 new tokens per call"
Tokens sent in all 20 calls         155,000
Read without a cache                155,000     6.9 s of a whole replica
Read with a cache                    12,500     0.6 s
```
That is 92% less. So for agents, the cache is not a small improvement. Without it, many agents would be too expensive. Three habits keep it working:

- **Only add at the end.** Never change or remove an earlier step.
- **Keep the list of tools the same during a task.** Tools stand at the very beginning. One new tool, and everything is read again.
- **Shorten rarely, and then a lot.** Replacing old steps with a summary breaks the cache once. Do it one time at 50,000 tokens, not a little in every step.

## How do you offer caching to customers? {must}
If you build an API, customers will ask: "What is cached, for how long, and what do I pay?" There are two ways.

| | Automatic | The customer marks the part to keep |
|---|---|---|
| How it works | Every start of a prompt is kept if there is room | The request says: "Keep everything up to here for 10 minutes" |
| Good | No work for the customer | They can plan with it, because the time is promised |
| Bad | Nobody can promise anything. Our notes live about 47 seconds | You must keep memory free for a promise, even if nobody comes back |
| Best for | Everybody, as the default | Customers with long documents or agents |

```json file="A request where the customer marks the part to keep"
{
  "system": [
    {"text": "You are the contract assistant of ...", "keep_minutes": 10}
  ],
  "messages": [{"role": "user", "content": "What is the notice period?"}]
}
```
```json file="The answer shows what was found, so the customer can check it"
{"usage": {"input_tokens": 100040, "cached_tokens": 99984, "output_tokens": 45}}
```

**What does a promise cost us?** A contract with 100,000 tokens holds 33 GB. Keeping it for ten minutes in GPU memory would take almost a quarter of the free room of one replica. In CPU memory it is 3% of 1 TB, and it is back in 0.7 seconds, compared with almost 9 seconds for reading it again. So promised texts live in CPU memory, and only automatic ones stay in the GPU by luck.

**What should it cost the customer?** Three rules:

- **Found tokens are much cheaper**, because we do almost no work for them. This also gives customers a reason to put the stable part first.
- **Keeping costs something**, for each hour and each token. If it is free, everybody keeps everything.
- **Found tokens count less in the limits.** They use almost no GPU time, so a customer with a good cache should be allowed more requests.

@live The interviewer pushes on the promise
I: You promise ten minutes. After five minutes the machine dies. What do you tell the customer?
Y: Nothing breaks. The next request reads the text again, takes some seconds longer, and gives the same quality. So I promise a *price*, not a speed: within the ten minutes they pay the cheap price, even if we must read it again.
I: So you lose money when machines die.
Y: A little, and rarely. A customer who must check why the bill is different each time costs me more.
I: And if one customer marks 500 documents at once?
Y: That is 16 TB, so it needs a limit. Each customer gets an amount of kept tokens, like any other limit. Above that, they can still send the text, but it is not kept.
N: The candidate chose what to promise: the price, which they control, and not the speed, which they do not. And they saw the customer who would use too much.
@end

## Privacy {must}
There is a small danger. If an answer starts very fast, someone else has probably sent the same text before. An attacker can use this: guess a text, send it, and measure the time.

```text file="How an attack works, step by step. All customers share one cache"
10:00:00   A law firm sends a contract that begins with "Merger between Acme and Globex ..."
10:00:20   The attacker sends "Merger between Acme and Initech ..."    first word after 0.31 s   not found
10:00:25   The attacker sends "Merger between Acme and Globex ..."     first word after 0.12 s   found!
           Now the attacker knows about a secret merger, without seeing one line of the contract.
```
The attacker must guess the text from the beginning, so long and random texts are safe in practice. Short and predictable ones are not: names, standard letters, forms with one unknown field.

| Protection | Does it help? | What it costs |
|---|---|---|
| One cache per customer | Yes, completely between customers | Shared text is stored once for each customer |
| Add a random delay | Only a little. With enough tries, the average shows the truth | Everybody waits longer |
| Do not report "cached tokens" | No. The time still shows it | Customers cannot check their bill |

So we use the first one:

- Keep caches separate per customer: add the customer id to the first block's hash.
- Share across customers only text that you wrote yourself, such as your own system prompt.

@say
"I put stable text first and changing text last, because only an identical start can be reused. The router sends a request to the replica that already holds its start, unless that replica is busy. Caches are separate per customer, so response time cannot reveal another customer's prompt."
@end

@warn Traps
- **Mixing it up with semantic caching.** Semantic caching returns an *old answer* for a similar question, and can be wrong. Prompt caching only skips repeated work, and the answer is computed fresh.
- **Expecting cheaper output.** Only reading is skipped. Every output token is still written.
@end

## What goes wrong in production {must}
@story An invented incident: one harmless line
On Tuesday at 14:00 a small change goes live. The system prompt now begins with the name of the user, "You are talking to Priya", because this sounds friendlier. All tests pass. At 19:30 the first word takes 6 seconds.
@end

| Time | What happens |
|---|---|
| 14:00 | The change goes live. The cached share falls from 40% to 3%. Nobody has an alarm for this |
| 14:05 | The GPUs work harder, but there is enough room in the afternoon. All dashboards are green |
| 19:00 | Dinner. The service needs about 210 replicas and has 166 |
| 19:30 | The queue grows. Users press "try again" |
| 19:50 | The team adds replicas. That takes minutes, and new ones start with an empty cache |
| 20:10 | Somebody compares two prompts and sees the name in the first line. The change is taken back |
| 20:15 | The cached share is 40% again, and the queue disappears |

The mistake was made at 14:00, and it hurt at 19:30. That is typical for caches: **they fail quietly, and the damage comes at the next peak.** So the most important alarm is not the waiting time. It is the cached share, per application, with a warning when it falls by a quarter within ten minutes.

| What you see | Likely cause | What you do |
|---|---|---|
| Share falls at once, for one application | Something new at the start of the prompt | Compare two prompts from the left |
| Share falls at once, for all | A new model version, or replicas were restarted | Wait, and next time release in smaller groups |
| Share falls slowly over weeks | Notes are deleted earlier, because traffic grew | Add CPU memory, or more replicas |
| Share is fine, but one replica is overloaded | The router follows the cache too much | Count the waiting tokens more strongly |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Order of the prompt | Shared first, changing last | It is free and brings the most | Never |
| Router | Known tokens minus half of the waiting tokens | Uses the cache, but avoids long queues | Tests show a better weight |
| What to delete | Unused for the longest time, end of the chain first | Shared starts survive by themselves | Customers pay to keep something |
| More levels | CPU memory first, disk later | It covers the minutes in which people answer | Many chats come back after hours |
| Sharing | Never between customers | Response time can reveal text | Only for text that you wrote |

### Research and sources
@refs
1. Gu et al., "Auditing Prompt Caching in Language Model APIs", ICML 2025. The authors tested 17 API providers in September and October 2024. They sent a prompt, sent it again from another account, and measured the time. They found caching at 8 providers. At 7 of them the cache was shared between all customers, so one customer could find out what another had sent. What it means for you: the danger is real, so keep one cache per customer. Providers may have changed this since then. [Paper](https://arxiv.org/abs/2502.07776)
2. Qin et al., "Mooncake", FAST 2025. This is the system behind the chat service Kimi. The authors kept old notes in the CPU memory and on the disks of the GPU servers, and shared them between machines. In real use, it could handle 115% more requests on one type of cluster and 107% more on another than their earlier system. What it means for you: storage is cheap compared with calculating the same thing again. Their users send long texts and return often, so your gain may be smaller. [Paper](https://www.usenix.org/conference/fast25/presentation/qin)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We put the user's name at the top, so that the model is friendlier. It is only two tokens."
Everything after those two tokens gets a different id for each user, so 1,500 shared tokens are read again for everyone. Put the name after the shared part.
@end
@q "Caching makes our API cheaper, so output prices can fall too."
Only reading is saved. Output tokens cost the same as before.
@end
@q "The cached share is 90%, so the first token must be fast."
Usually, but not under load. A request can wait in the queue for a second and then read its 200 new tokens in one step.
@end
@q "We trim the oldest message on each turn, to keep the prompt short and cheap."
Shorter, but not cheaper. The start changes on every turn, so nothing after the instructions can be reused. Trim rarely, in large pieces.
@end

@q "Our chat users come back after two or three minutes, so the cache in GPU memory helps them."
On our replica, private notes are deleted after about 47 seconds. These users find only the shared instructions. To help them you need CPU memory, or much less traffic per replica.
@end

## Check yourself {extra}
@q The cached share falls from 70% to 20% right after a release. What happened?
Most likely the start of the prompt changed: a new instruction, a timestamp, or tools in a different order. Compare two prompts in a row from the logs, token by token, and find the first difference. A routing change or new empty replicas would also do it. Alert on the cached share like on latency, because it is a capacity number: here prefill work grows about 2.7 times.
@end
@q How would you shorten a long conversation without losing the cache every turn?
Do not drop the oldest message on each turn, because that changes the start every time. Let the conversation grow to a limit, then replace the old part with a summary once. You pay for one full read at that moment, and the turns after it are cached again.
@end

@q "Customer A pays for caching and still sees a 5% cached share. Their engineers say the prompt never changes. Convince them."
Take two requests in a row from the logs and compare them token by token from the left. Show the first difference. Typical causes are a request id in the first line, or the user's name before the instructions. Or the list of tools comes in a different order each time. Then show the same two prompts with that part moved to the end, and the new share. Evidence ends the discussion faster than an explanation.
@end
