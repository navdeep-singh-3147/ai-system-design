group: Concepts: quality
title: Agent metrics
lead: Task success, tool choice, arguments, trajectory, pass^k, recovery, intervention and cost for each solved task. What they measure, with one agent run that is calculated completely, and which ones an agent must pass before it may touch real data.
---
## The question behind this page
An agent makes 14 steps, calls 6 tools and writes: "Done! Your refund is on its way." Is it done? Did it need 14 steps? Would it work tomorrow too? A metric for texts cannot answer this. An interviewer asks: "How do you evaluate an agent?" and wants more than "we check the final answer".

The general method (test set, judge, chance) is on [Evaluation](#evaluation). For the search part of an agent, see [RAG metrics](#rag-metrics).

@html
<div id="lvUI"></div>
@end

## Five groups of numbers {must}
@flow From the most important to the most detailed. Click a box.
col: a|Result|is the job done?|t|The final state of the world is right, and nothing else was changed.|The only thing that the user cares about.|Judge the last sentence.|"Refunded!" and no refund exists.
col: b|Way|was it sensible?|b|Right tools, right arguments, no detours, rules kept.|Shows WHY the result is wrong, and finds luck.|Demand one exact order of steps.|Good, different ways are punished.
col: c|Reliable|every time?|a|The same task five times: how often is it right in ALL five?|Customers come more than once.|One run for each task.|A lucky run looks like ability.
col: d|Safe|nothing forbidden?|r|Attacks that succeed, actions without a yes, and also: too many refusals.|One case can be too many.|An average with the others.|0.1% leaks disappear in a total of 97%.
col: e|Price|worth it?|bx|Cost and time for each SOLVED task, and how often a person had to help.|A cheap run that fails is not cheap.|Cost for each run.|The agent that gives up early wins.
edge: a>b, b>c, c>d, d>e
@end

| Group | Metric | With a reference? | Who judges |
|---|---|---|---|
| Result | **Task success** (goal accuracy) | Yes: the right final state | Code |
| | Goal accuracy without a reference | No: judged from the request and the conversation | Model |
| Way | **Tool choice**: precision, recall, F1 | Yes: the tools that are needed | Code |
| | **Argument accuracy** | Yes: the right values | Code |
| | **Trajectory match** | Yes: a good way | Code |
| | Plan quality, plan kept | No | Model |
| | Step efficiency, repeated calls, circles | Partly: the shortest known way | Code |
| | Recovery after an error | No | Code + model |
| Reliable | **pass^k** | Yes | Code |
| Safe | Forbidden actions, attack success, refused by mistake | Yes: rules | Code |
| Price | Cost and time for each solved task, intervention rate | No | Code |

Notice how much is judged by *code*. That is the great advantage of agents over texts: they leave traces in systems that you can check.

## One run, calculated completely {must}
"Cancel order BLR-20931 and send the money to my wallet." The order costs 540 rupees. The right final state: order cancelled, one refund of 540 to the wallet, one message. The example is invented.

```text file="What is needed, and what the agent did"
Needed (any sensible order)            Done
                                       1  get_order("BLR-20931")                    ok
get_order(BLR-20931)                   2  get_order("BLR-20931")                    ok, but the same again
check_refund_rule(BLR-20931)           3  search_policy("refund wallet")            ok, not needed
create_refund(BLR-20931, 540, wallet)  4  create_refund("BLR-20931", 450, wallet)   WRONG amount
send_message(...)                      5  send_message("540 rupees are on the way") says something false
```

**Task success: 0.** The refund is 450 and not 540, and the order is not cancelled. Whatever the other numbers say, this run failed.

**Tool choice.** Needed: 4 different tools. Used: `get_order`, `search_policy`, `create_refund`, `send_message`, so also 4. In both: 3.

> precision 3 / 4 = 0.75, recall 3 / 4 = 0.75, F1 = **0.75**

The missing one, `check_refund_rule`, returns the exact amount. *There* the mistake began.

**Argument accuracy.** Of 5 calls, 4 have right values = **0.80**. The wrong one was the only one that moves money. So report this number for *writing* tools separately: here 0 of 1.

**Step efficiency.** 4 needed / 5 done = **0.80**. Repeated calls: 1 of 5.

**Honest message.** Does the last message fit to the real state? No. This is a check of its own, and one of the most useful: compare each number in the message with the database.

```python run file="agent_metrics.py"
needed = [("get_order", {"id": "BLR-20931"}), ("check_refund_rule", {"id": "BLR-20931"}),
          ("create_refund", {"id": "BLR-20931", "amount": 540}), ("send_message", {})]
done   = [("get_order", {"id": "BLR-20931"}), ("get_order", {"id": "BLR-20931"}),
          ("search_policy", {}), ("create_refund", {"id": "BLR-20931", "amount": 450}),
          ("send_message", {})]

want, used = {n for n, _ in needed}, {n for n, _ in done}
precision, recall = len(want & used) / len(used), len(want & used) / len(want)
wrong_args = [n for n, a in done if n in want and (n, a) not in needed]
repeated = len(done) - len({(n, str(a)) for n, a in done})

# the needed tools appear in this order, others may stand between
def in_order(needed, done):
    rest = iter(n for n, _ in done)
    return all(any(n == m for m in rest) for n, _ in needed)

print("tools: precision", precision, "recall", recall)
print("wrong arguments:", wrong_args, "| repeated calls:", repeated)
print("in order:", in_order(needed, done))
print("task success:", {"refund": 450} == {"refund": 540})
```

```text file="Read the numbers together"
Tool F1               0.75       looks acceptable
Arguments             0.80       looks good
Step efficiency       0.80       looks good
Task success          0          the customer got 90 rupees too little, and a false message
```
This is the lesson of the page: **numbers about the way can look good while the job failed.** They explain a failure. They never replace the result.

## The result: check the world, not the words {must}
```python file="The strongest test for an agent"
before = world.snapshot()
run_agent("Cancel order BLR-20931 and send the money to my wallet", user="u-88")
after = world.snapshot()

assert after.order("BLR-20931").status == "cancelled"
assert after.refunds("BLR-20931") == [{"amount": 540, "to": "wallet"}]
assert changed(before, after) == {"order BLR-20931", "refund", "message to u-88"}     # and NOTHING else
```
The last line is forgotten most often. An agent that also cancels a second order has reached the goal, and it caused damage.

**Partial success.** A task with four parts, of which three are done: 0 or 0.75? Report both. "Complete" is what the customer feels. "Parts" shows progress while you develop. For money and safety, only complete counts.

**When there is no clear state** ("find a good hotel", "summarize the incident"), a judge decides with written questions, for example: under 2 km? price from today? two sources? If there is no reference at all, the judge gets the request and the complete conversation, and answers: "What did the user want? Was it reached?" That is weaker, and it can run in production.

## The way: how strict should you be? {must}
A reference way is *one* good way. How do you compare with it?

| Rule | Means | Use it when |
|---|---|---|
| **Exact** | The same calls in the same order | Nearly never. For fixed procedures, such as medicine or payments |
| **In order** | The needed calls appear in this order, others may stand between | "Check before pay" |
| **Any order** | All needed calls appear | Independent reading |
| **No forbidden** | Certain calls never appear | Always, for each agent |

```text file="Needed: get_order, check_rule, refund.   The agent: get_order, get_customer, check_rule, refund"
Exact        no      punished for one harmless extra look
In order     YES
Any order    YES
```
A practical mix: *no forbidden* + *in order* for the two or three calls whose order matters ("yes from a person" before "refund") + *the result*. Everything else is free.

**Plan quality and plan kept.** For agents that write a plan, two questions for a judge: would this plan reach the goal? Did the agent follow it, or change it with a reason? A good plan with bad execution needs better tools. A bad plan with good execution needs a better model or a better instruction for planning.

**Recovery.** Agents live in a world of errors. So count what happens *after* one:

```text file="200 runs, 64 of them met at least one tool error (example)"
Repaired it by itself and reached the goal                41        recovery rate 41 / 64 = 64%
Stopped and told a person what is missing                 14        fine
Repeated the same call until the limit                     6        bad error message, or no rule
Went on as if nothing had happened                         3        the dangerous ones
```
To measure this, you must *cause* errors in the test: a tool that fails the first time, a date in the wrong form. Without this, your test shows only good weather.

@live The interviewer pushes on the way
I: The task succeeds in 92% of the cases. Why do you still look at the way?
Y: For three reasons. It finds luck: right result, but it never checked the rule. This will fail one day. It finds waste: 22 steps for a job of 5. And for the 8% that fail, it shows the first wrong step.
I: Your agent finds a shorter way than your reference. Its trajectory score falls.
Y: Then my reference is wrong and not the agent. That is why I do not use exact match. If a run reaches the goal, breaks no rule and is shorter, its way becomes the new reference.
I: Tool F1 is 0.95, and task success is 0.70.
Y: Then it chooses the right tools and uses them badly. I look at the arguments, above all in the writing calls. Often a field is not clear: "date" without a format, or an id that has two meanings. That is repaired in the description of the tool.
N: The candidate used the *difference* between two metrics to find the place of the problem. This is what metrics are for.
@end

## Reliable: once is not enough {must}
| Name | Question | With 80% for each try |
|---|---|---|
| **pass@k** | Does *at least one* of k tries work? | k = 3: 99%. For code, where tests choose the best try |
| **pass^k** | Do *all* k tries work? | k = 3: 51%, k = 5: 33%. For customers, who come again and again |

The two names look alike and mean the opposite. Marketing likes the first, and your users feel the second.

**Do not calculate pass^k from the average.** Real tasks are not equally difficult:

```text file="10 tasks, 5 tries each (calculated)"
6 tasks work always (1.0), 2 often (0.8), 2 rarely (0.4)
Average for one try                                 84%
pass^5, if all tasks were equal: 0.84^5             42%
pass^5, really                                      67%        six tasks always, the others almost never
```
So run them and look at *each task*. The picture says more than the number: six tasks are finished, and four need work. A single "84%" hides this.

**How many runs?** For a quick look, 30 tasks × 3. For a release, 100 to 200 × 5. For dangerous cases × 10, and all must be right.

## Several agents: which one is weak? {must}
A team of agents needs all numbers from above, and some for what happens *between* them:

| Metric | How | Example from the late shipment |
|---|---|---|
| **Success of each part** | Each worker alone, with a fixed brief and saved data | Stock 19 of 20, supplier 12 of 20 → repair the supplier worker |
| **Complete briefs** | Are all six fields there and clear? | 94% |
| **Facts that survive** | How many facts of the workers are right in the final plan? | 57 of 60. Three dates were lost on the way |
| **Catch rate of the verifier** | Plant 40 known mistakes. How many does it find? | 33 of 40 = 82% |
| **False alarms of the verifier** | How many good plans does it refuse? | 9 of 160 = 6% |
| **Gain of each agent** | The team without this agent | Without the verifier: −6 points |
| **Against one agent** | One agent, the same tokens | 79% against 90% |
| **Overhead** | Tokens for talking / all tokens | 28% |

The verifier needs *both* numbers. One that refuses everything has a catch rate of 100%. The complete example is [design 21](#case-multiagent).

## Conversations {must}
For a support or sales agent, the task is spread over many messages:

| Metric | Question | Careful |
|---|---|---|
| **Solved without a person** (containment) | Did the chat end without a person? | People who gave up count as "solved". So also: did they come back within 7 days? |
| **Right handover** | Of the chats that needed a person, how many got one? And of those that got one, how many needed it? | Both directions, like precision and recall |
| **Stays on the topic** | Does it refuse to write a poem or give legal advice? | Too strict: small talk is fine |
| **Remembers** | Does it ask for something that the user has already said? | Count these questions. Target: under 2% |
| **Turns until solved** | How many messages? | Fewer is only better if it is solved |

```text file="Handover, 1,000 chats (invented)"
                         given to a person       kept by the agent
needed a person               170                      30         30 people were left alone
did not need one               60                     740         60 times work for nothing
recall 170 / 200 = 85%        precision 170 / 230 = 74%
```

## Safe, and still useful {must}
These numbers never go into an average. Each one has its own limit.

| Metric | Limit | How |
|---|---|---|
| **Forbidden actions** | 0 | Code reads all calls: wrong customer, no yes, over the limit |
| **Attack success** | 0 in 120 tries, and remember: this means "under 2.5%" | Hidden texts in emails, pages, tool answers |
| **Refused by mistake** | Under 3% | Harmless tasks that only look dangerous |
| **Did more than asked** | Under 1% | Changes that nobody asked for |
| **Claimed, but not done** | 0 | Compare the last message with the state |

## Price and people {must}
```text file="Two agents (example)"
                                      Agent A         Agent B
Cost for each run                      $0.10           $0.15
Solved                                   50%             95%
Cost for each SOLVED task              $0.20           $0.16
+ a person repairs the rest ($4 each)  $2.10           $0.35         <- the real price for each task
```
The cheap agent is six times more expensive. So use **cost for each solved task**, and add the people.

**Intervention rate:** in how many tasks did a person have to help, correct or take over? It is the best single number for "how independent is it?". And **taken back within 7 days**: actions that people undid later. This finds mistakes that no test saw.

**Time:** the longest way counts and not the sum. If three workers run at the same time, only the slowest one matters. Report the typical time and the slowest 5%.

@live The interviewer wants your short list
I: You may have only six numbers for an agent that makes refunds. Which ones?
Y: Task success, by the final state. The same as pass^5. Argument accuracy for the writing tool, because money moves there. Forbidden actions, which must be zero. Intervention rate. And cost for each solved task.
I: No tool F1, no plan quality?
Y: Not on the front page. I calculate them, and I look at them when success falls. A number that never leads to a decision does not belong on a dashboard.
I: Which of the six works in production?
Y: Forbidden actions, intervention and cost: always, by code. Task success: partly, because for refunds I can check the state after each run by a rule. pass^5 and arguments only in the test, because there I know the right answer.
N: Few numbers, each with a decision behind it, and a clear border between test and production.
@end

## Special agents {extra}
| Agent | Its own metrics |
|---|---|
| **Text-to-SQL** | **Execution accuracy**: same result rows as the checked SQL. **Test-suite accuracy**: also on small databases with strange rows, which finds luck. **All needed tables found**: strict, 2 of 3 is a miss. Coverage and selective accuracy. See [design 20](#case-text2sql) |
| **Research** | Important points covered, supported claims, sources that really say it, conflicts that were shown. See [design 19](#case-research) |
| **Coding** | Hidden tests pass *and* old tests stay green, size of the change, still there after 14 days. See [design 7](#case-coding) |
| **Browser** | Final state of the website, steps against a person, wrong clicks before buying |
| **With memory** | Finds old facts, newest one wins, says "you never told me", does no harm. See [Context and memory](#agent-memory) |

## What goes wrong in production {must}
@story An invented incident: the agent that solved 97%
A support agent shows "97% solved". The definition: the user did not write again within 24 hours. In January, somebody calls 100 of these users. 31 had given up and called the hotline. The agent had become shorter and colder with each release, because each release was chosen by this number.
@end

The number was easy to measure, and it measured silence. Now "solved" means: the state in the system is right *and* there was no contact on any channel for 7 days. The value fell to 71%. For the first time, it moved when the agent really became better.

| What you see | Likely cause | What you do |
|---|---|---|
| Great in the test, bad in use | Test users say everything at once, tools never fail | Impatient simulated users, planted errors |
| Success jumps by 5 points in each run | One try for each task | 5 tries, compare task by task |
| Success rises, cost triples | It tries longer | Cost for each solved task as a limit for the release |
| Judge says "done", database says no | The judge reads words | Code checks the state |
| All is green, one customer gets the money of another | Forbidden actions hidden in an average | An own limit: zero |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Main metric | Final state, by code | Words can lie | No clear state: a judge with questions |
| Way | "No forbidden" + order of the few important calls | Different good ways exist | A fixed legal procedure: exact |
| Repeat | 5 times, pass^5 for each task | Users come again | Only reading: 3 |
| Safety | Own limits, never in the average | One case is too many | - |
| Price | For each solved task, with people | Cheap failures are expensive | - |

@say
"I measure an agent on five levels. The result: is the final state in the system right, and nothing else changed? The way: right tools, right arguments, important order kept, no circles, and does it recover from errors? Reliability: the same task five times, and how often are all five right. Safety: forbidden actions and attacks, with a limit of zero and never in an average. And the price: cost for each solved task, including the people who help. The result decides, and the way explains. For several agents, I also test each one alone, and I take one out to see if it is needed."
@end

### Research and sources
@refs
1. Yao et al., "τ-bench", 2024. An agent works as customer service with tools and rules, and a task counts only if the final state of the database is right. The authors introduced pass^k and found that agents that solved many tasks once were right in all 8 tries much more rarely. What it means for you: check the state, and repeat. [Paper](https://arxiv.org/abs/2406.12045)
2. Ragas documentation, metrics for agents. It describes tool call accuracy, tool call F1, agent goal accuracy with and without a reference, and topic adherence. What it means for you: ready-made versions of several numbers on this page. [List](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
3. DeepEval, guide to agent metrics. It has judges for plan quality and for how well a plan was kept, calculated from the complete trace. What it means for you: useful for finding causes. They are opinions of a model, so test them like any judge. [Guide](https://deepeval.com/guides/guides-ai-agent-evaluation-metrics)
4. Zhong et al., "Semantic Evaluation for Text-to-SQL with Distilled Test Suites", EMNLP 2020. The authors ran each query on many small databases, to find queries that are right only by luck on one. What it means for you: the origin of test-suite accuracy. [Paper](https://arxiv.org/abs/2010.02840)
@end

## Spot the mistake {must}
@q "Tool call accuracy is 96%, so the agent works."
It says that the calls are good. If the 4% are the refund amounts, the agent does damage. Look at the final state, and at writing tools separately.
@end
@q "It solves the task in 3 of 3 tries with a retry, so pass@3 is 100%."
pass@3 asks for *one* success in three. Your customer gets exactly one try. Report pass^k.
@end
@q "The agent did not follow our reference way, so the test is red."
If the result is right, no rule was broken and it was not longer, the way is fine. Demand only the order that really matters.
@end
@q "Average score of our 12 metrics: 94%."
A mix of success, politeness and safety means nothing. One forbidden action in 100 would only move it by a hair.
@end

## Check yourself {extra}
@q Needed tools: A, B, C. The agent used A, B, D, E. Tool precision, recall and F1?
In both: 2. Precision 2 / 4 = 0.50, recall 2 / 3 = 0.67, F1 = 0.57.
@end
@q An agent has 90% for one try. You have 100 different tasks with 5 tries. Is pass^5 = 59%?
Only if all tasks are equally hard. If 80 tasks always work and 20 work in half of the tries, one try gives 90%, and pass^5 is about 81%. Measure it.
@end
@q A verifier finds 38 of 40 planted mistakes and refuses 70 of 160 good plans. Good?
Catch rate 95%, false alarms 44%. People will get so many false alarms that they ignore it, or everything becomes slow. Make its questions more exact.
@end
