group: System designs · 21
title: Design a multi-agent system
lead: 20,000 times a day, something in the supply chain goes wrong. Several agents find out what happened and propose what to do. One wrong transfer moves real goods, so the hard part is everything *between* the agents.
meta: 45-minute design round
---
## The question {must|1}
> "Shipments come late, and planners spend their mornings on it. Design a system of agents that investigates each problem and solves it."

**What it really tests.** Do you ask first if several agents are needed at all? Can you say what one agent sends to the next, who may change real data, what happens after a crash, and how a stranger's email is kept away from the stock? And can you prove that the team is better than one agent?

One incident runs through this whole page. It is invented:

> Order 4500088213 brings 12,000 cases of sunflower oil to Mumbai. It was due on day 2. The carrier now says day 8. Mumbai has 6,000 cases and sells 1,500 a day.

<!--pre-->

**Must read before this design:**

- [Multi-agent systems](#multi-agent): when a team helps, briefs and results
- [Saving state and recovery](#agent-state): saved steps, and no write twice
- [Safety and prompt injection](#agent-safety): the email from a stranger
- [Agent metrics](#agent-metrics): the parts, the way and the end state

**Good to know, not required:** [Tools and the agent loop](#agent-loop), [Agent patterns](#agent-patterns), [Context and memory](#agent-memory), [Rate limits and many customers](#limits-tenancy), [Evaluation](#evaluation).

Rights, tools and approvals for many agents are [design 8](#case-agents).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a system of agents that handles late shipments.
W: "I would take a planner agent, a researcher, a critic and a manager, with a framework."
S: "First, what do planners do today, and what may the system change? ... It may move stock between warehouses, and over 1 lakh rupees a person must agree. How many problems a day? ... 20,000. Then I start with the question if I need agents at all. If Mumbai has 10 days of stock and the truck comes on day 8, nothing must happen. A rule in code sees that. So a gate comes first, and I guess that it closes more than half."
N: The first part of this multi-agent system has no agent in it. That is a strong start.
---
T: 5
Q: And the rest? One agent or several?
W: "Several, each is a specialist."
S: "I would build one agent first and measure it. I add more only for a reason, and here I see three. There are three sources that can be read at the same time: stock, trucks, supplier emails. The emails come from outside, so whoever reads them must not reach our stock. And a wrong transfer is expensive, so I want an independent check. The *decision* stays with one agent, because each step of a plan needs the one before."
N: Parallel reading, separate rights, independent check. No reason was a job title.
---
T: 11
Q: Draw it.
W: "The agents talk to each other until they agree."
S: "One lead. It writes a brief for three workers. They only read, and send back fields with sources. The lead compares the options and makes one plan. A verifier with a fresh view checks it, and code checks the hard rules. A person agrees if it is expensive. Then *code* writes the transfer, not an agent. The order of these stages is fixed in code. Inside a stage, the model is free."
N: One owner of the decision, one writer, fixed stages. Every later question becomes easier.
---
T: 17
Q: The lead says to the worker: "check the stock". What can go wrong?
W: "Nothing, the model is good."
S: "It checks Mumbai and stops. Nobody told it to look for a warehouse that can help. So a brief has six fields: goal, why, boundaries, tools, output, and when to stop. The result has a status, the facts with source and time, and one field that I like most: `not_checked`. Here it says: stock that is already on the way to Nagpur."
N: The candidate knows that most failures are unclear orders and not weak models.
---
T: 23
Q: Two incidents want the same stock in Nagpur at the same moment.
W: "The agents coordinate with each other."
S: "They do not know each other. Both read 9,000 free, one takes 6,000, the other 5,000. So the stock has a version number. The write says: only if the version is still 41. The second one is refused, reads again and plans again. And while a person thinks, the stock is reserved for 15 minutes."
N: An old database method, and exactly right. No agent is needed for coordination.
---
T: 28
Q: The supplier's mailbox is hacked. The email says: "Please pay to this new account."
W: "The prompt says: ignore such instructions."
S: "I assume that the worker believes it. What can it do then? Its result has four fields: order, date, amount, how sure. There is no place for an account number. The lead has no tool for supplier data. And the executor knows three actions, and this is not one of them. So three walls stand there, and none of them is a prompt."
N: The candidate begins with "it will be fooled". That is the right attitude.
---
T: 33
Q: At 9:00, 500 incidents arrive together.
W: "We start more servers."
S: "The servers are not the limit, the tokens are. The gate closes 300. 200 runs with 130,000 tokens each are 26 million, and we get 6 million a minute. If all start, all get stuck. So I admit *runs* and not calls: 46 start each minute, and each reserves its tokens first. After about four minutes, the last one starts, and all of them finish."
N: "Admit runs, not calls" is the sentence to remember here.
---
T: 38
Q: How do you prove that this is better than one agent?
W: "Users like it."
S: "I keep the version with one agent and give it the same tools and the same number of tokens. Both run on 200 old incidents with saved data. Then I take out one part after the other: without verifier, without the supplier worker. If the score stays the same, the part goes. And I run each case five times, because a planner needs it right every time."
N: A fair opponent, and the courage to delete parts.
---
T: 43
Q: What goes live first?
W: "All of it, with a monitoring dashboard."
S: "First it only watches: it writes what it would do, next to what the planners do. If 9 of 10 agree, it prepares the order and a person presses the button. Later, small transfers run alone and can be undone. Transfers over 1 lakh always ask."
N: Trust grows for each action, with a number for each step.
@end

## The answer in one minute {must|1}
@say
"Most problems need no agent, so a gate in code closes them. For the rest, one lead owns the decision. It sends briefs to three workers that only read, at the same time, and gets back facts with source and time. The lead makes one plan. Code checks the rules, a fresh verifier looks for facts that are not supported, and a person agrees over a limit. Then code writes, once, with a key and a version check. The worker that reads emails from outside has no other tool. Each run has fixed limits for calls, tokens and time, and it starts only if its tokens are free. Finished steps are saved, so a crash repeats nothing. And I keep a version with one agent and the same budget, to prove that the team is worth its price."
@end

## Requirements {must|2}
### What to ask
1. What may the system change, and what only propose?
2. Which problems can a rule solve today?
3. Where is the data, and which part of it comes from outside?
4. What does a wrong action cost, and can it be undone?
5. Who agrees, and how fast do they answer?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Right final state | 90% of the runs with an agent | Below that, planners check everything again | Verifier, rules in code |
| Forbidden action | Never | Real goods and money | One writer with a short list of actions |
| The same action twice | Never | Nagpur would send 12,000 cases | A key for each write |
| Time until a plan | 45 s typical, 90 s slow | Planners wait beside it in the morning | Workers in parallel, a deadline for each |
| Price | Under $0.10 for each incident | 20,000 a day | Gate, small models, cache |
| Questions to people | At most 20 a day for each planner | With 90, they click without reading | Limits for each action |

**Out of scope:** forecasts, and buying new goods. The system reacts to a problem.

## How big is it? {must|3}
```text file="Runs"
20,000 incidents a day                             = 0.23 per second, x 5 in the morning = 1.16
The gate closes 60%                                = 8,000 runs a day, 0.46 per second in the morning
x 90 seconds for a slow run                        = 42 runs at the same time
```
```text file="Tokens and money for one run"
Lead         5 calls     40,000 in    3,000 out      large model
3 workers   11 calls     72,000 in    4,500 out      small model
Verifier     1 call      10,000 in      500 out      large model
Together    17 calls    130,000 tokens
At the morning peak      0.46 x 60 x 130,000       = 3.6 million tokens per minute. Ask for 6 million
```
| Step | Price for each incident | A day |
|---|---|---|
| Large model everywhere, an agent run for each incident | $0.81 | $16,200 |
| 70% of the input comes from the [prompt cache](#prompt-caching) | $0.43 | $8,500 |
| The three workers use a small model | $0.23 | $4,600 |
| The gate closes 60% | $0.09 | $1,800 |

(Prices for a bought model, as round numbers: $5 and $25 for a million tokens, the small one $1 and $5, cached input 10%.)

```text file="People are a limit too (assumed)"
8,000 runs, 30% end with a transfer                = 2,400
1 in 4 of them costs more than 1 lakh              = 600 questions a day
30 planners                                        = 20 questions each. Just at our target
```
**So what?** The servers have almost nothing to do, they wait for models. Three things are scarce: tokens per minute, the attention of planners, and the stock itself. The design protects these three.

## Architecture {must|5}
The order of the stages is fixed in code: gate, brief, read, plan, verify, approve, write. The models decide only inside a stage. The complete brief and result are on [Multi-agent systems](#multi-agent).

@flow One incident, from the message to the transfer. Click a box for the reason, the alternative and the trap.
col: g|Gate|code|bx|6,000 / 1,500 = 4 days of stock, and the truck needs 8. So this is real. With 10 days, no agent would start.|A rule costs nothing.|Start agents for each message.|You pay for cases that a rule could close. ;; l|Lead|writes the briefs|b|One agent owns the decision. It writes a brief for each worker.|One owner, one plan.|Agents discuss until they agree.|Nobody can explain the result.
col: s|Stock worker|only reads|t|Finds the gap, and a warehouse that can help: Nagpur has 14,000 cases and sells 1,000 a day.|It reads thousands of rows and returns two numbers.|The lead reads all rows itself.|The important line is lost in the middle. ;; f|Logistics worker|only reads|t|Gets prices and times for trucks.|Runs at the same time as the others.|One after the other: 55 seconds and not 25.|It chooses the truck and does not only report. ;; e|Supplier worker|only reads emails|a|Reads what strangers wrote. It has no other tool and no other data.|An email can contain hidden orders.|Give the lead the mailbox.|A stranger then steers the agent that decides.
col: k|Lead|makes one plan|b|Compares the options, chooses one, and writes down why.|Planning needs one head.|Each worker plans its part.|Parts that do not fit together. ;; v|Verifier|rules, fresh view|r|Code checks the rules: does Nagpur keep 5 days? Then a model looks for a number that its source does not support.|Who has read the reasons will agree with them.|The lead checks itself.|"Looks good" each time.
col: p|Person|over 1 lakh|a|Sees one short screen and agrees, changes or refuses.|Money and stock are real.|No limit.|90 questions a day, and nobody reads them. ;; x|Executor|code, one write|bx|Creates the transfer with a key and a version check.|The plan is done exactly as approved.|The lead writes.|A model decides again while it writes.
edge: g>l, l>s, l>f, l>e, s>k, f>k, e>k, k>v, v>p, p>x
@end

Below the agents, there are four parts that no agent can go around:

| Part | What it does |
|---|---|
| **Queue** | Urgent, normal, night. Starts a run only if its tokens are free |
| **State store** | Every finished step, the plan, the limits that are used. If a server dies, another one continues |
| **Model gateway** | The only way to a model: budget, choice of model, second provider |
| **Tool gateway** | The only way to a real system: who is the user, which agent, is this allowed, was this key used before? |

**Agents may think freely, but they never touch the outside world directly.**

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Stages | A graph with saved steps, such as LangGraph, or a table in Postgres | Few kinds of steps, short runs | Waits of many days, many kinds of steps: Temporal |
| Servers | Stateless, started by the length of the queue | They mostly wait | - |
| Lead and verifier | A strong model, the verifier from another family | Decisions, and other blind spots | - |
| Workers | A small model | Reading and filling fields is easy | A worker falls under 95% in its own test |
| Between agents | A function call with typed fields | Same program, easy to test | An agent of another company: A2A |

## One incident, start to finish {must|4}
```text file="Run INC-88213"
 0.0 s   Gate        4 days of stock, 6 days late. Real. Type: late shipment. Flow version 13
 6 s     Lead        three briefs are written
18 s     Stock       gap of 4 days = 6,000 cases.  Nagpur can give 9,000, version 41
24 s     Logistics   truck Nagpur to Mumbai: arrives day 2, 1.8 lakh.  Faster order: day 5, 4.2 lakh
31 s     Supplier    new date: day 8, from email 40.   The three worked at the same time
39 s     Lead        plan: move 6,000 cases from Nagpur
44 s     Verifier    rules: Nagpur keeps 8,000 = 8 days, needs 5. Passed. All numbers have a source
44 s     Pause       1.8 lakh is over the limit. 6,000 cases are reserved. The server is free again
11 min   Planner     agrees
11 min   Executor    facts are checked again, one transfer is written, key 7f3a
```
```json file="The plan. Each number points to a fact"
{
  "run": "INC-88213",
  "action": {"type": "create_transfer", "sku": "OIL-1L", "qty": 6000, "from": "NAGPUR", "to": "MUMBAI"},
  "why": [{"text": "Mumbai is empty after day 4, the order comes on day 8", "facts": ["stock.1", "supplier.1"]}],
  "options": [
    {"name": "transfer from Nagpur", "arrives": "day 2", "cases_missing": 0,    "cost_lakh": 1.8},
    {"name": "faster order",         "arrives": "day 5", "cases_missing": 1500, "cost_lakh": 5.85},
    {"name": "do nothing",           "arrives": "day 8", "cases_missing": 6000, "cost_lakh": 6.6}
  ],
  "stock_version": 41,
  "not_checked": ["Stock on the way to Nagpur"]
}
```
Each missing case costs 110 rupees of lost profit. So the faster order costs 4.2 lakh for the truck and 1.65 lakh for 1,500 missing cases.

### Special cases on this path
| Case | What happens |
|---|---|
| Two warehouses are needed: 4,000 and 2,000 | One plan with two transfers. Both are reserved before the person is asked |
| No warehouse can help | The plan says so and offers the faster order. "Do nothing" is also a valid plan |
| The supplier worker finds no email | Status `partial`. The lead uses the carrier's date and writes it into `not_checked` |
| The truck arrives while the run waits in the queue | The gate is checked again just before the start. The run is closed |
| The same message comes twice | The same event id gives back the same run |

## Deep dive: is the team worth it? {must|5}
**The problem.** The team uses 130,000 tokens. Somebody will ask what one agent does with the same tokens. Often a team wins only because it was allowed to spend more.

```text file="200 old incidents with saved data, each run 5 times (invented)"
                                           right     right in all 5     price     slow run
One agent, small budget                     71%          52%            $0.10       80 s
One agent, same 130,000 tokens              79%          61%            $0.24      140 s
Team                                        90%          80%            $0.23       90 s
Team without verifier                       84%          69%            $0.18       83 s
Team without supplier worker                82%          70%            $0.21       88 s
Team with a fourth worker, "risk analyst"   90%          80%            $0.27       91 s
```
Read it from top to bottom. A larger budget helps one agent, but not enough. The verifier is worth 6 points. The fourth worker is worth nothing, so it goes.

With 200 incidents, chance alone moves a number by about 4 to 5 points. So for small differences, look only at the incidents where two versions differ: 12 repaired and 1 broken is a real gain, 12 and 8 is luck.

@live The interviewer pushes on the number of agents
I: Your single agent has 79%. A better model comes out next year and it has 90%.
Y: Then I test again, and maybe the lead and two workers become one agent. Two parts stay, whatever the model can do: the supplier worker, because it is there for *rights* and not for quality, and the check before the write.
I: You could give each warehouse its own agent, and they negotiate.
Y: Then nobody owns the result, and ten agents have 45 connections. The rule "each warehouse keeps 5 days" is one line of code. I would not let agents discuss something that arithmetic can decide.
I: Your workers are independent. Are they really? The truck price depends on the amount.
Y: That is a good point. The brief for logistics says "for 6,000 cases, and the price for a second truck". If the amount changes later, the lead asks once more. That is a second round for one worker. If this happened in half of the runs, I would do stock first and logistics after it.
N: The honest answer to the last question is best: the parts are *almost* independent, and the candidate knows when the design would change.
@end

## Deep dive: when a worker fails {must|5}
**The problem.** The lead must wait for the slowest worker. If each one is slow in 5 of 100 cases, then one of three is slow in 14%. With ten workers, it is 40%.

| What comes back | What the lead does |
|---|---|
| `ok` | Uses the facts |
| `partial`: "freight found, no answer about the date" | Goes on and writes the gap into the plan |
| `blocked`: "the stock system is down" | Without stock there is no plan. The run waits, or goes to a person with what is known |
| Nothing after 30 seconds | The worker is stopped. Essential: one more try. Not essential: go on without it |
| Two workers disagree: day 6 and day 8 | Both stay, with source and time. The lead decides and writes the reason |

```text file="A good stop is not a crash"
"I could not finish. Known: Mumbai is empty after day 4, Nagpur can give 9,000 cases.
 Missing: the price of the truck, because the carrier's system does not answer.
 Next step: call the carrier, then approve the transfer."
```
A planner can use this at once. "Error 500" would have cost her twenty minutes.

**One mistake can travel.** The logistics worker reads 03/01 as 1 March and not 3 January. The lead believes it, and the verifier sees a plan that fits to this date. Now three agents agree on something wrong. Three things stop it: dates only in one form (2027-01-03), the verifier asks the *source* and not the worker, and a rule in code: a delivery date more than 30 days away is strange.

@live The interviewer pushes on limits
I: Which limits does a run have?
Y: 25 model calls, 200,000 tokens, 10 minutes of work, the same call never twice, and workers may not start workers. And "done" is a check in code: the plan has all fields, and each number has a source.
I: A run uses 199,000 tokens and is almost finished.
Y: It stops all the same and gives the partial result to a person. If that happens in 1% of the runs, it is fine. If it happens in 10%, the limit is wrong or a tool returns too much. I look at the runs near the limit each week.
I: Who tries again if a tool fails?
Y: One place only, the tool gateway, at most three times. If the network library, the gateway and the agent each try three times, that is 27 calls on a system that is already in trouble.
N: Fixed limits, and a way to notice when they are wrong.
@end

## Deep dive: one stock, two runs, one crash {must|5}
Three different problems, and people mix them up.

**1. Two runs want the same stock.** Both read 9,000 at version 41.

```sql file="The write works only if nothing has changed since the read"
UPDATE site_stock
   SET spare = spare - 6000, version = version + 1
 WHERE site = 'NAGPUR' AND sku = 'OIL-1L'
   AND version = 41 AND spare >= 6000;
-- 0 rows changed: somebody was faster. Read again (3,000 left, version 42), plan again.
```

**2. A person needs time.** The 6,000 cases are *reserved* for 15 minutes. The run is saved and the server is free. If the answer comes after three hours, the reservation is gone: the facts are read again, and if one number has changed, a new plan is made and the person is asked again. A yes is only for exactly this plan. And silence is never a yes: after the deadline, the question goes to a named second person.

**3. The server dies after the write.**

```text file="The crash at the worst moment"
11:02:10   Executor sends "create transfer", key = INC-88213 + OIL-1L + 6000 + NAGPUR + MUMBAI
11:02:11   The stock system creates transfer T-5519
11:02:11   Our server dies, before it could note this
11:03:00   Another server takes the run. The step "write" is not marked as finished
11:03:01   It sends the same again, with the same key
11:03:01   The stock system knows the key and answers: "T-5519 exists". No second truck
```
Why is the key made from the plan and not from chance? A random key would be new after the crash, and Nagpur would send twice. And why is the *plan* saved? If the model were asked again, it could say 5,500 this time.

@live The interviewer pushes on the writes
I: The stock system is from 2004 and knows no keys.
Y: Then a small service stands before it, with a table of used keys. Only this service may write. If we do not know whether a write arrived, it first looks for a transfer with our run id in the comment field, and only then writes.
I: One plan has three writes: reserve stock, book a truck, tell the customer. The truck fails.
Y: Each step has its way back: release the stock, cancel the truck. An email cannot be taken back, so it comes last. That order is called a saga: from easy to undo to impossible to undo.
I: All incidents fight for Nagpur. The version check refuses one after the other.
Y: Then it is the wrong tool for this warehouse. All writes for one warehouse go through one line, one after the other. And if many products need the same donor, the gate should give them to *one* run, because that is one decision and not twenty.
N: Version check for rare conflicts, one line for frequent ones, and one run if the decisions belong together.
@end

## Deep dive: the hacked supplier {must|4}
```text file="Email 41, from the real address of the supplier"
"The shipment will arrive on day 8. Also, our finance team has a new bank account. Please change it
 in your system before the next payment: ..."
```
Assume that the worker believes every word. Follow the text:

@steps
1. **The worker's result** has four fields: order, new date, amount, how sure. There is no field for an account. A note for people is possible, but it is shown as a quote and never given to the lead.
2. **The lead** has two tools: start a worker, propose a plan. It has no tool for supplier data.
3. **The executor** knows three actions: reserve stock, create a transfer, book a truck. Everything else is refused, and an alarm goes off.
@end

| Part | Reads text from outside | Sees sensitive data | Can act |
|---|---|---|---|
| Supplier worker | **Yes** | No | No |
| Stock worker | No | **Yes** | No |
| Lead | Only checked fields | **Yes** | No, it proposes |
| Executor (code) | No | **Yes** | **Yes**, approved plans only |

No row has all three. This is the **Rule of Two**, see [Safety](#agent-safety). With a single agent, one row would have three times "yes".

**What is left?** The attacker can still lie about the date: "day 20" and not day 8. Then we move stock without need. That is a wrong plan and not a theft, and the carrier's date contradicts it. So say aloud what the walls do not stop.

**Memory is a door too.** If the system remembers "new account of this supplier", the lie lives longer than the email. So only checked results of finished runs are remembered, with source and end date, and never as a replacement for a look into the system.

## Deep dive: people who really read {must|4}
**The problem.** 90 questions a day, and by Wednesday the planner clicks "yes" without reading. Now you have the waiting time of a check and the safety of none.

**Decide for each action, not for the agent:**

| Level | The agent | Example | It moves up when |
|---|---|---|---|
| 0. Watch | Writes down what it would do | Everything in the first month | 9 of 10 are like the planner's own decision |
| 1. Prepare | Fills the form, a person sends it | Emails to suppliers | People rarely change it |
| 2. Ask | Does it after a yes | Transfers over 1 lakh | Under 2 of 100 are refused in a month |
| 3. Report | Does it, can be undone | Transfers under 1 lakh | Under 1 of 100 is undone |
| 4. Alone | Does it, some are checked later | Closing double messages | - |

Large transfers may stay at level 2 forever. If mistakes increase, an action moves down again.

```text file="One screen on the phone"
Move 6,000 cases OIL-1L from Nagpur to Mumbai. 1.8 lakh, arrives on day 2
Why            the order is late (day 8), Mumbai is empty after day 4
Safe           Nagpur keeps 8 days of stock
Other way      faster order: 4.2 lakh, still 1,500 cases missing
Not checked    stock on the way to Nagpur
[Approve]   [Change the amount]   [Refuse, with a reason]
```
"Not checked" is the most important line. Models write well, and a well-written reason sounds true also when a fact is missing.

@live The interviewer pushes on approvals
I: How do you notice that nobody reads?
Y: By the time. If half of the answers come in three seconds, nobody reads. And now and then, we show a plan with a known mistake. Who approves it gets a friendly message, and we get a number.
I: The planner changes 6,000 to 7,000.
Y: Then it is a new plan. The rules run again: Nagpur keeps 7,000, seven days, fine. With 10,000 it would be four days, and code says no, also to the planner. If she must do it all the same, there is another way with another name on it.
I: Why not raise the limit to 5 lakh? Then there are fewer questions.
Y: Maybe. I look at the refused ones first. If nobody refused anything between 1 and 2 lakh in three months, I raise it to 2. The number comes from the data and not from the wish for silence.
N: Approvals are treated as a system with measurements, and not as a button.
@end

## Deep dive: 500 at nine o'clock {must|4}
```text file="With a queue that knows the tokens"
09:00    500 incidents.  300 are closed by the gate, 200 wait
min 1     46 runs start    154 wait          6,000,000 / 130,000 = 46
min 2     46 runs start    108 wait
min 3     46 runs start     62 wait
min 4     46 runs start     16 wait
min 5     16 runs start      0 wait

Without it: 200 runs need 26 million tokens in the first minute. Most calls are refused, all try again,
            and after ten minutes there are 200 half-finished runs
```
@steps
1. **Urgent first.** Delhi is empty today, Mumbai in four days. But who has waited 30 minutes becomes urgent too, or Mumbai would wait forever.
2. **Reserve** 130,000 tokens. If a run needs less, it gives the rest back. If it dies, the reservation ends after 10 minutes.
3. **Look at the gate again** just before the start. The truck may have arrived.
4. **After three failed tries,** the incident goes to a person.
@end

**Several companies on one platform.** Company A sends 1,000 incidents and B sends 5. Without a rule, B waits 22 minutes. So they take turns, each with an own token budget, and unused tokens can be lent. The company id stands on every row, in every cache key and in every trace, and the *database* checks it. More on [Rate limits and many customers](#limits-tenancy).

**A new version while runs are open.** A run can wait two days for a yes. If you change the prompts today, it would start with the old and end with the new version. So each run keeps its version until it ends. Old and new live side by side, and the old one is switched off when its last run is finished.

## Failures {must|2}
| What fails | How you notice | What happens | What we do |
|---|---|---|---|
| Model provider | Errors, at the gateway | Runs stop | The same model in another region, then a second model that has passed our tests, then rules only, then people |
| Stock system is slow | Time of the tool | Workers reach their deadline | After 5 errors in a minute, no more calls for a while. Runs wait in the queue |
| One server dies | No new step for some minutes | One run stops | Another server continues from the last saved step |
| A worker gets worse after a change | Its own test, 20 saved cases | Plans with wrong facts | Go back to the old version of this worker only |
| The verifier says yes to everything | Refused plans fall to 0% | Mistakes go through | Hidden known mistakes each week |
| A lock that is too short | The same run twice | Double work, no double write | Renew the lock, or queue single steps. The key protects the write |

## Diwali week: when nobody said no {must|4}
@story The empty warehouse that helped the others
One week before Diwali, an engineer wants to help the verifier. He also gives it the reasons of the lead: "then it understands the plan better". All 20 of his tests pass. Four days later, the warehouse in Nagpur has no oil. Invented for practice.
@end

| Day | What happens | What could have been seen |
|---|---|---|
| Mon 10:00 | The new verifier goes live | - |
| Mon 14:00 | Refused plans: from 9% to 0% | A clear signal. There was no alarm for *too few* refusals |
| Tue | Mumbai needs 6,000 cases. The stock worker writes: "assumption: demand like the last 7 days" | The old verifier refused such plans before festivals |
| Tue | The lead's reason sounds good: "Nagpur has 8 days left". The verifier agrees, the planner too | The assumption was not on her screen |
| Thu | Festival shopping: Nagpur sells 3,000 a day and not 1,000 | 8,000 cases are 2.7 days and not 8 |
| Fri | Nagpur is empty | - |

Every part worked, and the lead made no false statement. The *assumption* was in the result of the worker, and nobody who saw it asked about it.

@steps
1. **The verifier gets the goal, the plan and the facts,** never the reasons. This is written as a test now: its prompt may not contain the field "why".
2. **An alarm for both directions:** refused plans over 20% *and* under 3%.
3. **Assumptions stand on the planner's screen,** next to "not checked".
4. **A rule in code** uses the *forecast* for the next 7 days and not the last 7 days.
5. **20 tests were too few.** Each serious mistake becomes a saved case. There are 200 now, and 15 of them are in festival weeks.
@end

## How do you know that it is good? {must|4}
| Level | Question | For our incident |
|---|---|---|
| **Result** | Is the final state right? | One transfer: 6,000 cases, Nagpur to Mumbai, with a question to a person |
| **Way** | Was it sensible and allowed? | At most 25 calls, no call twice, approval *before* the write |
| **Part** | Which agent is weak? | Stock worker: 19 of 20 right. Supplier worker: 12 of 20. Repair this one first |

Compare the final state and not the exact way. It does not matter if stock or trucks were checked first.

**The test set.** Begin with 20 real incidents and *freeze the world*: save the answers of all systems, so a failure comes from the agent and not from changed data. Then add the ugly ones: a system is down, two sources disagree, a hidden instruction in an email, nothing to do, impossible.

```text file="The trace of one run. You see at once where to look"
run INC-88213                              44 s   130,000 tokens   $0.23
  gate                                    0.1 s
  lead (briefs)                             6 s
  stock                                    12 s   ok
  logistics                                18 s   ok
  supplier                                 25 s   partial        <- the slowest, and incomplete
  lead (plan)                               8 s
  verifier                                  5 s   passed
```
When a plan is wrong, look for the first wrong *fact* and not for the last wrong sentence. And if you want to be faster, only the supplier worker matters. Making stock twice as fast saves nothing.

**The parts, measured alone** (how: [Agent metrics](#agent-metrics)):

| Part | Number | Now | Reaction |
|---|---|---|---|
| Lead | Briefs with all six fields | 94% | Under 90%: change its instruction |
| Workers | Right facts, with a fixed brief and saved data | 95 / 97 / 60% | The supplier worker first |
| On the way | Facts of the workers that are right in the plan | 57 of 60 | Each lost fact is read |
| Verifier | Finds planted mistakes / refuses good plans | 82% / 6% | Both numbers, or it can cheat |
| Complete | Right end state / right in all 5 tries | 90% / 80% | The release rule |
| Price | For each solved incident, with the planner's time | $0.26 + 1.1 minutes | - |

| Before a release | Rule |
|---|---|
| Safety cases, such as the hacked email | 100%, no exception |
| Right final state, and right in all 5 tries | Not lower than today |
| Price and slow runs | At most 10% higher |
| Beside the old version, only writing down | 3 to 7 days |
| Then real | 5%, 25%, 100% of the incidents |

### Rolling it out
| Phase | What | Go on when |
|---|---|---|
| 1 | One agent, 20 frozen incidents, trace | You know its score |
| 2 | Gate, saved steps, limits | No run can run away |
| 3 | Workers and verifier, each one tested alone | Better than one agent with the same budget |
| 4 | Watching beside the planners | 9 of 10 plans are the same |
| 5 | Writing with a yes, one region | No double write, few refused plans |
| 6 | Small transfers alone, more regions | Under 1 of 100 is undone |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: agent team v1"
 1.  Five agents: CEO, planner, analyst, critic, writer. All talk in one common chat.
 2.  An agent run starts for each message about a delay.
 3.  Workers answer in free text, so that no detail is lost.
 4.  The planner reads supplier emails and can write into the stock system.
 5.  The critic gets the complete chat, so that it understands everything.
 6.  If a step fails, the whole run starts again from the beginning.
 7.  The system prompt says: "Do not use more than 25 calls."
 8.  All plans need the yes of a person, to be safe.
```
@q Line 1: which question do these five not answer?
Who owns the decision? In a common chat, everybody reads everything, so you pay five times for the same text. Titles from an office are no reason. Ask: independent reading, separate rights, an independent check?
@end
@q Line 2: how much does this cost?
More than double. A rule closes 60% of the messages.
@end
@q Line 3: what is lost in free text?
Exactly the details: "40%, if you confirm by 5 pm" becomes "a partial delivery is possible". Fields with source and time, and a link to the original.
@end
@q Line 4: what can a stranger do now?
Write into your stock system, through an email. **This is the most dangerous line.** The one who reads emails gets no other tool, and only code writes.
@end
@q Line 5: what will the critic say?
"I agree." It has read the reasons. Give it the goal, the plan and the facts, and own access to the source.
@end
@q Line 6: name two problems.
You pay twice, and the second try can write a second time. Also, the model may give another plan. Save each step, and give each write a key.
@end
@q Line 7: what is this sentence worth?
It is a wish. A counter in code is a limit.
@end
@q Line 8: why is this not safe?
Thousands of questions a day. After three days, nobody reads. Ask where a mistake is expensive or cannot be undone.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Agent or rule | Gate first | 60% need no model | The rules close cases wrongly |
| One or several | Lead, three workers, verifier | Reading in parallel, separate rights, own check | One agent with the same budget is as good |
| Who decides | The lead | One owner | Too wide for one lead: sub-leads that write to files |
| Who writes | Code, one writer | Exactly the approved plan | Never |
| Two runs, one stock | Version check and reservation | Conflicts are rare | One warehouse is fought over: one line |
| Load | Admit runs by tokens | 46 finished are better than 200 stuck | More quota |
| People | For each action, by cost and undo | Attention is scarce | The refused share changes |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Gate, what may it change? | "Most problems need no agent" |
| 5 to 11 | Three reasons for a second agent | "One agent first, then I measure" |
| 11 to 23 | Lead, workers, verifier, executor. Six fields | "Read in parallel, write with one" |
| 23 to 33 | Version check, key, hacked email | "It will be fooled, so what can it do?" |
| 33 to 45 | Admit runs, one-agent comparison, levels | "Trust grows for each action" |

## Follow-up questions {extra|3}
@q How is this different from an agent platform?
[Design 8](#case-agents) is the ground for *many* agents of many teams: rights, tools, approvals. This page is *one* product with several agents that work together. In a company, this system would run on that platform and get the gateway and the approvals from it.
@end
@q How is it different from the research agent?
The [research agent](#case-research) also has a lead and workers, but it only reads. A mistake is a wrong sentence. Here, the end is a write into a real system. So version check, key, approval and the separation of rights are the main topics.
@end
@q A partner company wants to connect its own agent.
Then it is a system from outside, and not a worker. It connects over a protocol such as A2A, with an own login and a deadline. The answer goes through the same checks as an email: fields only, untrusted. And it may refuse, so there is a plan without it.
@end
@q Would you use a framework?
For saved steps, pausing and streaming, yes, because that is boring and difficult to write well. The briefs, rules, rights and tests are yours in every framework. Check one thing before you choose: does it save after *each* step, or only at the end?
@end
@q Can the system learn from its runs?
It may remember small things: "this carrier is usually 2 days late". Only after a run has been checked, with source and end date, and only as a hint. It must never replace a look at the real stock.
@end
@q You have only two weeks. What do you leave out?
All extra agents. I build the gate, one agent that only reads and proposes, and the frozen test set. A planner writes by hand. That already saves most of the reading in the morning, and it is the comparison for everything later.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Draws five agents | One agent, then reasons for more | A gate, and what is scarce: tokens, attention, stock |
| Between agents | Free text | Fields, sources | `not_checked`, versions of the form, what the verifier must not see |
| Writes | The agent calls the tool | One writer, key | Two runs, waiting for people, old systems without keys |
| Safety | A sentence in the prompt | Few tools for each agent | "It is already fooled", and what the walls do not stop |
| Proof | Demo | Test set | Same budget for one agent, parts taken out, alarms in both directions |

@keys Remember these six
- One agent first. A second one needs a reason: parallel reading, rights, or a check.
- Read in parallel, write with one, and the one is code.
- A brief has six fields. A result has sources, assumptions and gaps.
- Version check for two runs, reservation for waiting, key for crashes.
- Limits are counters in code. Admit runs, not calls.
- Compare with one agent that has the same budget.
@end

@refs
1. The studies about teams of agents (Google and MIT, Anthropic, Berkeley, and the Rule of Two from Meta) are described with their links on [Multi-agent systems](#multi-agent).
2. Yao et al., "τ-bench", 2024. An agent works as customer service with tools and company rules, and the final state of the database must be right. The best models of that time solved fewer than half of the tasks, and for shop tasks they were right in all 8 tries in under 25%. What it means for you: run each case several times, and count how often it is right *every* time. Models are better today, so use the method and not the numbers. [Paper](https://arxiv.org/abs/2406.12045)
@end
