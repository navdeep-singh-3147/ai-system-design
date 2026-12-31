group: Concepts: systems
title: Rate limits and many customers
lead: How thousands of customers share the same GPUs, how nobody can take everything, and how each one pays exactly for what they used.
---
<!--use-->

**Used in case [11](#case-api).** Also helpful for [8](#case-agents). This case has a short version of what you need, so this page is optional for it.

<!--/use-->

## The question behind this page
Your API has 5,000 customers. On Monday, one of them starts a program with a mistake: it sends 4,000 requests per second. How do you make sure that the other 4,999 notice nothing? And what do you tell the one with the mistake?

@html
<div id="lvUI"></div>
@end

## Three different questions {must}
People mix up three things. Each one needs its own tool.

| Question | Tool | Example |
|---|---|---|
| How much may one customer send? | **Limit** | 600,000 tokens per minute |
| Who is served first, if many wait? | **Fair queue** | The customer who got the least so far |
| How much must be paid? | **Counting for the bill** | 2.4 million tokens in December |

A limit protects *against* a customer. A fair queue decides *between* customers. You need both: 200 customers can all be inside their limits and still be too many together.

## What do you count? {must}
Requests per minute is the usual way for APIs. Here it does not work:

```text file="Two customers, 100 requests per minute each"
Customer A     100 x    200 tokens  =     20,000 tokens per minute
Customer B     100 x 50,000 tokens  =  5,000,000 tokens per minute        250 times more work
```
So count tokens. And count them by what they cost:

| Kind of token | Counts as | Because |
|---|---|---|
| Read, new | 1 | Normal work |
| Read, from the cache | 0.1 | Almost no work |
| Written | 5 | About five times more GPU time, see [Latency and cost](#latency-cost) |

One more limit is often forgotten: the number of requests **at the same time**. A customer with 500 long answers at once holds a lot of KV memory, even if the tokens per minute are few.

## The bucket {must}
The usual method is a **token bucket**. Each customer has a bucket. It fills up slowly, and each request takes something out.

```text file="600,000 tokens per minute = 10,000 per second. Bucket size 100,000"
Time     What happens                              In the bucket
0 s      nothing was sent for a while                100,000        full
0 s      a request for 60,000                         40,000        accepted
1 s      10,000 come back                             50,000
1 s      a request for 80,000                         50,000        refused: "try again in 3 s"
4 s      3 x 10,000 come back                         80,000        now it fits
```
The **size** of the bucket decides how large a sudden peak may be. The **speed** decides how much is possible over a long time. A customer who sends everything at the start of each minute needs a large bucket.

### The length of the answer is unknown
When the request arrives, you do not know how many tokens it will write. So:

@steps
1. **Reserve the maximum.** The prompt has 2,000 tokens, and the customer allowed 1,000 for the answer. Written tokens count five times. Take 2,000 + 5,000 = 7,000 out of the bucket.
2. **Give back the rest.** The answer had 200 tokens. Real cost: 2,000 + 1,000 = 3,000. So 4,000 go back.
@end
This also teaches customers something: if they always allow 8,000 tokens but use 200, they reach their limit much earlier. Tell them this in the documentation, because they will ask.

### Tell the customer clearly
```json file="A good refusal"
{
  "error": {
    "type": "rate_limit",
    "message": "You used 598,000 of 600,000 tokens in this minute. Try again in 3 seconds.",
    "limit": "tokens_per_minute",
    "retry_after_seconds": 3
  }
}
```
And show the remaining tokens in *every* answer, not only when it is too late. Then good programs slow down by themselves.

@live The interviewer pushes on limits
I: You have 20 gateways. Each one sees only a part of the traffic. How do you keep one limit?
Y: A shared counter in Redis, and "check and take" is one step, so two gateways cannot both take the last tokens. That costs about one millisecond for each request, which is fine for an answer that takes seconds.
I: A customer with 10,000 requests per second. All go to the same counter.
Y: Then each gateway takes a larger piece in advance, for example 50,000 tokens, and gives them out by itself. It asks Redis only when they are used up. The limit is then a little less exact, maybe 2% too high. For protection that is no problem.
I: Redis is down.
Y: Each gateway continues with its own small limit: the customer's limit divided by 20. So the service works, and nobody can take everything. For the bill, it does not matter, because the bill does not come from this counter.
N: Exact, fast, and safe in a failure. The candidate said which one they give up, how much, and why it does not hurt.
@end

## Fair, when many wait {must}
At 19:30, more arrives than the GPUs can do. Everybody is inside their limit. Who is first?

| Rule | What happens |
|---|---|
| First come, first served | A customer with 5,000 requests at once fills the queue. All others wait behind them |
| One request for each customer in turn | Better. But a request with 100,000 tokens counts like one with 100 |
| **The one who got the fewest tokens so far** | Everybody gets the same amount of work |

The third rule is simple: count for each customer how many tokens they got. The next free place goes to the lowest count. If a customer paid for four times more, divide their count by four. [Case 1](#case-inference) shows this step by step, with the trap of the customer who comes back after a break.

### Different promises
| Class | Who | At overload |
|---|---|---|
| Reserved | Pays for a fixed amount, used or not | Always gets this amount |
| Normal | Pays for what is used | Fair queue |
| Batch | Pays half, result within 24 hours | Waits until there is room |
| Free | Pays nothing | Is refused first |

"Reserved" is a promise. So the sum of all reserved amounts must be smaller than what you really have, even if one server room fails. Otherwise you sold something that you do not own.

@live The interviewer pushes on fairness
I: One customer pays 40% of our income. Give them priority.
Y: They get a reserved part that they pay for. Inside this part, nobody can disturb them. But above it, they stand in the same queue as others. If they were always first, one mistake in their program would stop everybody, and we would lose all the others.
I: Inside one company there are 50 teams. One team takes everything.
Y: So limits have levels: company, team, key. A request must fit into all of them. The company can set the limits of its teams itself, so they do not have to call us.
I: Most customers use only 5% of their limit. So you sold much more than you have.
Y: Yes, on purpose. If I only sold what I have, most GPUs would do nothing. I look at the real use at the peak, and keep a reserve. And if all want everything at once, there is a clear order of who waits. That order is in the contract.
N: Selling more than you have is normal, for airlines and for clouds. It is only honest if the rule for the bad day is known.
@end

## Keeping customers apart {must}
| What | Shared | Separate |
|---|---|---|
| GPUs and model | Usually shared | For customers with strict rules or very high volume |
| Prompt cache | **Never between customers** | Always separate, see [Prompt caching](#prompt-caching) |
| Data in the database | One table with a customer id | One database per customer |
| Keys for encryption | - | One for each customer |

The most frequent serious mistake is simple: a query without the customer id.

```sql file="One line is missing, and a customer sees everybody's data"
SELECT * FROM conversations WHERE id = 771                            -- wrong
SELECT * FROM conversations WHERE id = 771 AND customer = 'acme'      -- right
```
Do not depend on people who remember this in every query. Let the database check it: the connection carries the customer id, and rows of others are invisible. And one test tries to read the data of customer B with the key of customer A, for every address of the API, every night.

## The bill {must}
The counter for the limits and the counting for the bill look the same. They are not.

| | Limit | Bill |
|---|---|---|
| Must be | Fast | Exact |
| A mistake of 2% | No problem | A problem with a customer |
| If the system is down | Continue with an estimate | Store and count later. Lose nothing |
| Lives for | A minute | Years |

@flow From an answer to the bill. Click a box.
col: a|Engine|knows the tokens|r|At the end of each answer, also of a cancelled one, the engine writes how many tokens were read, found in the cache and written.
col: b|Log|on disk|a|The entry is stored safely before the answer counts as finished. It has an id, so it cannot count twice.
col: c|Add up|every hour|b|Entries are added for each customer, model and day. The same id is counted only once.
col: d|Bill|once a month|t|Tokens x price of that day. The customer can see the numbers every hour.
edge: a>b, b>c, c>d
@end

```json file="One entry"
{"id": "req_7f3a", "customer": "acme", "team": "support", "model": "medium-7",
 "read": 553, "read_cached": 1488, "written": 211, "price_list": "2026-12", "time": "2026-12-31T19:42:07+05:30"}
```
Two details that show experience. The entry stores **which price list** was valid, because prices change. And every night, a second program compares the bill with another source: the tokens that the engines counted in total. If they differ by more than 0.1%, somebody looks at it.

**A spending limit protects customers from themselves.** A program with a mistake can use a monthly budget in one night. So customers can set a limit in money, with an email at 80%.

## What goes wrong in production {must}
@story An invented incident: the top of the minute
Limits are counted for each full minute: 600,000 tokens from 10:00:00 to 10:00:59. Many customers have programs that wait until the next minute begins. At 10:01:00, 900 programs start at the same moment. Each second at the start of a minute has 20 times the normal load. The other 55 seconds are quiet.
@end

The rule created the peak. With a bucket that fills up all the time, there is no "next minute", and the load is even. Also, the number in `retry_after_seconds` gets a small random part.

| What you see | Likely cause | What you do |
|---|---|---|
| Peaks at each full minute | Limits for fixed minutes | A bucket |
| A customer is slow, but inside the limit | Too much for all together | Fair queue, more capacity |
| The bill is too high after a failure | Repeated entries counted twice | An id for each entry |
| Large customers are refused, although GPUs are free | Limits are too strict at quiet times | Allow more when there is room, without a promise |
| One customer sees data of another | An id is missing in a query or a cache key | Checks in the database, a test every night |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Count | Tokens, weighted by cost, and requests at the same time | Requests have very different sizes | Never |
| Method | Bucket | No peak at the full minute | Never |
| Unknown length | Reserve the maximum, give back the rest | Safe, and fair | Estimates are very good |
| Order | Fewest tokens so far, by weight | A large customer cannot fill the queue | Only one customer |
| Bill | From a safe log, not from the limit counter | Exact, and nothing is lost | Never |

@say
"Limits count tokens and not requests, because one request can cost 250 times more than another. I use a bucket for each customer, reserve the longest possible answer and give back the rest. When many wait, the customer who got the fewest tokens is next. The limits may be a few percent wrong, but the bill may not. So it comes from a separate log, where each entry has an id. And caches and data are always separate for each customer."
@end

### Research and sources
@refs
1. Sheng et al., "Fairness in Serving Large Language Models", OSDI 2024. The authors say that simple limits waste free GPUs, and that first come, first served is unfair. Their method counts the tokens that each customer received and always serves the one with the fewest. They proved a limit for how different two waiting customers can be, and tested it with real and artificial traffic. What it means for you: the third rule on this page is a studied method, and it works inside continuous batching. [Paper](https://www.usenix.org/conference/osdi24/presentation/sheng)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "Each customer has a limit, so the service cannot be overloaded."
The sum of all limits is almost always larger than your capacity. You also need a rule for the moment when many customers come at once.
@end
@q "We use the limit counter for the bill. One system less."
The counter may lose something or estimate in a failure. A bill must be exact. Two purposes, two systems.
@end
@q "A cancelled answer costs nothing."
The GPU worked for it. Count the tokens until the moment of the stop, and say this in the price list.
@end

## Check yourself {extra}
@q A customer says: "I was refused, but I was at 40% of my limit." What do you check?
Which limit it was: tokens, requests at the same time, team or company. Then their maximum for the answer: if it is 8,000 and they use 200, we reserve far too much. The error message should have told them. If it did not, improve the message.
@end
@q How do you change the price without trouble?
Each entry stores the price list that was valid. The new list begins at a fixed time, for example midnight UTC on the first of the month. A long answer that runs over midnight counts with the price of its start.
@end
