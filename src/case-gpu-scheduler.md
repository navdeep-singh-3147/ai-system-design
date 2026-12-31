group: Cases · Rank 4
title: Design a GPU scheduling platform
lead: Many teams, not enough machines. Who gets them, who has to wait, and what happens when something breaks? Reported at OpenAI, Anthropic and Databricks.
meta: 45-minute design round
---
## 1. The question {must|1}
> "Our company has several thousand GPUs. Research teams train models, product teams serve them, and others run batch jobs. Everyone says they do not have enough. Design the platform that shares the GPUs."

**What it really tests.** Can you keep two things apart? One is the **rules**: who should get a GPU. The other is the **machinery**: how a job is started, stopped and moved. And do you know why GPU jobs are different from ordinary containers?

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Models across many GPUs](#multi-gpu) | A model that is too large for one GPU is cut. GPUs that work on one model must talk after each step, so they should be near each other. If one fails, the whole group stops. | Why a job needs all its GPUs at once, and near each other |

You need no knowledge about language models. It is a design about sharing machines.

**Helpful for deeper questions, not required:** [GPU and capacity math](#capacity), [Training across many GPUs](#training-scale), [Queues, retries and failures](#queues-failures).

<!--/pre-->

### Why ordinary schedulers struggle here
| Ordinary service | GPU training job |
|---|---|
| 10 copies wanted, 7 started is useful | 64 GPUs wanted, 63 started is useless |
| Any machine will do | GPUs must be close to each other on the network |
| Stopping costs nothing | Stopping loses all work since the last save |
| Lives next to others on one machine | Usually needs whole GPUs |
| Costs cents per hour | 1,024 GPUs cost about $2,500 per hour (at an assumed $2.50 each) |

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Our company has several thousand GPUs, and every team says it does not have enough. Design the platform that shares them.
W: "I would use Kubernetes with a priority queue."
S: ""Not enough" can mean three things: too few GPUs, GPUs that sit idle in the wrong hands, or large jobs that cannot find a place. So first: which kinds of work run here, who decides how much each team gets, and which jobs may be stopped? I will assume 10,000 GPUs, 50 teams, training, live serving and batch. Training can be stopped if it saves its work. Live serving cannot."
N: The strong answer questions the complaint itself. In real life the fix is often not more GPUs.
---
T: 6
Q: How big is this as a system? Do we need a distributed scheduler?
W: "Yes, 10,000 GPUs is large scale, so I would shard it."
S: "Let me count. About 20,000 jobs a day is one every four seconds. 1,250 servers report every 10 seconds, so 125 small messages a second. One process and an ordinary database handle that easily. I keep one leader and a standby. The difficulty is in the decisions. One percent of idle GPUs costs about 2 million dollars a year, so that is where I would spend the time."
N: Saying no to extra complexity, and proving it with numbers, is one of the strongest things you can do in this round.
---
T: 11
Q: Walk me through one training job of 64 GPUs, from the command to the first step.
W: "The user submits it, and the scheduler puts the pods on nodes."
S: "The API checks that it can ever fit and stores it. The scheduler needs 8 whole servers in one network block. It finds 6, so the job waits, and the user sees exactly that reason. When two more are free, all 64 GPUs are assigned in one transaction. Agents on the 8 servers start the processes. If one does not answer within five minutes, everything is released again. When all 64 have found each other, training starts, and it saves every hour."
N: The path includes the wait and the failed start, not only the happy case.
---
T: 16
Q: Why must it be all 64 at once? I could start 48 and add the rest later.
W: "Because training needs all of them."
S: "Two reasons. In ordinary synchronous training, every GPU waits for all others at each step, so 48 would only wait, while costing money. And holding part of what you need is dangerous. If job A holds half the servers and waits for more, and job B does the same, both wait forever. Some frameworks can train with a changing number of GPUs. Then I would allow a minimum and a maximum, but still take the minimum in one step."
N: It explains the reason, gives the failure, and knows the exception.
---
T: 21
Q: Team Video uses twice its quota, because the cluster was empty. Now Research wants its share. What happens in the next five minutes?
W: "Research has a higher priority, so its jobs run first."
S: "Priority is not needed here. Research is inside its quota and Video is above, so Research may take back. I choose Video's newest jobs, since they lose the least work. They get a signal and two minutes to save. Then they stop, return to the queue, and Research starts, all in under five minutes. Video keeps its full guarantee. If Research asks for more than its own quota, it waits like everybody else."
N: Clear rules with a clear end. The interviewer listens for who may stop whom, and when it stops being allowed.
---
T: 26
Q: The Video team is angry. They lost three hours of work.
W: "They should save more often."
S: "They are right to be angry, because the platform promised two minutes and they could not save in that time. So a job must prove that it can save before it may borrow: the platform asks it to save once in the first ten minutes. If it fails, the job may only run inside the quota. Then I would show on the job page how much work a stop would cost right now. A rule that people cannot see feels like a bug."
N: This is a question about people. The strong answer changes the platform, not the users.
---
T: 30
Q: A server stops sending heartbeats. You restart its job elsewhere. Then the server comes back. What now?
W: "I would kill the old job."
S: "I cannot be sure that the old copy hears me, because it was cut off. So I do not rely on it. Each start has a number. The new copy has number 8. When the old one tries to save with number 7, the storage rejects it, since 8 exists. The old agent sees the rejection and stops its processes. The data is safe even if that takes an hour."
N: "Kill it" assumes that you can reach it. This question tests whether you design for the case when you cannot.
---
T: 35
Q: 15% of the GPUs are free, and a 64-GPU job has waited for a day. How is that possible?
W: "Maybe the scheduler has a bug."
S: "The free GPUs are probably spread, one or two on many servers, and the job needs whole servers. I would check free GPUs per server. The cure has three parts: put small jobs on the fullest server that still fits, keep notebooks on their own group of servers, and give the large job a reservation. Then small jobs may use the reserved servers only if they finish in time."
N: Total free capacity is not usable capacity. Many candidates never separate the two.
---
T: 38
Q: You said large jobs get reservations. Who pays for that?
W: "Nobody. Backfill uses the reserved servers in the meantime."
S: "The smaller jobs pay. A small job with an uncertain length may not run on reserved servers, so it waits. In a simulation of a nearly full cluster, small jobs waited up to 12 hours after I turned reservations on, compared with minutes before. So I keep a few servers only for small jobs, about 8%, and give a reservation only after a day of waiting. And I would say openly that a cluster at 92% makes someone wait. The rule only decides who."
N: "Nobody pays" is almost never true in system design. Finding who pays is the skill.
---
T: 42
Q: You have one quarter and three engineers. What do you deliver?
W: "The complete platform."
S: "Weeks one and two: measure who uses what, because quotas without data start fights. Then quotas and visible waiting reasons, on Kubernetes with an existing queueing tool. Then borrowing and stopping, first for batch jobs. I would leave reservations for large jobs to the next quarter and handle those by hand, since there are only a few each month. I would not write my own scheduler."
N: Doing something by hand for a quarter is a mature answer when the number is small.
@end

## The answer in one minute {must|1}
@say
"Each team has a guaranteed quota and may borrow idle GPUs. One scheduler reads the queue and the free servers every few seconds, and writes decisions to a database. An agent on every server carries them out. A job gets all its GPUs or none. When a team wants its quota back, borrowed jobs are warned, save their work and stop. Every start has a number, so an old copy can never overwrite a new one. The load on the scheduler is tiny. The hard parts are fairness, large jobs that wait too long, and failures."
@end

## Requirements {must|5}
### What to ask
1. How many GPUs, of how many kinds, and connected how?
2. Which kinds of work: training, live serving, batch, notebooks?
3. Who decides today how much each team gets?
4. Which jobs may be stopped, and how quickly can they save?
5. What hurts most now: idle GPUs, long waits, or lost work?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Size | 10,000 GPUs in 1,250 servers, 50 teams | Given or assumed | One scheduler is enough |
| Use | About 85% of GPUs assigned | Each 1% idle costs about $2 million a year. But above 85 to 90%, waiting times explode, as the simulation below shows | Borrowing, packing |
| Wait inside the quota | p95 under 15 minutes | A guarantee that takes hours is not a guarantee | Stopping borrowed jobs |
| Large jobs | Never wait without an expected start time | Otherwise small jobs always go first | Reservations |
| Lost work | Under 3% of GPU time | Failures are certain at this size | Save interval, fast restart |
| Live serving | Never stopped by the scheduler | Users are waiting | A class that cannot be stopped |
| Scheduler down | Running jobs continue | A control failure must not stop the work | State in a database, agents work alone |

**Out of scope:** the training framework, the network itself, buying hardware.

## 3. Capacity {must|3}
The scheduler itself is not a big-data problem. Show that with numbers, and you avoid a design that is too complex.

```text file="How big is it?"
Jobs             about 20,000 per day = 0.23 per second on average
Running          about 3,000 at once
Heartbeats       1,250 servers every 10 s = 125 per second
State            servers, GPUs, jobs: well under 1 GB

One active scheduler with a normal database is enough. The difficulty is the decisions, not the load.
```

The money is in the GPUs:

```text file="What one point of utilization is worth"
10,000 GPUs x $2.50 per hour (assumed) x 8,760 hours = $219 million per year
Each 1% of idle GPUs                                 = $2.2 million per year
```

**So what?** One leader with a standby is fine. Spend the interview on policy, placement and failure.

## 4. Architecture {must|5}
@flow The control loop. Click a box.
col: u|User|submits a job|bx|Through a command, an API or a notebook. Sees the place in the queue and the reason for waiting.
col: a|API|checks, stores|b|Checks identity, quota and that the request can ever fit. Writes the job to the database and returns an id.|Impossible requests fail in a second, not after a day in the queue.|Let users write directly to the cluster. Then nobody checks and nobody can explain a wait.|Accepting a job that can never fit. It waits forever, and the user blames the scheduler.
col: s|Scheduler|one leader|r|Every few seconds: read the state, order the queue, find places, choose jobs to stop. Writes decisions, never talks to GPUs directly.|One place that sees the whole cluster can make fair choices.|Several schedulers in parallel. Faster, but they collide on the same GPUs, and speed is not our problem.|Two leaders at once after a network problem. Every write carries the leader's term, so the old one is refused.
col: d|State store|jobs, servers|a|The single source of truth. If the scheduler dies, a new leader reads this and continues.|All parts agree by reading the same facts.|Keep state in the scheduler's memory. Fast, and lost with every crash.|A double booking of a GPU. A unique index makes it impossible.
col: n|Node agent|on each server|t|Starts and stops processes, checks GPU health, sends a heartbeat every 10 seconds.|Somebody on the server must start, stop and check, even if the network is cut.|The scheduler starts processes over SSH. Breaks as soon as a connection drops in the middle.|An agent that is cut off continues an old job. The epoch protects the data.
edge: u>a, a>s:job queued, s>d:decision, d>n:assigned work, n>d_:heartbeat and status
@end

In words:

@steps
1. The **API** only records what the user wants. It never starts anything.
2. The **scheduler** compares what is wanted with what is free, and writes a decision.
3. The **node agent** sees work assigned to its server and makes it true.
4. The agent reports back. The scheduler reacts to the report, not to a hope.
@end

Kubernetes works in the same way. It stores what *should* be running, and small programs compare this with reality again and again. If one part crashes, no decision is lost.

### Build or reuse?
| Option | Good at | Weak at | Choose it when |
|---|---|---|---|
| Slurm | Large training jobs, reservations, backfill | Live services, containers | A research cluster with little serving |
| Kubernetes + Kueue | Quotas, borrowing, all-or-nothing starts, serving beside training | Needs work for network-aware placement of very large jobs | **Mixed work, as here** |
| Kubernetes + Volcano | Batch and gang scheduling | A second scheduler to operate | Mostly batch |
| Own scheduler | Exactly your rules | Years of maintenance | Tens of thousands of GPUs and unusual rules |

**Choice:** Kubernetes with Kueue. We add our own checks for bad GPUs, and a page that explains why a job waits. In the interview you must still explain how it works inside. The rest of this page does that.

## 5. One job, start to finish {must|3}
```json file="POST /v1/jobs"
{
  "name": "reward-model-v4",
  "team": "research",
  "kind": "training",
  "gpus": 64,
  "gpu_type": "h100",
  "topology": "same_network_block",
  "priority": "normal",
  "max_hours": 48,
  "checkpoint": {"path": "s3://ckpt/reward-v4/", "every_minutes": 60},
  "preemptible": true,
  "image": "registry/train:2026-12-28",
  "command": ["python", "train.py", "--resume-if-exists"]
}
```

@flow The states of a job. Click a box.
col: q|Queued|waiting|bx|Accepted, but no place yet. The reason is stored and shown to the user.
col: r|Reserved|GPUs held|b|All 64 GPUs are assigned in one database transaction. Nothing runs yet.
col: s|Starting|all or nothing|a|Agents start the processes. If one server does not answer within 5 minutes, everything is released.
col: g|Running|with an epoch|t|The epoch is a number that rises with each start. Old processes with a lower number are rejected.
col: e|Done|or failed|bx|GPUs are free. Usage is recorded for the team.
edge: q>r, r>s, s>g, g>e, g>q_:stopped or server lost: queue again from the checkpoint
@end

@steps
1. **Queued.** 64 GPUs need 8 free servers in one network block. Only 6 are free. The user sees the reason below.
2. **Reserved.** Two servers finish. All 8 are assigned in one step.
3. **Starting.** The image is already on the servers. All 64 processes find each other and begin.
4. **Running.** A checkpoint is saved every 60 minutes.
5. **Server lost after 7 hours.** No heartbeat for 30 seconds. The other 7 servers stop too, because training needs all 64.
6. **Queued again, at the front.** It restarts from the save at 7:00 and loses at most an hour.
@end

```json file="GET /v1/jobs/job_81c2: a waiting reason people can act on"
{
  "id": "job_81c2", "state": "queued", "position": 3,
  "reason": "needs 8 free servers in one network block, best block has 6",
  "estimated_start": "2026-12-30T19:40:00+05:30",
  "suggestion": "32 GPUs could start now"
}
```
A clear reason removes most complaints that "the scheduler is broken".

## 6. Data model {extra|2}
```text file="Main tables"
jobs         id, team, kind, gpus, gpu_type, priority, state, epoch, checkpoint_path
servers      id, network_block, gpu_type, state (ready, draining, broken), last_heartbeat
allocations  job_id, epoch, server_id, gpu_indexes, created_at, released_at
quotas       team, gpu_type, guaranteed, borrow_limit
usage        team, job_id, gpu_seconds, date
```
One rule protects everything: a GPU has at most one open allocation. Enforce it in the database, not only in code:

```text file="PostgreSQL: the database refuses a double booking"
CREATE UNIQUE INDEX one_job_per_gpu
    ON allocated_gpus (server_id, gpu_index) WHERE released_at IS NULL;
```

## 7. Deep dive: who goes next? {must|3}
**The problem.** The simplest rule is: who comes first is served first. But then one team can send 5,000 small jobs in the morning, and all other teams wait.

| Option | Good | Bad |
|---|---|---|
| First come, first served | Simple | One team can block everyone |
| Fixed share per team | Predictable | Idle GPUs that nobody else may use |
| **Guaranteed quota, plus borrowing** | Predictable *and* full | Borrowed GPUs must be returned |

**Choice:** quota with borrowing. Each team has a guaranteed number. If others are idle, a team may take more. When the owner returns, borrowed GPUs go back.

So the order in the queue is: first by priority. Then the team that uses the smallest part of its quota. Then the oldest job.

```text file="Example: who is next?"
Team        Quota    Uses    Part used
research    400      380     95%
video       200      100     50%    <- next
search      100       70     70%
```

@why
With fixed shares, GPUs do nothing when a team is on holiday. Without shares, one team can take everything. Borrowing avoids both problems. But it only works if you can take the borrowed GPUs back quickly.
@end

**High priority must cost something.** If it is free, every job will be high priority. For example, let high priority use up the quota twice as fast. Or allow it only for a small part of the quota.

### One morning in the queue
```text file="100 GPUs become free at 09:00. Who gets them?"
Waiting jobs                                  Priority     Team uses      Waiting since
A   research, 64 GPUs                         normal       95% of quota   06:10
B   video, 32 GPUs                            normal       50%            08:40
C   search, 8 GPUs                            HIGH         70%            08:55
D   video, 64 GPUs                            normal       50%            08:30

1. C, because of the priority                    92 left
2. D: video is lowest, and D is older than B     28 left. Video is now at 82%
3. Next would be B (video 82%), needs 32         does not fit into 28
4. A (95%) needs 64                              does not fit
5. The 28 GPUs: only a small, short job may use them, so that B is not delayed
```
Job A waits since six in the morning, and gets nothing. Is that fair? Yes: its team already uses 95% of what it has been promised. But the person who waits sees only "3 hours". So the page must show the reason: "Your team uses 380 of 400. B and D are before you, because video uses 50%."

@live The interviewer pushes on the order
I: A job waits for three days, because there is always somebody with a lower share.
Y: Then two things are possible. The team really uses all of its quota, so the others in the *same* team are the reason, and the team lead must decide. Or the job is very large. For large jobs, I use a reservation: "at 14:00, 64 GPUs are kept free for A". Both are visible in the queue. Waiting without a reason is what makes people angry.
I: Who decides the quotas?
Y: Not the scheduler. Once per quarter, the managers divide the GPUs like a budget. The scheduler gives them the numbers: who used how much, who waited, who borrowed. If the platform team decides alone, every complaint about money becomes a complaint about the software.
N: The candidate separates a decision about money from a decision about order.
@end

## 8. Deep dive: all or nothing {must|6}
**The problem.** Job A needs 8 servers, and job B also needs 8. Exactly 8 are free. If A takes 4 and B takes 4, neither can start. Each waits for the other, and neither gives anything back. They wait forever. This is called a **deadlock**.

```text file="The deadlock, second by second"
10:00:00   Job A needs 8 servers. It takes servers 1, 2, 3, 4 and waits for four more.
10:00:01   Job B needs 8 servers. It takes servers 5, 6, 7, 8 and waits for four more.
10:00:02   Nothing is free. A waits for B, and B waits for A.
18:00:00   Still nothing. 64 GPUs were held for 8 hours: 512 GPU-hours, about $1,280, for no work.
```
The dashboard shows all GPUs as "assigned", so nobody notices at first. It looks like a busy cluster.

**Gang scheduling** solves it: a job gets all its GPUs in one transaction, or none.

But this brings a new problem. A big job needs 64 servers at the same time. Small jobs take every server as soon as it is free. So the big job never gets its turn.

@steps
1. When a big job reaches the front, give it a **reservation**: the servers that will be free soonest, with the expected time.
2. Small jobs may still use those servers, but only if they will **finish before** the reservation starts. This is called **backfill**.
@end

```text file="Example: backfill"
18:00   Big job needs 8 servers. 6 are free, and 2 more will be free at 20:00.
        Reservation: 8 servers at 20:00.
18:05   Small job, limit 1 hour     -> runs on a reserved server, ends by 19:05
18:10   Small job, limit 6 hours    -> would delay the big job, so it waits
```
@alt
**Stop small jobs for a while.** Start no small jobs until enough servers are free. This is simple, but the servers stay empty for hours. **Fixed days.** Large jobs always start on Monday. Everybody can plan with this, but alone it is not flexible enough.
@end

### Who pays for the reservation?
Many people say "I use reservations and backfill" and move on. I simulated it, and the result is not that simple. The test: 1,000 GPUs for two weeks, with small jobs (1 to 4 GPUs), medium jobs (8 to 32) and a few large ones (256). Together the jobs ask for 92% of all GPU time.

| Rule | GPUs used | Small jobs wait (p95) | Medium | Large |
|---|---|---|---|---|
| Strict order | 87% | 27 h | 26 h | 28 h |
| Anyone who fits, spread out | 84% | 0 h | 8 h | **62 h** |
| Anyone who fits, packed | 88% | 0.3 h | 8 h | 44 h |
| Reservation at once | 88% | **12 h** | 22 h | 26 h |
| Reservation after 24 h, and 10 servers kept for small jobs | 87% | 0.3 h | 19 h | 37 h |

@steps
1. **The use of the GPUs is almost the same in all rows.** So this number does not tell you if a scheduler is good. Look at the waiting time for each job size.
2. **Packing helps large jobs at almost no cost**: 44 hours and not 62.
3. **A reservation has a price.** The large jobs wait less, but the small jobs wait more. A person who needs one GPU for one hour now waits half a day.
4. **A few servers only for small jobs** repair that. They are 8% of the cluster, about what small jobs need.
@end

No rule makes everybody happy, because the cluster is too full. The load matters more than the rule. With the last rule:

| Jobs ask for | Small | Medium | Large |
|---|---|---|---|
| 70% of the GPUs | 0 h | 3 h | 24 h |
| 80% | 0.1 h | 8 h | 28 h |
| 92% | 0.3 h | 19 h | 37 h |

@live The interviewer pushes on the trade
I: So what do you tell the head of research, who wants no waiting *and* 95% use?
Y: I tell them that they can have one of the two. At 70% load, a medium job waits up to 3 hours. At 92%, it waits up to 19. I would show them this table and ask which waiting time is acceptable for each kind of job.
I: Large jobs still wait a day, even at 70%.
Y: Yes. 256 GPUs must become free at the same time, and jobs can run for a day. Two things help. We can stop borrowed jobs to make room, which this simulation does not do. Or we plan the large jobs in a calendar, because there are only a few per week.
N: The candidate brings a table to a debate about wishes. And names what the simulation does not include, before being asked.
@end

For backfill, each job needs a time limit. People are bad at guessing this. So stop a job when its limit is over, and show each team how wrong its guesses were.

## 9. Deep dive: which servers? {must|5}
### Avoid holes
```text file="Example: 16 GPUs are free. Can a job that needs 8 GPUs on one server start?"
Spread out    free per server: 2 2 2 2 2 2 2 2      no, although 16 are free
Packed        free per server: 0 0 0 0 0 0 8 8      yes, twice
```
GPUs that are free but cannot be used are called **fragmentation**. To avoid it, put a small job on the fullest server where it still fits. And keep notebooks and small jobs on their own servers, so that they never break up the large free blocks.

### How holes appear in an ordinary week
@story Eight people, eight notebooks
On Monday, eight researchers each open a notebook with 1 GPU. The scheduler spreads them "evenly" over 8 empty servers. Each notebook does almost nothing all day.
@end

Now 56 GPUs are free, but no server is completely free. A training job that needs one full server cannot start. Eight used GPUs block sixty-four.

| Rule | Notebooks land on | Whole servers left |
|---|---|---|
| Spread evenly (a common default for web services) | 8 servers | 0 |
| Fullest server first | 1 server | 7 |

For web services, spreading is right: if one server breaks, only a few copies are lost. For GPU jobs it is usually wrong. Use this example when the interviewer asks: "Why not take the default?"

### Stay close
In training, all GPUs exchange data after every step, and the slowest connection decides the speed. So choose in this order: the same server, then the same part of the network, then neighboring parts. For large training jobs, the same part of the network is a must. For batch jobs it does not matter.

@live The interviewer pushes on placement
I: You insist on one network block for the 64 GPUs. Is it really worth waiting for?
Y: It depends on how much the job talks. After each step, all GPUs exchange their results. Say the calculation takes 500 ms. Inside one block, the exchange takes 50 ms. Across two blocks it takes 200 ms, because other jobs use the same cables. So one step grows from 550 to 700 ms. The job runs 27% longer.
I: So for a 10-hour job?
Y: Then it takes almost 13 hours. So if a good place is free in less than 2.7 hours, it is faster to wait. If not, it is better to start now in two blocks. I would show the user both times. The job can also say what it prefers, and how long it will wait at most.
I: And for a batch job?
Y: Its GPUs do not talk to each other, so I ignore the network and fill holes with it.
N: "Always place close together" would have been a rule. Comparing the wait with the slowdown is a decision.
@end

### Match the GPU to the job
Newer GPUs speed up some models much more than others. With mixed hardware, compare the *gain* per job, not only the price.

## 10. Deep dive: stopping jobs {must|5}
**The problem.** The Video team is using GPUs that belong to the Research team, because Research did not need them. Now Research wants them back. So some of Video's jobs must stop. Which ones, and how?

### The rules
1. Only a team **within its quota** may stop others.
2. Only a team **above its quota** can lose GPUs.
3. Choose the lowest priority first, then the job that started last, because it loses the least work.
4. Live serving is never stopped.
5. Warn first: send a signal, wait 2 minutes for a checkpoint, then stop.

### The rules at work
Four servers of 8 GPUs. Research and video each have a quota of 16.

| Time | What happens | Research uses | Video uses |
|---|---|---|---|
| 0 | Video starts four jobs of 8. Nobody else needs the GPUs, so it borrows 16 | 0% | 200% |
| 1 | Research submits a job of 16. It is inside its quota, and video is above. The two newest video jobs stop and return to the queue | 100% | 100% |
| 2 | Research submits 8 more. That is above its quota, so it may not stop anyone. It waits, like the two video jobs | 100% | 100% |
| 3 | A video job ends. Video is now furthest below its quota, so a waiting video job starts | 100% | 100% |

```text file="What to write on the board"
for each waiting job, by priority, then by share of quota used, then by age:
    if it fits: start it
    else if its team stays inside its quota:
        choose jobs of teams above their quota, lowest priority and newest first
        warn them, wait 2 minutes, stop them, start this job
    else: it waits, with a reason
```

@warn Stopping too often
Two teams near their quotas can stop each other's jobs again and again. So protect every job for its first 30 minutes. And stop as few jobs as possible. If one job with 16 GPUs is enough, do not stop eight jobs with 2.
@end

### How often should a job save its work?
If you save too often, you lose time with saving. If you save too rarely, you lose more work at each failure. **Young's formula** gives a good middle: save every √(2 × time to save × time between failures).

| Job size | Fails about every | Save every | Time lost |
|---|---|---|---|
| 256 GPUs | 198 hours | 154 min | 1.3% |
| 1,024 GPUs | 50 hours | 77 min | 2.6% |
| 4,096 GPUs | 12 hours | 39 min | 5.2% |
| 16,384 GPUs | 3 hours | 19 min | 10.4% |

The table assumes that one save takes 60 seconds. The failure rate comes from Meta's Llama 3 training, see reference 1. A small job almost never fails, so one save every few hours is enough. A job on 16,384 GPUs fails about every 3 hours and loses about 10% of its time. For such a job, faster saving helps more than faster GPUs.

If the platform itself stops jobs often, use *that* interval in the formula as well.

@live The interviewer pushes on stopping
I: The team whose job was stopped says: "We lost four hours of work!"
Y: Then the job did not save its work. The rule must be known: borrowed GPUs can be taken back with a warning of two minutes. Who borrows must save. I help with a template that saves on the signal, and the start page asks: "Can this job be stopped?" If the answer is no, it gets only GPUs from the team's own quota.
I: Two minutes are not enough for a save of 20 minutes.
Y: So the job tells us how long it needs, up to 10 minutes, and the new job waits that long. If I stop it before the save is finished, I lose much more than ten minutes. But nobody can say "two hours".
I: How do you see if your rules are good?
Y: I add up the lost work: GPU-hours between the last save and the stop. If it is over 1% of all hours, the choice of jobs is bad, or people do not save. And I look at who is stopped most often. If one team is stopped 20 times a week, its quota is probably too small.
N: The rule is a contract with the users. The number at the end shows if the contract works.
@end

## Deep dive: several people on one GPU {extra|3}
A notebook uses its GPU for perhaps 5 minutes of an hour. Giving it a whole GPU wastes 90%.

| Way to share | How it works | Good | Bad |
|---|---|---|---|
| Take turns | Programs use the GPU one after another, in small slices of time | Easy, any number of users | No protection: one program can fill the memory and crash the others |
| Fixed parts (MIG) | The hardware splits an H100 into up to 7 parts, each with its own memory | Real protection | Fixed sizes. Changing them needs an empty GPU |
| Pause and move | An idle notebook is saved to CPU memory, and the GPU goes to someone else | Best use | The user waits some seconds when coming back |

**Choice:** split GPUs for notebooks, on their own servers. People only test code there, and a part of a GPU is enough. Training always gets full GPUs. A shared GPU is sometimes slower, and one slow GPU slows down all the others in the job.

```text file="What it saves"
300 notebooks, one GPU each         300 GPUs
300 notebooks, one seventh each      43 GPUs      257 GPUs free for training
```

@live The interviewer pushes on sharing
I: A notebook in a small part of the GPU needs more memory for ten minutes.
Y: With fixed parts, it gets an error: "out of memory, you have 10 GB". The page offers the next size, and the notebook moves there in about a minute, with its files but without its variables. Sizes that grow by themselves would be nicer, but the hardware cannot do that while others are using the GPU.
I: Notebooks are forgotten over the weekend.
Y: After one hour without a calculation, the user gets a message. After two hours, the notebook is saved and stopped, and one click brings it back. The rule applies to everybody, also to the boss. In my experience, this one rule frees more GPUs than any clever scheduling.
N: The simplest measure is often the strongest one. It is good to say that aloud.
@end

## Deep dive: different kinds of GPUs {extra|3}
You have 600 old GPUs and 400 new ones. Two teams have the same quota. Both want the new ones.

```text file="Speed on the new GPU compared with the old one (example)"
Team Language    large transformer model     4.0 times faster
Team Tables      small model, many files     1.3 times faster, because the disk is the limit
```
"Half of each kind for everyone" is equal, but not clever:

| Split | Language gets | Tables gets |
|---|---|---|
| Equal: 300 old + 200 new each | 300 + 200 x 4.0 = 1,100 | 300 + 200 x 1.3 = 560 |
| By gain: Language all 400 new, Tables all 600 old | 400 x 4.0 = **1,600** | 600 x 1.0 = **600** |

*Both* teams are faster, and nobody bought anything. The numbers show the work in units of one old GPU. The Gavel scheduler uses this idea, see reference 2.

In practice there are two difficulties. First, you must know how fast each job runs on each kind of GPU. Measure this in the first minutes, and remember it for the next run. Second, people compare GPUs, not results. "They got the new ones" sounds unfair, even if your team is also faster now. So show each team how much it won.

@live The interviewer pushes on GPU types
I: Team Tables says: "Your measurement is wrong, we also need new GPUs."
Y: They may be right for *some* jobs. So the measurement is per job and not per team. Each new kind of job runs five minutes on both. If a job of Tables is three times faster, it gets the new ones. And the numbers are open: everybody can see the gain of each job.
I: People could change their job so that the test looks good.
Y: They could. The speed is measured again during the real run. If a job said 4 times and reaches 1.5, it moves to the old GPUs at the next save. Cheating then brings only five minutes.
N: Open numbers and a check afterwards. Both are cheaper than a long discussion.
@end

## 11. Deep dive: when machines fail {must|5}
### Is it dead or only unreachable?
A server sends no heartbeat for 30 seconds. Maybe it is dead. Maybe only its network is broken, and the job is still running. If you now start a second copy, both copies may write to the same checkpoint.

@flow Stopping an old copy from doing damage. Click a box.
col: a|Heartbeat lost|30 s|r|Three missed in a row. The server is marked suspect, and gets no new work.
col: b|Raise the epoch|7 becomes 8|a|Written to the state store in the same transaction as the new allocation.
col: c|Start again|epoch 8|t|Other servers run the job from its last checkpoint.
col: d|Old copy wakes|epoch 7|r|It tries to save. The checkpoint service compares numbers and refuses 7, because 8 exists. The old agent then stops its processes.
edge: a>b, b>c, c>d:meanwhile
@end

This number is called a **fencing token**. It works even if the old server never hears that it was replaced.

### The same event, second by second
| Time | Old server | Scheduler and store | New servers |
|---|---|---|---|
| 14:00:00 | Network cable fails. The job keeps running, epoch 7 | | |
| 14:00:30 | Still calculating | Three heartbeats missed. Epoch becomes 8, and new servers are assigned | |
| 14:01:30 | Still calculating | | Start from the save of 13:20, epoch 8 |
| 14:20:00 | Network is back. Wants to save its work, epoch 7 | Storage: "8 exists, 7 rejected" | Running normally |
| 14:20:01 | The agent reads that its job moved, and stops the processes | The server is tested before it gets new work | |

The old server did an hour of good work since its last save, and we throw it away. That is the price for safety. Mixing two copies of one training run would be much worse.

@live The interviewer pushes on 30 seconds
I: Why 30 seconds? Why not 5, and lose less time?
Y: With 5 seconds, a short network problem looks like a dead server. If a network switch needs 10 seconds to restart, I would restart every job behind it, and all of them were fine.
I: Then why not 5 minutes?
Y: Let us compare the costs. A job with 1,024 GPUs costs about 2,560 dollars an hour, so 5 minutes of waiting cost about 210. A wrong restart costs more. We lose the work since the last save, about half an hour, or 1,280 dollars. So I wait 30 seconds. For very large jobs, I also ask a second source, such as the network switch, before I restart.
N: Timeouts look like details. Explaining both sides with costs shows real operating experience.
@end

### Bad GPUs that look healthy
Some GPUs do not die. They become slow, or calculate wrong results. One slow GPU slows all 1,024.

- Run a 2-minute test before a server joins a large job: memory, calculation and the links between GPUs.
- Compare step times inside a job. A server that is always last is suspect.
- After two failures on the same server, remove it and open a repair ticket. Do not put it back automatically.
- Keep a few spare servers ready, so a large job can replace one and continue in minutes.

### When the scheduler fails
Running jobs continue, because the agents do not need the scheduler. Only new jobs must wait until a standby takes over. That usually takes seconds. The new leader reads the database and compares it with the reports from the agents. If they do not match, the epoch decides which one is right.

## 12. Deep dive: the text-to-video version {must|6}
OpenAI is often reported to ask this version: "Design a service like Sora. Each video needs one GPU for several minutes, and there are not enough GPUs." The scheduler stays the same. The numbers and some rules change.

```text file="Capacity"
5 videos per second x 240 s each = 1,200 GPUs busy (Little's law)
At 80% utilization               = 1,500 GPUs
```

@flow One video, from request to file. Click a box.
col: a|API|returns an id|b|Answers in milliseconds with a job id. The user polls the status or receives a callback.
col: q|Fair queue|per user|a|Each user has a line. Paid users get more turns, and free users still get some.
col: w|Worker|1 GPU, 1 video|r|Takes a job with a lease of 60 seconds and renews it every 20. Saves its progress every 10 steps.
col: s|Storage|video + status|t|The file is written first, then the status changes to done. Never the other way round.
col: c|Callback|tell the user|bx|Sent at least once. The receiver uses the job id to ignore repeats.
edge: a>q, q>w:lease, w>s, s>c, w>q_:lease expired
@end

| Problem | Answer |
|---|---|
| A worker dies at minute 3 of 4 | The lease expires within 60 s. The next worker loads the saved progress and continues. Without saving, half of the work is lost on average |
| The old worker was only slow, and finishes later | The lease number is checked when the result is written. Only the current holder may finish the job |
| The user cancels | Queued: remove it. Running: the worker checks a flag after each step and stops within seconds |
| 1,500 GPUs suddenly become 900 | Stop free jobs first and save their progress. Show honest waiting times. Reject new free jobs when the wait passes a limit |
| One user sends 500 prompts | At most 3 running per user. The rest wait in that user's line |

### Fair, with names
Priya pays, so her weight is 4. Tom and Lena use the free plan, with weight 1. Each video needs 240 seconds on a GPU. After each start, we add 240 divided by the weight to the user's counter. The next GPU goes to the user with the lowest counter.

| Start | Goes to | Priya | Tom | Lena |
|---|---|---|---|---|
| 1 | Priya | 60 | 0 | 0 |
| 2 | Tom | 60 | 240 | 0 |
| 3 | Lena | 60 | 240 | 240 |
| 4, 5, 6 | Priya | 240 | 240 | 240 |
| 7 | Priya | 300 | 240 | 240 |
| 8, 9 | Tom, then Lena | 300 | 480 | 480 |

Priya gets about four times as many GPUs as each of the others. But Tom's first video starts at once. He never waits behind a hundred videos from Priya.

### One video that is interrupted
| Time | What happens |
|---|---|
| 0:00 | Worker W1 takes video 501 with lease number 1, valid for 60 s |
| 2:00 | At step 25 of 50. Progress was saved at step 20 |
| 2:10 | W1's server dies |
| 3:00 | Nobody renewed the lease. The video returns to the front of its line |
| 3:05 | W2 takes it with lease number 2 and loads step 20 |
| 5:30 | Finished. The user waited 5.5 minutes in place of 4, and saw no error |

What if W1 was not dead, only slow, and comes back at 4:00 with a result? Its lease number is 1, and the current one is 2. So the result is rejected. This is the same idea as the epoch above.

Saving the progress is cheap here. A video model works in many steps on a compressed form of the video, called a latent. It is much smaller than the finished video or the model. So continuing from a saved step is much better than starting again.

**Fair does not mean equal.** The rule is called **weighted fair queueing**. For each user we count the used GPU seconds and divide them by the user's weight. The next GPU goes to the lowest number. A user with weight 4 gets four times as much, but free users still get their turn.

@live The interviewer pushes on the video service
I: Can you put two videos on one GPU to use it better?
Y: A video model already uses the GPU fully, so two videos at once each take twice as long. The number of videos per hour stays the same, and *both* users wait longer. For text models, a batch helps, because one user alone does not fill the GPU. That is the difference. I would measure it, but my first answer is one video for each GPU.
I: Users ask: how long will it take?
Y: I can say it well, because videos have a known length: 240 seconds for this size. So: position in their own line, plus the running ones. I show a range, "6 to 9 minutes", and after each video the estimate gets better. A wrong exact number is worse than an honest range.
I: 80% of the videos are bad, and users start again.
Y: Then the best scheduler does not help. A small preview would: 10 steps at low quality in 20 seconds. The user presses "make it" only for the good ones. If this removes half of the full videos, I save 600 of the 1,200 GPUs. That is more than any other idea here.
N: The last answer leaves the scheduler and looks at the product. The largest saving is often there.
@end

## Failures, one by one {extra|2}
| What fails | How you notice | What happens |
|---|---|---|
| One server | No heartbeat for 30 s | Its jobs return to the front of the queue and restart from their last save |
| One slow GPU | Always last in its job | Replace the server at the next save |
| Scheduler | Lost leadership | A standby takes over in seconds. Running jobs notice nothing |
| Database | Writes fail | No new starts. Agents continue. Restore, then compare with what the agents report |
| Checkpoint storage | Saves fail or are slow | Do not stop any job, because it could not save. Raise an alarm at once |
| A whole network block | Many servers lost together | Pause automatic restarts first. A thousand jobs restarting at once would overload storage |

## 13. Measuring success {extra|2}
| Measure | Target | Why |
|---|---|---|
| GPUs assigned to jobs | About 85% | Shows scheduling quality. Much higher means long waits |
| GPUs doing useful work | Above 70% | A job can hold a GPU and do nothing. Notebooks often do |
| Waiting time p50 and p95, by size | Within quota: p95 under 15 min | An average hides that big jobs starve |
| Work lost to stops and failures | Under 3% | Shows whether saving and stopping rules work |

Report the first two separately. "85% assigned" with 40% useful work means that teams keep GPUs they do not use. Give idle GPUs back automatically: warn a notebook after 1 hour without work, and stop it after 2.

**Security.** Each job can only reach the data of its own team. Clear the GPU memory when the next job belongs to another team. Control which images may run and which folders they can open. These servers hold the model weights, the most valuable files of the company.

## Your turn: review this design {must|10}
A colleague proposes the platform below. I wrote it for practice, with nine problems in it. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: GPU platform v1"
 1.  Goal: keep GPU utilization above 95%.
 2.  Three schedulers run in parallel, so we have no single point of failure.
 3.  Jobs are ordered by priority: low, normal, high. Users choose it.
 4.  A job gets GPUs one by one as they become free, and starts when it has all of them.
 5.  Pods are spread evenly over the servers, as Kubernetes does by default.
 6.  When a high priority job arrives, the oldest low priority job is stopped.
 7.  If a server misses one heartbeat (10 s), its jobs are restarted elsewhere.
 8.  Jobs save their checkpoint to  s3://ckpt/{job_name}/latest .
 9.  Waiting jobs show the state "Pending".
```

@q Line 1: why is this a bad goal?
Two reasons. At 95%, the waiting times become very long, as the table above shows. And the number is easy to fake: a program can keep a GPU "busy" and do nothing useful. Measure the waiting time for each job size and the useful work. Plan for about 85% of the GPUs in use.
@end
@q Line 2: what goes wrong with three active schedulers?
All three can see the same free GPU and give it to different jobs. To avoid that, you need locks, or a rule for who wins. That is a lot of work for 0.2 jobs per second. One leader with a standby is simpler. If the leader changes, running jobs do not notice it.
@end
@q Line 3: what will all users choose?
High. After a month every job has high priority, and the field is useless. So high priority must cost something, or only a small part of the quota may use it.
@end
@q Line 4: when does this stop the whole cluster?
When two large jobs each hold half of what they need. Both wait forever, and their GPUs do nothing. **This is the worst line**, because on the dashboard the cluster looks full. A job must get all its GPUs in one step, or none.
@end
@q Line 5: what does spreading do here?
Every server then has one or two free GPUs, but no server is completely free. In the simulation, large jobs wait 62 hours, compared with 44. Use the fullest server where the job still fits.
@end
@q Line 6: find two problems.
First, the oldest job loses the most work. So stop the newest one. Second, the rule does not look at quotas. A team that uses only its own share can lose its GPUs. Only stop jobs of teams that use more than their share, and warn them first.
@end
@q Line 7: what happens when a network switch restarts?
Forty servers miss one heartbeat, and hundreds of healthy jobs restart for nothing. Wait until three are missed. And if many servers disappear at once, look for one common reason before you restart everything.
@end
@q Line 8: this one is quiet but serious. What can happen?
Two copies of one job can write to the same place: the new one, and the old one that was only cut off. Then the file `latest` can be broken, or older than before. Put the start number into the path, and let the storage reject lower numbers. There is a second problem: two users with the same job name overwrite each other's files.
@end
@q Line 9: what do users do when they see "Pending"?
They write to you. Or they submit the job three more times. Show the position, the exact reason and an expected start.
@end

@say How to give this review
"One leader, quotas and saved checkpoints: that is a solid first version. Two things worry me. Line 4 can block the whole cluster while it looks full. Line 8 can destroy a training run without any error message. Next I would change lines 5 and 6, because they decide who waits. And I would discuss the 95% goal with the teams. It means long waiting times, and they should know that before they choose it."
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Fairness | Quota with borrowing | Full cluster and a real guarantee | Teams differ greatly in value: add a price |
| Start rule | All GPUs or none | Half a training job is useless and can block others | - |
| Large jobs | Reservation after 24 h, with backfill | They cannot starve. Smaller jobs pay with waiting time | Limits given by users are too wrong to plan with |
| Small jobs | 8% of the servers only for them | Half an hour and not half a day | Small jobs grow above 8% |
| Placement | Fullest server first, small jobs apart | Keeps whole servers free | Mostly small jobs |
| Stopping | Only above quota, newest first, 2-minute warning | Least work lost, and clear rules | Saving takes longer than 2 minutes |
| Architecture | One leader and a database | 0.2 jobs per second needs no more | About 10,000 servers |
| Old copies | A number per start, checked by storage | Works even when a server is cut off | - |
| Base | Kubernetes with Kueue | Training and serving share one cluster | Unusual rules at very large size |

## Rolling it out {extra|1}
@steps
1. **Only watch.** Record who uses what for two weeks. Quotas set without data cause fights.
2. **Quotas without stopping.** Teams see their share and the reason for each wait.
3. **Borrowing and stopping.** Begin with batch jobs. Then add training jobs that save their work reliably. Test this: stop one job of each team on purpose.
4. **Reservations and network-aware placement** for large jobs.
5. **Shared with serving**, borrowing its GPUs at night.
@end

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | Kinds of jobs, targets | "Which of these may I stop?" |
| 6 to 10 | Jobs per second, dollars per 1% | "The load is small, so I keep one scheduler" |
| 10 to 18 | API, scheduler, store, agent, and one job through them | "The scheduler writes decisions, agents carry them out" |
| 18 to 35 | Fairness, all or nothing, stopping | Use the two-team example with real numbers |
| 35 to 41 | A server that is cut off but alive | "The epoch stops the old copy from writing" |
| 41 to 45 | Decision log | "I would first run it in watch-only mode" |

## 14. Follow-up questions {extra|6}
@q A team says it always waits, but the dashboard shows 85% use. Who is right?
Probably both. Look at the 15% that is free. If there are one or two free GPUs on each server, a team that needs full servers cannot use them. Check the waiting time for each job size, and the stored reasons. The solution is to put small jobs together on fewer servers. Buying more GPUs is not the solution.
@end
@q Can live serving and training share the same GPUs?
They can share the cluster, but not the same GPU at the same time. At night, serving needs fewer servers, so training can borrow them. These jobs must be able to stop within 2 minutes. The morning traffic is easy to predict, so give the servers back before it starts. Keep the model weights on the local disks. If not, serving needs too long to come back.
@end
@q How would you scale to 100,000 GPUs?
I would not make one scheduler bigger. I would split the cluster into parts of about 10,000 GPUs, each with its own scheduler and database. A small layer above decides which part gets a job. If one part fails, the others continue. The price: a job that is larger than one part needs special treatment. So keep one part for the largest training jobs.
@end
@q Two schedulers think they are the leader. What happens?
Every decision is also checked against the number of the current leader. The old leader has an old number, so its writes fail. And even if both could write, the database does not allow two jobs on one GPU. Two protections are right here, because a double booking destroys expensive work.
@end
@q How do you stop teams from asking for more quota than they need?
Show the use, and give the quota a price. Every week, show each team its guaranteed, used and unused hours. Let teams pay for the guarantee, not only for the use. If a team uses less than half of its quota for a month, reduce it. The team does not lose much, because it can still borrow.
@end
@q A 1,024-GPU job has waited two days. What do you do?
First check that the job can ever fit. Are there enough working servers of this type in one part of the network? Then give it a reservation, and allow only backfill on these servers. Move the jobs that can stop. Tell the owner when it will probably start. If this happens every week, plan fixed days for large jobs.
@end

## 15. How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Fairness | Priority queue | Quota, borrowing and return | Prices priority, and handles teams that game the rules |
| Large jobs | Waits for enough GPUs | All or nothing, reservation, backfill | Measures starvation by size, and plans windows |
| Failure | Restarts the job | Checkpoints, leases, epochs | Finds slow GPUs, keeps spares, sets the save interval from data |
| Architecture | Many services and queues | One leader and a database, with numbers to justify it | Cells, and what to reuse instead of build |

@keys Remember these five
- Keep the rules (who gets a GPU) apart from the machinery (how jobs start and stop).
- All GPUs or none, in one transaction.
- Borrowing keeps the cluster full, and stopping jobs makes borrowing safe.
- Every start has a number, so an old copy can never write.
- "Assigned" and "useful" are two different measures.
@end

@refs
1. Meta AI, "The Llama 3 Herd of Models", 2024. Meta described training its 405B model on 16,384 H100 GPUs and listed every stop during 54 days. There were 419 unexpected stops, about one every 3 hours, most of them from hardware, and still more than 90% of the time was useful training. The lesson: at this size failure is a normal event, and automatic recovery decides how much you get from the hardware. [Paper](https://arxiv.org/abs/2407.21783)
2. Narayanan et al., "Gavel", OSDI 2020. The authors built a scheduler for clusters with several GPU types and adapted known fairness rules to use each job's real speed on each type. On a small physical cluster the goals improved by up to 1.4 times, and in simulation average completion time improved by up to 3.5 times. The lesson: giving every team "equal GPUs" is not equal when the GPUs differ. [Paper](https://www.usenix.org/conference/osdi20/presentation/narayanan-deepak)
@end
