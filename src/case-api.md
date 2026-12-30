group: Cases · Rank 11
title: Design a multi-tenant LLM API
lead: 100,000 customers call one API. Each has a limit, a price and a bill at the end of the month. One large customer must never make it slow for the others, and every cent must be right.
meta: 45-minute design round
---
## The question {must|1}
> "Design the public API of an LLM company: keys, limits, fair use, billing. 10,000 requests per second at the peak."

**What it really tests.** The model servers exist already. The question is about everything around them: who may enter, how much, in which order, and how you count it exactly. It is close to classic system design, with one difficult addition: you do not know the size of a request before it is finished.

**Read these first:** [Rate limits and many customers](#limits-tenancy), [Latency and cost](#latency-cost). The inside of the model servers is [case 1](#case-inference).

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a multi-tenant LLM API.
W: "An API gateway with rate limiting, and then the model."
S: "What makes this different from a normal API? A normal request costs about the same each time. Here, one can be a thousand times larger than another, and I only know the size of the answer at the end. So limits must count tokens and not requests, and I must reserve before and correct after. That idea is in the limits, in the queue and in the bill."
N: One property of the problem, and three places where it matters. That is a strong opening.
---
T: 5
Q: Numbers.
W: "10,000 requests per second."
S: "10,000 per second with 1,500 tokens in and 300 out are 15 million tokens per second to read and 3 million to write. That is about 1,850 replicas, 7,400 GPUs, and 111,000 open streams. 864 million rows for the bills on a day that is always full, in reality perhaps 400 million. And money: at a price of twice our cost, one second is worth about $10. So a mistake of 1% in counting is about $4,000 a day."
N: Putting a price on a counting mistake makes the billing part important.
---
T: 11
Q: A customer has a limit of 1 million tokens per minute. How do you check it?
W: "A counter in Redis."
S: "A request comes with 1,500 tokens and max_tokens 4,000. I reserve 1,500 plus what this customer *normally* gets, say 400, not the 4,000. At the end I correct: it was 280, so 120 go back. The counters are in Redis, divided by customer. The gateway asks for a small package, for example 2% of the limit, and counts locally. So not every request needs Redis."
N: Reserving the maximum would block customers that use a third of their limit. A very typical mistake.
---
T: 18
Q: Redis is down.
W: "We reject the requests."
S: "Then all customers are down, because of a counter. I let requests in, with a simple local limit in each gateway: the customer's limit divided by the number of gateways, times two. For some minutes, somebody may use a little too much. That costs us some dollars. A closed API costs us customers. For the bill, nothing is lost, because it comes from another place."
N: Compare the damage of both ways, then choose. The last sentence is important: limits and bills are separate systems.
---
T: 23
Q: Two customers are both under their limits. But together, all customers want more than we have.
W: "We add GPUs."
S: "New GPUs need minutes at best. The sum of all sold limits is always more than our capacity, like in an airplane. So I need a fair queue: each customer has their own row, and we take from the row that has received the least, by weight. A customer with 5,000 waiting requests waits longer, and one with a single request goes through at once. And customers with a contract for reserved capacity have their own share, always."
N: "The sum of the limits is more than the capacity" is a fact that few say aloud.
---
T: 30
Q: How do you make the bill right?
W: "We save the tokens in the database."
S: "The model server writes one event at the end of each request: id, customer, model, tokens in, tokens from the cache, tokens out. First to its local disk, then to a log like Kafka. The billing job counts each id only once. And every hour, a second way compares: tokens by the model servers against tokens in the bills. If the difference is over 0.1%, somebody is called."
N: Once per id, and a second way to count. Money always needs two ways.
---
T: 36
Q: The connection breaks in the middle of an answer. Does the customer pay?
W: "No, they did not get the complete answer."
S: "Our rule: they pay for the tokens that were made until the stop. If *they* closed the connection, that is clear. If *we* failed, they pay nothing, and the event gets the mark 'our fault'. The rule must be written in the documentation. And when a customer leaves, we stop the model at once, so there are few tokens to argue about."
N: The candidate turns a technical question into a clear product rule.
---
T: 40
Q: Someone stole a customer's key and spends $50,000 in one night.
W: "The customer must keep it safe."
S: "That is true, but we both lose. Keys have limits: per key, per day, and which models. We search public code for our key format and block found keys. And a sudden change, ten times the normal use from a new country, sends a message and slows down this key. After that, support can also decide about the money."
N: Three protections, and a human end. Good.
@end

## The answer in one minute {must|1}
@say
"The size of an LLM request is only known at the end. So we reserve before and correct after. A gateway checks the key, the limits in tokens and the money. Then the request goes into a fair queue, where each customer has their own row, so one large customer cannot push the others away. The model servers write one event for each request to a log, and billing counts each id once. A second count checks the first one every hour. If the counters fail, we let requests in with a rough limit, because a closed API is worse than some free tokens."
@end

## Requirements {must|3}
| Requirement | Target | What it decides |
|---|---|---|
| Load | 10,000 per second at the peak, 111,000 streams | Gateways without state, many of them |
| Extra time of the gateway | Under 10 ms at p99 | Limits counted locally in packages |
| Fair | A customer under their limit never waits because of another one, up to a normal load | Own rows, weights |
| Bill | Wrong by less than 0.01% | Events with ids, a second count |
| Available | 99.9% | No single part whose failure closes everything |
| Clear errors | The customer knows what to do | Code, reason, time to wait |

## How big is it? {must|3}
```text file="The numbers"
Read:   10,000 x 1,500 = 15 million tokens per second   -> 664 replicas
Write:  10,000 x 300   =  3 million tokens per second   -> 629 replicas
With 70% use: 1,293 / 0.7 = 1,847 replicas, 7,390 GPUs. Cost: about $443,000 a day
Streams at the same time: 10,000 x 11.1 seconds = 111,000
Events: about 400 million a day x 300 bytes = 120 GB a day
```
**So what?** GPUs cost $443,000 a day. The gateway, the counters, the log and the bills together cost less than 1% of that. So this part may be a bit wasteful in hardware, if it makes the GPUs better used.

## Architecture {must|5}
@flow The way of a request, and the way of the money. Click a box.
col: c|Customer|key|bx|100,000 customers, from one call a day to 1,000 per second.|-|-|-
col: g|Gateway|key, limits, money|b|Knows keys and limits from memory. Counts tokens. Holds the stream.|10 ms, no state.|A check in the model server.|Full servers would have to say no.
col: q|Fair queue|a row per customer|r|Takes the next one from the customer who got the least.|One large customer cannot push away others.|First come, first served.|5,000 requests of one customer before yours. ;; k|Counters|Redis, by customer|a|Gives packages to the gateways.|Few calls.|Ask for each request.|10,000 calls per second for nothing.
col: m|Model servers|case 1|t|Make tokens. Write one event at the end.|They know the exact number.|The gateway counts.|A broken connection makes it wrong.
col: e|Event log|Kafka|a|Keeps all events for 7 days.|Billing can be repeated.|Write directly to the database.|A slow database slows the API.
col: b|Billing|each id once|b|Adds up per customer, price and hour.|-|-|- ;; z|Second count|every hour|r|Compares with the model servers.|Finds mistakes on the same day.|Trust one way.|The customer finds it first.
edge: c>g, g>q, k>g_, q>m, m>e, e>b, e>z
@end

## One request, start to finish {must|4}
The customer "Arun Travel" has 1 million tokens per minute.

```text file="From the key to the bill"
0 ms    Key sk-...9f2 -> customer 5512, plan "growth", active. From memory
1 ms    Count the input: 1,500 tokens. max_tokens = 4,000. This customer's normal answer: 400
2 ms    Reserve 1,900. The local package still has 14,000. OK, no call to Redis
3 ms    Money: balance fine. Queue: row of customer 5512, nothing waiting -> goes at once
4 ms    Model server. Of 1,500 tokens, 1,000 are in the cache
...     The stream runs through the gateway
6.9 s   End: 280 tokens written. Reservation corrected: 120 go back
6.9 s   The model server writes the event
```
```json file="The event. This is what the bill is made of"
{
  "id": "req-7c1e", "customer": 5512, "key": "9f2", "model": "medium-2026-11",
  "in": 1500, "in_cached": 1000, "out": 280,
  "ended": "complete", "fault": null, "time": "2026-12-30T10:15:07Z",
  "price_table": "2026-12"
}
```
**Why `price_table`?** Prices change. A bill that is calculated again in March must use the prices of December.

## Deep dive: limits when the size is unknown {must|5}
**The problem.** The request says `max_tokens: 4000`. Most answers have 300 tokens.

| Way to reserve | What happens to a customer with 100,000 tokens per minute | Verdict |
|---|---|---|
| Nothing, count at the end | 500 requests come at once, all go in, 900,000 tokens | The limit does not exist |
| The maximum: 1,500 + 4,000 | Stops after 18 requests, and 1,800 each would allow 55 | A third of what they paid for |
| Input + the normal answer (90% of theirs are shorter) | Stops after about 50, small corrections later | **Choice** |

```text file="Packages: how 50 gateways count together"
Limit 1,000,000 per minute.  A gateway takes a package of 2% = 20,000 from Redis
It counts locally. When 5,000 are left, it takes the next package
Error: at most 50 gateways x 20,000 = 1,000,000 in unused packages ... that is far too much!
Better: the package follows the traffic. A gateway with few requests of this customer gets 1,000
And: a customer goes to only 5 of the 50 gateways -> at most 5 x 20,000 = 10% error
```
This small calculation is worth showing. The first idea looks fine, and the arithmetic shows that it is not.

```json file="What the customer gets at the limit"
{
  "error": {
    "type": "rate_limit", "which": "tokens_per_minute",
    "limit": 1000000, "used": 998400, "retry_after_seconds": 3,
    "help": "You can ask for a higher limit, or use the batch API for work that can wait."
  }
}
```
@live The interviewer pushes on limits
I: The customer retries at once, a thousand times per second.
Y: A "no" costs us 1 ms and no GPU, so we survive. But I also slow down such a key: after 100 refused requests in 10 seconds, the answer comes after one second. And our client library waits by itself, with a random part, as on the page about [retries](#queues-failures).
I: Why not simply a longer queue, and no limits?
Y: Because a limit gives an answer at once: "wait 3 seconds". A long queue gives an answer after a minute, and by then the customer's own user has gone. We queue at most some seconds.
N: "A fast no is better than a slow yes" is the idea. The candidate said it with an example.
@end

## Deep dive: fair when everything is full {must|5}
**The problem.** Capacity: 100 units. Customer A sends 500, B sends 10, C sends 5.

```text file="Two ways to share"
First come, first served:  A gets 97, B gets 2, C gets 1.   B and C are slow because of A
A row for each customer:   C gets 5, B gets 10, A gets 85.  B and C do not feel anything
```
The rule: take the next request from the customer who has received the least in the last seconds, divided by their weight. What counts is *tokens*, and a token that is written counts about five times as much as one that is read, because that is what it costs us.

| Class | What they buy | In the queue |
|---|---|---|
| Reserved | A fixed number of replicas for one year | Always first, up to their share. The rest may be used by others |
| Normal | Pay for each token | Fair rows |
| Batch | Half the price, ready in 24 hours | Only what is free |

@live The interviewer pushes on reserved capacity
I: A reserved customer uses only 30% of their share at night. Do you leave the GPUs empty?
Y: No. Batch work uses them, because batch can be stopped at any time. When the customer comes back, the batch requests are stopped within a second or two and go back to their queue. Batch customers paid half for exactly this.
I: How much do you oversell?
Y: I look at the history: the sum of all limits is maybe ten times our capacity, but the real peak of all together was 65%. As long as this holds, it works. The danger is something that hits everybody at the same time, like Monday morning, or a big news day. So there is an order for bad days: first batch waits, then free customers, then smaller answers for the free ones. Paying customers are last.
N: The overselling is described honestly, with its danger and with a plan.
@end

## Deep dive: every cent right {must|5}
**Where money gets lost.** Think of each place where an event can be missing or double.

| Danger | Example | Protection |
|---|---|---|
| Lost | The model server dies before it sends the event | Every 2 seconds, it writes "so far 140 tokens" to disk and log |
| Double | Kafka sends the event again | Each id is counted once |
| Late | An event arrives after the bill of the month is closed | It goes onto the next bill, with a note |
| Wrong price | A new price from the first of the month | The price table is in the event |
| Two truths | The customer's own count is different | A list of all requests with ids for download |

```text file="The second count, every hour"
Tokens written, by the model servers' own meters         10,812,440,120
Tokens written, in the events                            10,811,902,003
Difference                                                   0.005%      fine (alarm above 0.1%)
```
**Limits and bills are separate.** Limits must be fast and may be a little wrong. Bills must be exact and may be ten minutes late. If you use one system for both, you get either slow limits or wrong bills.

@live The interviewer pushes on prepaid money
I: Customers pay before. One has $2 left and starts 1,000 requests at the same moment.
Y: The same idea again: reserve money, not only tokens. Each request reserves its probable price. With 0.1 cent each, 1,000 requests are $1, fine. At zero, new ones are refused. Running answers are finished, so the balance can go a little below zero. I limit that by limiting how many can run at the same time for small accounts.
I: The reservations of requests that crashed. They stay forever?
Y: They have an end time, 10 minutes. After that, the money is free again. The event tells the truth later.
N: The candidate uses one idea, "reserve and correct", for the third time. A design with few ideas is a good design.
@end

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| Counters (Redis) | Exact limits are gone | Rough local limits. The API stays open |
| Key database | New keys do not work | Known keys stay in memory for one hour |
| Event log | Bills could be lost | Events wait on the local disk for up to 24 hours |
| One model | Its customers get errors | Clear error, others are not touched, because rows are per model |
| A stolen key | High cost | Limits per key, alarm, slow down |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: LLM API v1"
 1.  Each customer may send 60 requests per minute.
 2.  Reserve max_tokens for each request.
 3.  If Redis is down, reject all requests.
 4.  One queue for all customers, first come, first served.
 5.  The gateway counts the tokens of the stream and writes them to the billing database.
 6.  The same counters are used for limits and for bills.
 7.  When the customer closes the connection, the model finishes the answer.
 8.  At the limit, the answer is "Error 429".
```
@q Line 1: what can a customer do with 60 requests?
Send 100,000 tokens in each. Limit tokens too.
@end
@q Line 2: what does a careful customer with max_tokens 4,000 get?
A third of what they pay for. Reserve the normal size and correct at the end.
@end
@q Line 3: is this the safe choice?
For the counter, yes. For the business, no: a small helper closes the whole API. Let requests in, with a rough limit.
@end
@q Line 4: who suffers?
Every small customer, whenever a large one has a peak. Use a row for each customer.
@end
@q Line 5: name two problems.
If the gateway dies, the count is lost. And a slow database slows the API. The model server writes events to a log.
@end
@q Line 6: why are these two different needs?
Limits must be fast, bills must be exact. **One system for both does neither well.**
@end
@q Line 7: who pays for these tokens?
Either the customer, who will complain, or we. Stop at once.
@end
@q Line 8: what does the customer's program not know?
Which limit, and how long to wait. So it tries again at once and makes it worse.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Unknown size | Reserve the normal size, correct at the end | Limits that work and are not too strict | - |
| Counters fail | Stay open with rough limits | A closed API costs more | Very many attacks |
| Full system | A row for each customer, by weight | Small ones are not pushed away | - |
| Bill | Events from the model servers, each id once, second count | Money needs two ways | - |
| Free capacity | Batch at half price | GPUs cost the same when empty | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | What is different from a normal API | "I only know the size at the end" |
| 5 to 11 | GPUs, streams, price of a mistake | "1% is $4,000 a day" |
| 11 to 23 | Limits, packages, Redis fails | "Reserve and correct" |
| 23 to 30 | Fair rows, reserved, batch | "We sell more than we have" |
| 30 to 45 | Events, second count, stolen key | "Limits are fast, bills are exact" |

## Follow-up questions {extra|3}
@q How do you add a second region?
Keys and plans are copied to all regions. Each region gets a part of each customer's limit, by where their traffic was in the last minutes. Events go to the local log and then to one billing system. The bill does not care about the region.
@end
@q How do you remove an old model version that customers use?
Tell them six months before, send a list of who still uses it, answer with a warning field in the last weeks, and switch it off for one hour as a test. Never let the name silently point to a model that behaves differently.
@end
@q A customer says: "Your API was slow yesterday at 15:20." What can you see?
By customer: time in the queue, time to the first word, speed, for each minute. If the queue time was high, they were over their fair share or we were full. If not, their inputs were longer. You need these numbers per customer, not only in total.
@end
@q How do you keep the customers' data separate?
No text in logs. The prompt cache is per customer, so that nobody can find out by speed what others have asked. Stored data has a key per customer, and a customer can choose "store nothing".
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Limits | Requests per minute | Tokens, reserve and correct | The error of the packages, calculated |
| Full | More GPUs | Fair rows | Overselling, with an order for bad days |
| Billing | Tokens in a table | Events, each id once | A second count, prices in the event, rules for faults |
| Failure | Reject | Stay open | Compares the damage of both ways |

@keys Remember these five
- You learn the size of a request at its end: reserve, then correct.
- Limits must be fast. Bills must be exact. Build two systems.
- Give each customer their own row in the queue.
- If the counter fails, stay open with a rough limit.
- Count money in two ways and compare every hour.
@end

@refs
1. The sources for fair queues, limits and retries are on the pages [Rate limits and many customers](#limits-tenancy) and [Queues, retries and failures](#queues-failures).
2. Stripe, "Scaling your API with rate limiters". A payment company describes the four limits that it uses, and why some requests are refused earlier than others when the system is full. What it means for you: limits for each user and an order for bad days are two different tools, and you need both. [Post](https://stripe.com/blog/rate-limiters)
@end
