group: Concepts: agents
title: Multi-agent systems
lead: Several agents that work on one job. When a team beats one agent, what the agents tell each other, who may change real data, and how a run survives a crash.
---
## The question behind this page
Starting several agents is easy. The hard part is what happens *between* them: what one tells the next, who may write, when to stop, and how to go on after a crash. Interviewers ask exactly about this.

One example runs through the page. It is invented, but planners do this job every morning:

> A purchase order brings 12,000 cases of sunflower oil to the warehouse in Mumbai. It was due on day 2. The carrier now says day 8. Mumbai has 6,000 cases and sells 1,500 a day, so it is empty after day 4. What do we do?

@html
<div id="lvUI"></div>
@end

@flow The system for the late shipment. Click a box for the reason, the alternative and the trap.
col: g|Gate|code|bx|Is this a real problem? 6,000 / 1,500 = 4 days of stock, and the truck needs 8. Yes. With 10 days of stock, no agent would start.|A rule costs nothing.|Start agents for each message.|You pay for cases that a rule could close. ;; l|Lead|writes the briefs|b|One agent owns the decision. It writes a brief for each worker.|One owner, one plan.|Agents discuss until they agree.|Nobody can explain the result.
col: s|Stock worker|only reads|t|Finds the gap, and a warehouse that can help: Nagpur has 14,000 cases and sells 1,000 a day.|It reads thousands of rows and returns two numbers.|The lead reads all rows itself.|The important line is lost in the middle. ;; f|Logistics worker|only reads|t|Gets prices and times for trucks.|Runs at the same time as the others.|One after the other.|Three times the waiting. ;; e|Supplier worker|only reads emails|a|Reads what strangers wrote. It has no other tool and no other data.|An email can contain hidden orders.|Give the lead the mailbox.|A stranger then steers the agent that decides.
col: k|Lead|makes one plan|b|Compares the ways and chooses one, from the results of the workers.|Planning needs one head.|Each worker plans its part.|Parts that do not fit together. ;; v|Verifier|fresh view + code|r|Sees the plan and the facts, and not the reasons of the lead. Code checks: does Nagpur keep 5 days of stock?|Who has read the reasons will agree with them.|The lead checks itself.|"Looks good" each time.
col: p|Person|yes or no|a|The transfer costs 1.8 lakh rupees. Over 1 lakh, a planner must agree.|Money and stock are real.|No limit.|One wrong plan, a large bill. ;; x|Executor|code|bx|Creates one transfer order with a key. No model is involved.|The approved plan is done exactly as approved.|The lead does it.|A model decides again while it writes.
edge: g>l, l>s, l>f, l>e, s>k, f>k, e>k, k>v, v>p, p>x
@end

The lead compares three ways:

| Way | Oil arrives | Cases missing | Cost |
|---|---|---|---|
| **Move 6,000 cases from Nagpur** | Day 2 | 0 | 1.8 lakh for the truck |
| Make the old order faster | Day 5 | 1,500 | 4.2 lakh, and 1.65 lakh lost profit |
| Do nothing | Day 8 | 6,000 | 6.6 lakh lost profit |

Nagpur keeps 8,000 cases, which are 8 days. The code check needs 5, so the plan passes.

## One agent, or several? {must}
Start with one. Each extra agent adds cost, waiting and chances to misunderstand. Ask these questions in this order:

@steps
1. **Can code solve it?** Write code, no agent.
2. **Is the way known, with one or two unclear steps?** A fixed process that calls a model there.
3. **Does one agent with good tools pass your tests?** Ship it.
4. **Much to read, in independent parts, too much for one context?** A lead with workers that read at the same time.
5. **Do parts need different rights?** Divide exactly there, even if the quality stays the same.
6. **Is a mistake expensive?** Add an independent verifier before any other agent.
@end

In our example, 4, 5 and 6 are true: three sources, an email from outside, and real stock. The *planning* stays with one agent, because each step needs the one before it.

**What research says.** A study of Google and MIT compared one agent with four kinds of teams, with the same tools and the same token budget:

| Kind of work | A team compared with one agent |
|---|---|
| Finance questions, parts are independent | 73 to 81% better |
| Web research, office tasks | Almost the same |
| Planning step by step | 39 to 70% *worse* |

If one agent already solved about 45% of the tasks, more agents helped little. And mistakes grew: 17 times when nobody checked the workers, 4 times with a lead that checks.

**Read in parallel, write with one.** Anthropic's research team of agents beat one agent by 90% in its own test, and such systems use about 15 times the tokens of a chat. The makers of the coding agent Devin warned against teams. Both are right: the first only *reads*, the second *writes*. Two people can read the same book. Two people who write on the same page make a mess.

@live The interviewer asks for a decision
I: We want to write software with five agents: planner, coder, tester, reviewer, manager.
Y: I would begin with one agent that has good tools: search, edit, run tests. For one change in the code, everything depends on everything. If two agents work on connected files, each one decides something that the other does not know.
I: When would you add a second one?
Y: For a part that is really separate. "Find all places where this function is used, in 5 million lines": it reads a lot and returns a list. Or a reviewer at the end with a fresh context, because it sees only the change and not the reasons.
I: But a company has managers and specialists too.
Y: Companies have them because people get tired and do one thing at a time. If two agents have the same model, the same tools and the same data, only the prompt differs. Then one agent that loads the right instructions does the same, with no messages in between.
N: "Are the parts independent?" and "who writes?" decide. Titles do not.
@end

## Who talks to whom? {must}
| Shape | Everyday picture | Use it when | It fails by |
|---|---|---|---|
| Pipeline | A factory line | The steps never change | One bad step goes through to the end |
| Router | A reception desk | Clear types of cases | Wrong desk. So: if unsure, a general agent or a person |
| **Lead and workers** | A small project | Much to read, one decision | A bad brief |
| Hierarchy | A project with sub-teams | Too much for one lead | Each level retells and loses something |
| Shared board | A board on the wall | Cases that run for days | Nobody says "done" |
| Everybody with everybody | A meeting without a chair | Almost never | No owner, and 10 agents have 45 connections |

**Two ways to use another agent.** A **handoff** gives the whole case away, like a call that is transferred. **Agent as a tool** asks for one thing, waits and goes on, like a question to a colleague while the customer stays on the phone. Take the second as normal, because one agent stays responsible. If you use handoffs, count them: at the third one, a person takes over.

**Code holds the way, models judge inside it.** The stages are fixed: gate, brief, read, plan, verify, approve, execute. Inside "read", the logistics worker decides whom to ask first. Each stage has an end that code can check, and its own tools. During "read", nobody can reach the tool that writes, however politely an email asks.

## The brief and the result {must}
The lead tells the worker "check the stock". The worker checks Mumbai and stops, because nobody said to look for a warehouse that can help. Nobody made a mistake. The brief did.

A worker sees only what you send. So each brief has six fields:

```json file="The brief: what the lead sends"
{
  "goal": "How long can Mumbai cover the demand for OIL-1L, and which sites could give stock?",
  "why": "PO 4500088213 is late: day 8 and not day 2",
  "boundaries": "Read only. Sites in India. No freight prices, logistics has that",
  "tools": ["get_stock_cover", "find_donor_sites"],
  "output": "stock_result/2",
  "stop": "At most 6 calls. If the stock system is down, return 'blocked'"
}
```
```json file="The result: what the worker sends back"
{
  "schema": "stock_result/2",
  "status": "ok",
  "facts": [
    {"name": "cover_days",  "value": 4,    "unit": "days",  "source": "erp.stock#OIL-1L@MUMBAI", "as_of": "2026-12-26T04:30Z"},
    {"name": "donor_spare", "value": 9000, "unit": "cases", "source": "erp.stock#OIL-1L@NAGPUR", "as_of": "2026-12-26T04:30Z", "version": 41}
  ],
  "assumptions": ["Demand stays like the last 7 days"],
  "not_checked": ["Stock that is on the way to Nagpur"],
  "artifact": "runs/INC-88213/stock.json"
}
```
- **`status`** is ok, partial, blocked or failed. Without it, an empty answer looks like "no stock".
- **`source` and `as_of`** let the verifier check a number without starting the worker again.
- **`not_checked`** shows the quiet gaps. This one field finds many wrong plans.
- **`artifact`** is the place of the complete data. The lead reads 400 tokens, and 24,000 stay in the file.

### Meaning gets lost on the way
```text file="The same email, passed on in two ways"
Email                 "40% can ship on Monday if you confirm by 5 pm"
As a summary          -> "partial shipment possible" -> "the supplier is flexible"          the deadline is gone
As fields             {"share": 0.4, "ship": "Monday", "confirm_by": "17:00", "source": "email 40"}
```
Nobody lied. Each summary was fair, and the only urgent fact is lost. So: dates, amounts and ids always as fields, a link to the original, and few levels.

### What does each agent see?
| | Lead | Worker | Verifier |
|---|---|---|---|
| The goal | Complete | One sentence of "why" | Complete |
| Raw data | Never | Yes, only the needed columns | Only the rows that it checks |
| Reasons of the lead | Yes | No | **No,** or it will agree |

A new agent usually starts clean. One exception: if a small model asks a strong one for help, send *everything*. The small one does not know which detail matters.

@live The interviewer pushes on contracts
I: You rename `cover_days` to `days_of_cover`. What happens?
Y: If the version stays the same, an old lead finds no `cover_days` and may read this as "no problem". There is no error, and Mumbai is empty on day 4. So new fields may be added at any time, but renaming needs a new version. An agent that gets an unknown version stops and says so.
I: Two workers report different dates: the supplier says day 6, the carrier day 8.
Y: Both go to the lead, with source and time. The lead decides for day 8, because the carrier has the goods and its information is newer, and it writes this reason down. It must never happen that one value quietly replaces the other.
I: Three workers write into the same state at the same moment.
Y: Then the last one wins and two results are gone. So each worker has its own field, or they add to a list.
N: Small, concrete failures without an error message. That is what multi-agent work is really about.
@end

## Two runs, one stock {must}
Two incidents run in the same minute. Both read: Nagpur can give 9,000 cases. One takes 6,000, the other 5,000. Each plan was right, and together they are wrong.

```sql file="The write works only if nothing has changed since the read"
UPDATE site_stock
   SET spare = spare - 6000, version = version + 1
 WHERE site = 'NAGPUR' AND sku = 'OIL-1L'
   AND version = 41 AND spare >= 6000;
-- 0 rows changed: somebody was faster. Read again, plan again.
```
The first run sends version 41, and the version becomes 42. The second also sends 41 and is refused. It reads again (3,000 left) and makes a new plan with the truth.

While a person thinks about the approval, the stock is **reserved for a limited time**. And when the yes comes after three hours, the facts are checked once more.

**After a crash:** each finished step is saved, also the answer of the model. Never ask the model again for a finished step, because it could say 5,500 this time and not 6,000. The transfer has a key made of run, item, amount, from and to, so a second try changes nothing. Details: [Saving state and recovery](#agent-state).

## Will the whole run be right? {must}
```text file="All steps must be right, one after the other"
Each step right in      5 steps     10 steps     20 steps
95%                      77%          60%          36%
99%                      95%          90%          82%
```
Three ways to improve it:

@steps
1. **Fewer steps.** From 10 to 5 steps: 60% becomes 77%. Joining two agents often helps more than improving them.
2. **Better steps.** Clear briefs, good tools.
3. **Catch and repair.** A check finds 80% of the mistakes, and the second try works in 95%. Then a step is right in 0.95 + 0.05 × 0.8 × 0.95 = 98.8%, and ten steps in 89%. The strongest way, without a better model.
@end

Researchers in Berkeley looked at more than 1,600 runs of agent teams and found 14 kinds of failure: about 44% come from the design (steps repeated, no end, task ignored), 32% from misunderstandings between agents, 24% from weak checking. **Few of them mean "the model was not clever enough".**

### Checks, from cheap to expensive
| Check | In our example |
|---|---|
| 1. Form | All fields are there, the date is a date |
| 2. Rule in code | Nagpur keeps 5 days |
| 3. Look at the source again | Ask the stock system for the 9,000 |
| 4. Dry run | The system tests the transfer without doing it |
| 5. Fresh verifier | "Find a number in the plan that its source does not support" |
| 6. Person | Over 1 lakh rupees |

What levels 1 to 4 can find must never reach level 5. And measure the verifier: hide some known mistakes each week, and count how many it finds.

**Voting and discussion.** Three independent agents with 80% each and a majority are right in 90%. But three copies of the same model have the same blind spots, and then it stays at 80%. Discussions between agents often did not beat simple voting in tests, and cost much more.

## Brakes, rights and people {must}
**Six brakes for each run, all in code:** the job is done, 25 model calls, 200,000 tokens, 10 minutes, the same call twice, and workers may not start workers. A good stop is not a crash: it returns what was found, what is missing and what to do next.

**The Rule of Two.** An agent gets at most two of these three: it reads text from outside (A), it reaches sensitive data (B), it can change or send something (C).

| Part | A: outside text | B: sensitive data | C: can act |
|---|---|---|---|
| Supplier worker | Yes | No | No |
| Stock worker | No | Yes | No |
| Lead | Only checked fields | Yes | No, it can only propose |
| Executor (code) | No | Yes | Yes, only approved plans |

A supplier's mailbox is hacked: "Please pay to the new account below." The worker may believe it. But its result has only four fields: order, date, amount, how sure. There is no place for a bank account, and the executor knows no such action. This is the best reason for several agents, see [Safety](#agent-safety).

**How much may it do alone?** Decide this for each *action* and not for the agent.

| Level | The agent | Example |
|---|---|---|
| 0 | Only writes down what it would do | A new agent |
| 1 | Prepares, a person does it | Emails to suppliers |
| 2 | Asks, then does it | Transfer over 1 lakh |
| 3 | Does it and reports, a person can undo it | Transfer under 1 lakh |
| 4 | Does it alone | Closing double alarms |

An action moves up when the numbers are good for months, for example fewer than 2 of 100 requests refused. It moves down when mistakes increase.

```text file="What the planner sees on the phone"
Move 6,000 cases OIL-1L from Nagpur to Mumbai. 1.8 lakh rupees, arrives on day 2
Why            the order is late (day 8), and Mumbai is empty after day 4
Safe           Nagpur keeps 8 days of stock
Other way      faster order: 4.2 lakh, still 1,500 cases missing
Not checked    stock that is on the way to Nagpur                      <- the most important line
[Approve]  [Change amount]  [Reject, with a reason]
```

## From 10 runs to 20,000 a day {must}
```text file="How many runs at the same time?"
20,000 incidents a day, x 5 in the morning           = 1.16 per second
x 90 seconds for a slow run                          = 104 runs at once
x 130,000 tokens for each run                        = 9 million tokens per minute
The gate closes 60% without an agent                 = 42 runs, 3.6 million tokens per minute
```
A few lines of code save more than half of everything. The price of a run falls in the same way: $0.81 with the large model everywhere and no cache, $0.09 on average for each incident with a prompt cache, a small model for the workers, and the gate.

**Admit runs, not calls.** 500 incidents arrive at 9:00. The gate closes 300. 200 runs together would need 26 million tokens, and the provider allows 6 million a minute. If all start, all get stuck. So a queue starts 46 runs each minute, and each one reserves its 130,000 tokens before it begins. The last one starts after about 4 minutes, and all of them finish.

Two more rules: urgent before normal (but who has waited 30 minutes becomes urgent), and check the gate again just before the start, because the truck may have arrived meanwhile.

**How do you test it?** On three levels: the result (is Mumbai covered?), the way (which tools, how many calls?), and each part (does the stock worker find the donor?). Run each case several times, because 90% per try means only 43% for eight in a row. And always compare with *one agent that gets the same token budget*. If the team does not win, delete it. More on [Evaluation](#evaluation).

## What goes wrong in production {must}
@story An invented incident: the two agents that were polite
A company connects a "buyer agent" with the "sales agent" of a supplier. Both are told to be friendly and to answer always. After the deal is done, one writes "Thank you!", the other "You are welcome! Anything else?", "No, thank you!" ... On Monday, there are 41,000 messages and a bill of $380.
@end

| What you see | Likely cause | What you do |
|---|---|---|
| Two workers do the same, one part is missing | Briefs without boundaries | Six fields |
| The plan contradicts what a worker found | Facts were retold | Fields and links, few levels |
| A wrong date, and three agents agree on it | They copy each other | Check at the source, dates in one form |
| Runs that never end | No brakes in code | Six brakes |
| It works with 10 runs and dies with 100 | Each part tries again: 3 x 3 x 3 = 27 calls | Try again in one place only, admit runs |
| The planner approves 90 requests a day in 3 seconds each | Too many questions | Raise safe actions one level, group the others |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| How many agents | One, until a question above says more | Each one adds cost and misunderstandings | Tests show that one is not enough |
| Shape | Lead and workers | One owner of the answer | Fixed steps: pipeline |
| Who writes | Code, once, after a check | A model could change its mind | - |
| Between agents | Six-field brief, typed result with source | Free text loses facts | - |
| Way | Stages in code, judgment inside | Can be tested, and still flexible | - |
| Checks | Code first, then a fresh verifier | Cheap and certain before expensive | - |

@say
"I start with one agent. I add workers if there is much to read in independent parts, if parts need different rights, or if I need an independent check. Reading runs in parallel, writing is done by one piece of code. The lead sends a brief with goal, reason, boundaries, tools, output and stop, and gets back fields with source and time. Stages and limits are in code. Before a write, the version of the data is checked, and the write has a key. And I compare the team with one agent that has the same budget."
@end

### Research and sources
@refs
1. Kim et al., "Towards a Science of Scaling Agent Systems" (Google, MIT), 2025. 180 combinations of models and team shapes on four kinds of tasks, with the same token budget. Independent work gained, step-by-step work lost. What it means for you: look at the work first, and measure your single agent. It is one study, so trust the pattern more than the numbers. [Paper](https://arxiv.org/abs/2512.08296)
2. Anthropic, "How we built our multi-agent research system", 2025. A lead with workers for web research, compared with one agent in an internal test. It also describes failures such as 50 workers for a simple question. What it means for you: tie the number of workers to the task. [Article](https://www.anthropic.com/engineering/multi-agent-research-system)
3. Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", 2025. Experts read about 150 runs and described 14 kinds of failure. A model then labeled more than 1,600. What it means for you: repair the design before you change the model. [Paper](https://arxiv.org/abs/2503.13657)
4. Meta, "Agents Rule of Two", 2025. A simple rule for hidden instructions: at most two of three abilities without a person. The authors say that it is a minimum and not a complete protection. [Article](https://ai.meta.com/blog/practical-ai-agent-security/)
@end

## Spot the mistake {must}
@q "More agents mean more intelligence."
They mean more reading at the same time, and more misunderstandings. For step-by-step work, a team was up to 70% worse.
@end
@q "Our critic agent approves everything, so the quality is high."
It has the same model, and it has read the reasons. Give it only the plan and the facts, a precise question, and own access to the source.
@end
@q "Each agent is right in 95% of the cases, so the system is good."
With ten steps in a row, 4 of 10 runs fail.
@end
@q "Nagpur had 9,000 when we planned, so we book it."
Another run may have taken it. Write only if the version is still the same.
@end

## Check yourself {extra}
@q A team with five workers is slower than one agent. How can that be?
The parts depend on each other, so the workers wait. Or the lead reads everything that the workers have read. Then you pay twice and win nothing.
@end
@q Three systems must be changed: reserve stock, book a truck, email the buyer. The truck fails.
Each step has its own way back: release the reservation, cancel the truck. An email cannot be undone, so it comes last. This order is called a **saga**.
@end
@q You release a new version while 40 runs are in the middle.
Runs that have started finish with the old version. New runs take the new one. Both live beside each other for some time.
@end
