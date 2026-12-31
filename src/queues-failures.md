group: Concepts: systems
title: Queues, retries and failures
lead: Why "just try again" can destroy a healthy service, when a queue helps, and how a system stays useful when a part of it is broken.
---
## The question behind this page
A service stops for ten seconds. Then it starts again, completely healthy. But ten minutes later it still does not work. Nothing is broken. What keeps it down? The answer is: its own users, who try again and again. This page explains how that happens and how to prevent it.

@html
<div id="lvUI"></div>
@end

## What a queue is for {must}
A **queue** holds work that nobody is doing yet. It helps in three situations and harms in one.

| Situation | Example | Queue? |
|---|---|---|
| Short peak | 1,300 requests for two seconds, room for 1,000 | Yes, a short one. It is empty again soon |
| Work that can wait | Create a report, import a document | Yes, and it must survive a crash |
| Different speeds | Fast import, slow embedding | Yes, between the two |
| **Permanent overload** | 1,300 per second all evening, room for 1,000 | **No.** It only grows. Refuse instead |

[Latency and cost](#latency-cost) shows the last row second by second.

### What happens to a piece of work
@flow The life of a job in a queue. Click a box.
col: a|Waiting|in the queue|bx|The job is stored on disk, so a crash does not lose it.
col: b|Taken|for 5 minutes|b|A worker takes it. It is not deleted. It is only invisible to others for a time.
col: c|Done|worker confirms|t|Only now is it removed from the queue.
col: d|Failed|time is over|a|If the worker dies, nobody confirms. After 5 minutes the job is visible again, and another worker takes it.
col: e|Set aside|after 3 tries|r|A job that fails three times goes into a separate list. A person looks at it. Without this, one bad job blocks workers forever.
edge: a>b, b>c:confirm, b>d_:no answer, d>e:3 times
@end

Because a job can be taken twice, each job must be safe to repeat. [Saving state and recovery](#agent-state) explains how.

@live The interviewer pushes on the queue
I: How long may a job be invisible?
Y: Longer than the job normally needs. If p99 is two minutes, I take five. If it is too short, a second worker starts the same job. If it is too long, a job of a dead worker waits for nothing. For jobs with very different lengths, the worker extends the time while it works.
I: The list of jobs that were set aside grows. Who looks at it?
Y: An alarm on its size, and each entry has the last error. Often 500 entries have the same reason, for example a new file type. We repair it once and send all of them again.
I: Must the order be kept?
Y: Only where it matters, and then only inside a group. Changes to the same document must stay in order. Changes to different documents can run at the same time. So I use the document id as the group.
N: Three good habits: a number with a reason, a plan for the failures, and "order only where it is needed".
@end

### How long should the queue be?
A queue that is too long is a promise that you cannot keep. Calculate it from the time that people wait:

```text file="Longest useful queue"
Users give up after                     8 seconds
The answer itself needs                 2 seconds       -> at most 6 seconds of waiting
The service finishes                    50 requests per second
Longest useful queue                    6 x 50 = 300 places
Number 301                              refuse at once: "try again in 10 seconds"
```
With 5,000 places, the last one would wait 100 seconds. The user is long gone, but the GPU still works for them. In an overload, such a service is 100% busy and helps nobody. This simple rule has a name, **Little's law**: *number inside = arrivals per second × time inside*.

**Who comes next?** Normally the oldest. In an overload, the *newest* is sometimes better: the oldest have probably given up already. Some systems switch the order when the waiting time is over a limit. It sounds unfair, and it serves more people.

## How retries destroy a service {must}
I simulated this. A service has room for 1,000 calls per second and gets 900. It stops for 10 seconds, then it is healthy again.

| What the clients do after an error | Highest load | Healthy again |
|---|---|---|
| Try again every second, up to 6 times | 6,300 per second | **Never** in 10 minutes |
| Wait a random time, longer after each error | 3,500 per second | Not in 10 minutes |
| The same, but retries are at most 10% of the normal calls | 950 per second | At once |

Look at the first row. After the ten seconds, 6,300 calls arrive each second, and there is room for 1,000. Even saying "no" needs work: in the simulation, each refused call costs a tenth of a real one. So the healthy service is busy with refusing, and most calls fail and come back. **The service keeps itself down.**

Why does the second row not help enough? Waiting spreads the calls, but there are still too many of them: 900 new ones and thousands of old ones, and only 100 places per second are free to work off the old ones. Only the third row makes the *number* smaller.

@steps
1. **Wait a random time, and longer after each error.** Not all at the same moment.
2. **A budget.** Retries may be at most 10% of the normal calls. If more fail, the service has a big problem, and trying again does not help.
3. **Try again in one place only.** See the next example.
4. **Do not repeat what cannot work.** "Wrong password" and "prompt too long" fail again.
@end
The price of the third row is honest: people who came during the ten seconds got an error. But everybody after them was served.

### Three layers, 27 calls
```text file="Each layer tries 3 times"
App          3 tries
Gateway      3 tries for each of them         9
Service      3 tries for each of them        27 calls to the model for one user
```
So choose one layer that tries again, usually the one that is closest to the problem. All others pass the error on.

| Error | Try again? |
|---|---|
| No connection, server just restarted | Yes, once at once on another server |
| 429 "too many requests" | Yes, after the time that is written in the answer |
| 500 | Once or twice, with waiting |
| 400 "wrong format" | Never |
| Timeout | Careful: it may have worked. Only with an id |

## Time limits {must}
Without a time limit, a slow part stops everything. All workers wait for it, and then the healthy parts have no workers left.

```text file="A time budget for one question: 10 seconds"
User waits at most                  10.0 s
  Search                             0.5 s     normally 0.04
  Rerank                             0.3 s     normally 0.08. If late: use the unsorted list
  Model, first word                  4.0 s     normally 0.4
  Second try on another replica      4.0 s
The remaining time is passed on: "You have 8.9 seconds left"
```
The last line is important. If the user has already waited nine seconds, the model should not start an answer that needs eight. Work that nobody waits for any more is the most useless work in an overloaded system.

**For streaming, one limit is not enough.** Use two: a limit for the first word, and a limit for the gap between two words. A long answer may take 60 seconds. A gap of 5 seconds is a problem.

### The switch that turns itself off
If a service fails all the time, stop asking it. This is called a **circuit breaker**.

| State | What happens |
|---|---|
| Closed | Everything is normal. Errors are counted |
| Open | More than half of the last 20 calls failed. For 30 seconds, no call is made. The error comes at once |
| Half open | One call as a test. If it works: closed. If not: open again |

It protects both sides. The broken service gets time to recover, and your users do not wait ten seconds for an error.

@live The interviewer pushes on dependencies
I: Your model provider is down. What do your users see?
Y: After 20 calls, the switch opens, and we go to the second provider. Users notice a pause of a second. We have tested the prompts with both models before, because the same prompt can behave differently.
I: All traffic goes to the second one now. Can it take that?
Y: Not without a plan. We have a contract for half of our traffic there, and 5% goes there every day, so that we know it works. In an emergency, the important functions get this half, and summaries and drafts wait.
I: And if both are down?
Y: Then the assistant shows the documents that it found, without a written answer. That is still useful. An error page is not.
N: A second provider that is never used does not work on the day you need it. The candidate sends 5% there every day. That is experience.
@end

### One request, and the budget runs out
```text file="Budget 10 seconds. The reranker and the first model replica are slow today"
 0.00 s   request arrives.                                    left: 10.0 s
 0.04 s   search done
 0.34 s   reranker: no answer after 0.3 s -> go on without     left:  9.6 s
 0.35 s   model, replica 3, limit 4 s for the first word
 4.35 s   no word -> stop. Replica 3 gets a bad point          left:  5.6 s
 4.36 s   model, replica 8, limit min(4 s, 5.6 s) = 4 s
 4.80 s   first word
 6.90 s   last word                                            the user waited 4.8 s for the first word
```
Without limits, this request would have waited 30 seconds for the reranker, and then the same for replica 3. Two details: the *second* try goes to **another** replica, and the first call is really **cancelled**. If you only stop waiting, replica 3 still writes the complete answer for nobody.

**Do not wait for the limit: ask twice.** If the first word usually comes after 0.4 seconds and in 95% of the cases before 1.2, send a second request after 1.2 seconds to another replica and take the faster one. That costs 5% more requests and removes most of the very slow cases. It is called a **hedged request**. Only for reading, or with an id.

## Staying useful when something is broken {must}
For each part, answer one question before it breaks: "What do we show without it?"

| Part | Without it |
|---|---|
| Reranker | The unsorted list. A little worse |
| Vector search | Only word search |
| Large model | A smaller model, or only the documents |
| Memory about the user | A normal answer without it |
| **Check of permissions** | **Nothing. We stop** |
| **Check for dangerous content** | Risky topics stop, others continue |

The last two are different. If a part protects somebody, then "without it" must mean "no". For everything else, less is better than nothing.

### One customer must not stop the others
A customer sends 50,000 long jobs. If all customers share the same workers, everybody waits. So divide the workers into groups, like the closed rooms in a ship: water in one room does not sink the ship. For example: 60% for live users, 30% for jobs, 10% for internal work. A job can never take the workers of the live users.

## The start after a stop {extra}
After a large failure, the start is more dangerous than the failure. All caches are empty, all users come back at once, and all clients repeat.

```text file="How to start again"
10% of the users for 2 minutes      the caches fill, look at the errors
30% for 2 minutes
100%
Old jobs from the queue             slowly, beside the live traffic
Jobs that are too old               throw them away. Nobody needs a push message from three hours ago
```

## Break it on purpose {must}
You do not know if a fallback works until you have used it. So teams create failures, in a controlled way:

| Test | What you do | What often happens the first time |
|---|---|---|
| Kill a worker | One of 40, during the day | Fine. This is the easy one |
| Make a part **slow** and not dead | The reranker answers after 5 seconds | Everything hangs: a time limit is missing |
| Turn off the main provider | For 10 minutes, announced | The key of the second one has expired |
| Fill the queue | 10 times the load, in a test system | The program needs too much memory and dies |
| Send a broken job | A file that crashes the parser | It goes round and round, all workers die one after the other |

The second line finds the most. **Slow is worse than dead:** a dead part gives an error at once, and a slow one keeps everybody waiting. Start small: one worker, five minutes, during the day when everybody is there.

@live The interviewer describes a strange evening
I: Your system runs at 60% load. At 20:00, everything becomes slow. The load is still 60%. What happened?
Y: If the arrivals are the same and people wait longer, then each request needs longer. More are inside at the same time. I look at the time of each part. Is one of them slow, for example the database for permissions?
I: The database needs 400 ms and not 5. A backup is running.
Y: Then all workers wait for it, and the processors are idle. That is why the load looks normal. The number that would have shown it is "requests inside right now", and not "processor in %".
I: What do you change?
Y: Today: a limit of 50 ms and the kept rights from the last minute. Tomorrow: the backup from a copy of the database. And a new alarm on the number inside.
N: Little's law again: same arrivals, longer time, more inside. The candidate used it without naming it.
@end

## What goes wrong in production {must}
@story An invented incident: the slow address book
The address service becomes slow: 30 seconds, and before it was 20 ms. It is not important, it only shows the user's photo. But each request of the assistant waits for it. After one minute, all 400 workers wait for photos. The assistant is down, although the model, the search and the database are healthy.
@end

A photo stopped the whole product. The repair needed one line: a time limit of 200 ms, and without an answer there is no photo.

| What you see | Likely cause | What you do |
|---|---|---|
| The service is healthy, but does not recover | Retries | A budget, random waiting, let in fewer users |
| All workers busy, but no work is done | Waiting for a slow part | Time limits |
| The same job fails every minute, for days | No limit for tries | Set it aside after three |
| The queue is empty, but jobs are missing | Confirmed before they were done | Confirm at the end |
| The number of jobs grows every day | More arrives than is done | Alarm on the *age* of the oldest job, not on the number |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Overload | Refuse early | A queue only hides it | The peak lasts only seconds |
| Retry | One layer, random waiting, at most 10% extra | More keeps the service down | Never |
| Time limits | For every call, and pass the remaining time on | One slow part must not stop all | Never |
| Broken part | Decide before what is shown without it | Nobody decides well at 3 in the morning | A new part is added |
| Bad jobs | Set aside after 3 tries | One job must not block workers | Never |

@say
"A queue is good for short peaks and for work that can wait, but not for permanent overload. Clients try again with random and growing waiting times, only in one layer, and retries are at most 10% of the normal calls. Otherwise a healthy service cannot recover. Every call has a time limit, and I decide before the failure what users see without each part. Protection is the exception: without it, we stop."
@end

### Research and sources
@refs
1. Brooker, "Exponential Backoff and Jitter", AWS Architecture Blog, 2015. An engineer at AWS simulated many clients that write to the same place and try again after a conflict. Waiting longer after each error helped only a little, because all clients still came at similar times. A random part in the waiting time reduced the work a lot. What it means for you: random waiting is necessary. Our simulation shows that for a long failure it is not enough, and you also need a budget. [Article](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
2. Google, "Site Reliability Engineering", chapters on overload and cascading failures. Google engineers describe how services fail together, and use limits for retries, early refusal and slow restarts. What it means for you: the 10% budget is a common practice in large companies. [Book](https://sre.google/sre-book/addressing-cascading-failures/)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "If a call fails, we try three times. That makes the system more reliable."
For single errors, yes. If the service is overloaded, it triples the load at the worst moment. Add a budget.
@end
@q "We put a queue in front, so we never lose a request."
With permanent overload, the queue grows, and people wait for minutes. They leave, and the work is done for nobody.
@end
@q "The other service has 99.9% availability, so we need no plan for its failure."
Ten such services together have 99%. That is more than seven hours a month in which one of them is missing.
@end

## Check yourself {extra}
@q Why is the age of the oldest job a better alarm than the number of jobs?
10,000 small jobs can be done in a minute, and 50 large ones can need a day. The age says directly how long somebody waits.
@end
@q A user sends a message and the app shows an error. The user sends it again. Now the message is there twice. Repair it.
The app creates an id for each message *before* sending it. The second try has the same id, and the server ignores it. The server must return the same good answer as for the first one, and not an error.
@end
@q 80 requests per second arrive, and each one stays 3 seconds. How many are inside? The time rises to 5 seconds. And now?
80 × 3 = 240. Then 400. If you have places for 300, a queue begins, although not a single request more arrives.
@end
@q Why should the second try not go to the same server?
The server was probably the reason: too hot, too full, broken. A second one is an independent try. If the *request* is the reason (for example a prompt that crashes the engine), a second server will crash too. So after two failures on two servers, stop.
@end
