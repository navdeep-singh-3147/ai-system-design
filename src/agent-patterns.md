group: Concepts: agents
title: Agent patterns
lead: ReAct, plan and execute, reflection, teams of agents and the harness around them. What each pattern repairs, what it costs, and how to say no to a complicated one.
---
## The question behind this page
"Which agent architectures do you know?" The weak answer is a list of names. The strong one says for each pattern: *which failure does it repair?* If you do not have this failure, you do not need the pattern.

The loop itself, tools and limits are on [Tools and the agent loop](#agent-loop).

@html
<div id="lvUI"></div>
@end

## Start with the failure {must}
| The agent ... | Pattern that repairs it | Extra cost |
|---|---|---|
| acts without thinking | **ReAct**: think, act, look, think again | A little |
| forgets the goal in long tasks | **Plan and execute**: write a plan, then follow it | One strong call at the start |
| makes a mistake that a second look would find | **Reflection**: check and repair | 1.5 to 2 times |
| takes a wrong way and cannot go back | **Search over ways**: try several, keep the best | 5 to 50 times |
| has too many tools and too much text | **Several agents** with own context | 3 to 15 times |
| does the same 5 steps each time | **No agent.** A fixed process | Less than before |

The last row is the most common case in companies.

## ReAct: think, act, look {must}
```text file="A support task in the ReAct form"
Thought       The customer says the order is late. I need the order first.
Action        get_order(order_id="20931")
Observation   {"status": "in_transit", "promised": "2026-12-20", "today": "2026-12-23"}
Thought       It is 3 days late. The rule for late orders depends on the reason. I look for it.
Action        get_shipment_events(order_id="20931")
Observation   [{"time": "2026-12-19", "event": "address not found"}]
Thought       The address was wrong, so the reason is not the courier. I must ask the customer for the address.
Answer        "Your parcel is waiting, because the courier did not find the address. Is it Baner Road 12?"
```
Each thought uses the *new* information. A fixed plan at the start ("give a voucher for late orders") would have been wrong. Nearly all agents today work in this form. With reasoning models, the thoughts are written by themselves.

**Weakness:** it only looks one step ahead. In a task with 40 steps, it can lose the goal.

## Plan and execute {must}
@flow A strong model plans, a cheap one works. Click a box.
col: a|Goal|from the user|bx|"Move our 12 services to the new logging library."
col: b|Plan|strong model|a|A list of steps, each with a sign when it is done. It is stored outside of the conversation.
col: c|Do one step|cheap model|b|Small context: only this step, and what it needs.
col: d|Check|sign reached?|r|Tests pass? File exists? By code, if possible.
col: e|Plan again|if something is new|t|"Service 7 uses another language" was not known before. The rest of the plan is changed.
edge: a>b, b>c, c>d, d>e, e>c_:next step
@end

| Good | Bad |
|---|---|
| The goal is always visible | The first plan is made with the least knowledge |
| Steps can run at the same time | If nobody plans again, it follows a wrong plan to the end |
| A person can read and stop the plan | Too much for tasks with three steps |

**The important part is "plan again".** Without it, this pattern is worse than ReAct for everything that is not known at the start.

## Reflection: look again {must}
The agent, or a second one, reads the result and looks for mistakes. Then it repairs them.

```text file="It works only if the check knows something new"
Weak       "Is your answer right? Check it."                 the same model, the same knowledge -> "Yes, it is right"
Strong     "Test 14 failed: expected 200, got 500."           new information from outside      -> a real repair
```
So reflection with *tests, tools or sources* helps a lot. Reflection as "think about it once more" helps little, and sometimes a right answer is changed into a wrong one.

**Learning from failures.** In **Reflexion**, the agent writes one sentence after a failed try: "I searched for the name, but the system needs the number." The next try gets this sentence. Nothing is trained, and still the second try is better.

@live The interviewer pushes on reflection
I: How many rounds of checking do you allow?
Y: Usually two. I measure how many tasks become right in each round. In a typical case: round one repairs 30% of the failures, round two 10%, round three 2%, and from there, right answers get worse. So the numbers show me the limit.
I: A second agent as a critic, with another role: "You are a strict reviewer." Does this help?
Y: A little, because it has not seen the reasons of the first one and does not defend them. But if it is the same model, it has the same blind places. It helps much more if the critic has something that the first one did not have: a test, the rules, or another model.
N: "What does the critic know that the author did not?" This question ends most discussions about complicated designs.
@end

## Search over ways: when one try is not enough {must}
In the table at the top stood "search over ways: 5 to 50 times the cost". This is how it works. The agent does not follow one way to the end. It tries several first steps, judges them, and continues with the best.

```text file="Repair a failing test. Three first ideas"
Idea A   the date is parsed wrongly            quick check: print the value -> it is right          stop here
Idea B   the time zone is missing              quick check: test with UTC   -> 2 of 5 tests green    continue
Idea C   the test itself is old                quick check: look into Git   -> changed yesterday     maybe

B, next step:   B1 set the zone when reading   -> 5 of 5 green     finished
                B2 set the zone when writing   -> 3 of 5
```
Three conditions must be true, or it is only expensive:

| Condition | Why | If it is missing |
|---|---|---|
| Each step can be **judged** cheaply | Otherwise you cannot choose | The model prefers the nicest idea |
| A step can be **taken back** | You must return to the start | Work on a copy: a branch, a sandbox |
| The first idea is often wrong | Else one try is enough | You pay 5 times for the same answer |

Code fits perfectly: tests judge, Git goes back. Sending emails fits not at all. In practice, a small form is used most: **3 complete tries at the same time, and the tests choose.** This is easier to build than a tree, and it brings most of the gain.

## Choose by measuring: one task, five patterns {must}
```text file="100 real tasks: 'answer a customer question with 6 tools' (example)"
Pattern                                  Right      Steps      Cost       Time
Fixed process, 4 steps                     71%         4       $0.004       3 s
ReAct                                      83%         7       $0.012      11 s
ReAct + check of the final state           89%       7.6       $0.013      12 s        <- choose this
Plan and execute                           84%         9       $0.018      16 s
ReAct, 3 tries + judge                     91%        22       $0.040      13 s
```
Do not read only the first column. From line 3 to line 5, you gain 2 points and pay three times more. And the fixed process solves 71% for a third of the price. So the best system may be a **combination**: the fixed process first. If its check fails, ReAct with the check. That gives about 89% for perhaps $0.008.

@live The interviewer asks about frameworks
I: Which agent framework do you use, and why?
Y: For the first version none, or a very small one: the loop is 40 lines. I take a framework when I need what is difficult: saved steps, pausing for a person, streaming, and traces.
I: What do you look at when you choose?
Y: Four things. Can I see the exact text that goes to the model? If not, I cannot find mistakes. Is the state saved after each step or only at the end? Can I replace the model and the tools? And how do I test one step alone?
I: The team wants the newest one with 50,000 stars.
Y: Stars say that people like the start. I would build one of our real tasks in two days with it, and stop the server in the middle. If it continues at the right place, we talk further.
N: No favorite, but four testable questions, and a small experiment that hurts.
@end

## Several agents {must}
There are four good reasons for more than one agent:

@steps
1. **Work at the same time.** Independent parts, mostly reading.
2. **Separate context.** One reads 80,000 tokens and gives back 1,000. The lead stays clean.
3. **Separate rights.** The one that reads emails from strangers has no access to customer data.
4. **An independent check,** because a mistake is expensive.
@end

"One is the manager, one the engineer, one the tester, like a real company" is *not* a reason. It looks nice, and the agents spend their tokens on talking.

The usual form is a **lead with workers**: the lead divides, the workers read, the lead decides, and one piece of code writes. How they talk, who may write, and how a run survives a crash is a topic of its own: [Multi-agent systems](#multi-agent).

## The harness: everything around the model {must}
The same model can solve 40% or 70% of the tasks, depending on the program around it. This program is often called the **harness**.

| Part of the harness | Question | Example |
|---|---|---|
| Context | What does the model see in this step? | Only the last results, the plan always at the end |
| Tools | What can it do, and how are errors written? | "File not found. Similar names: orders.py" |
| Check | How does it notice a mistake? | Tests run by themselves after each change |
| Memory | What survives a new start? | A file with notes about progress |
| Limits | When does it stop? | 60 steps, 3 dollars, three times the same error |
| Permission | What needs a yes? | Payments, deleting, sending |

```text file="One change in the harness, measured on 200 tasks (example)"
Start                                                   52%
+ errors say what to do next                            59%
+ tests run after each change, without being asked      66%
+ large results are cut, with a way to read more        69%
Better model, old harness                               61%
```
**Remove parts when models get better.** A step such as "first write a plan, then ask yourself three questions" was perhaps a repair for an older model. With a newer one, it costs time and can make the result worse. So test each part by switching it off.

### Work that lasts longer than one context {must}
Some tasks need days: move 200 files to a new library, or build a complete small app. No context is large enough, and each new session begins with an empty head. It is like a team in which a new person arrives every morning and nobody remembers yesterday. What would you give this person?

```text file="The files that connect the sessions"
goal.md          what "finished" means. Never changed by the agent
features.json    200 entries: {"id": 41, "what": "export as PDF", "test": "tests/export.py", "passes": false}
progress.md      last session: what was done, what failed, what is next. 20 lines, not more
init.sh          starts the project and runs the basic tests in one command
Git              each finished step is a commit with a clear message. A way back to every state
```
@steps
1. **The first session does no work.** It writes the list of all features, all with "passes: false", and the start script.
2. **Each later session begins the same way:** read progress.md and the last commits, run init.sh, check that everything still works.
3. **It takes one feature.** Only one.
4. **It may set "passes: true" only after the test has run.** It may never change or delete a test.
5. **It ends clean:** commit, 20 lines of progress, no half-finished code.
@end

Two typical failures are stopped by this. Without the list, the agent sees a working app after some hours and says: "Finished!" With 140 open entries, it cannot. And without "only one", it starts ten things, the context fills up in the middle, and the next session finds a ruin.

### Let the model write code to use its tools
Normally, each tool call goes through the model: call, read the result, next call. For 40 calls, the model reads 40 results, although it needs only one number.

```python file="One step and not forty: the model writes this, and it runs in a sandbox"
late = []
for s in suppliers(city="Pune"):                 # 40 suppliers
    d = deliveries(s.id, since="2026-10-01")
    if sum(x.days_late > 0 for x in d) >= 3:
        late.append((s.name, len(d)))
print(sorted(late, key=lambda x: -x[1])[:5])      # only these five lines go back to the model
```
| | 40 single calls | One program |
|---|---|---|
| Steps of the model | 40 | 1 or 2 |
| Tokens that it reads | About 40 × 1,500, again and again | About 100 |
| Right, with 97% per step | 0.97^40 = 30% | High. Loops do not get tired |
| New risk | - | Code from a model: it needs a [sandbox](#case-sandbox), and the tools must check rights inside too |

So: single calls when each result changes the next decision, and a program when it is the same work many times.

## Tools from other systems: MCP and agents of others {extra}
**MCP** (Model Context Protocol) is a common form for connecting tools: one server for your database can be used by many assistants. It solves the *connection*. It does not solve rights, good descriptions or too many tools. See [Tools and the agent loop](#agent-loop).

For agents that talk to agents of other companies, there are also protocols, such as **A2A**: an agent describes what it can do, another gives it a task and asks for the state. MCP connects to a function that answers. A2A connects to a worker that may take hours, ask questions or refuse. Between your own agents in one program, use neither: a function call with typed fields is faster and easier to test. The difficult questions are not in the protocol: who pays, who is responsible, and can you trust the text that comes back? Treat it like a web page.

## What goes wrong in production {must}
@story An invented incident: the plan that nobody changed
An agent must move 40 reports to a new system. It makes a plan at 9:00. At report 3, it learns that the new system has no field for "region". The plan says nothing about this, so it leaves the field out, 38 times. At 11:00 it says: "All 40 reports moved."
@end

The plan was good at 9:00 and wrong at 9:20. Nobody asked: is the plan still right? The fix is a rule in code: if a step finds something that is not in the plan, stop and plan again. And a check at the end that compares old and new reports, field by field.

| What you see | Likely cause | What you do |
|---|---|---|
| Good parts that do not fit together | Several agents wrote connected things | One writer. Helpers only read |
| It follows a wrong plan to the end | Nobody plans again | Check after each step: is the plan still right? |
| It says "done", and it is not | Its own opinion is the check | A check from outside |
| Costs 10 times more than expected | Each agent gets the whole history | Give a task and not the conversation |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Fixed steps are known | A process, no agent | Cheaper, can be tested | The steps differ each time |
| First agent | One, with good tools | Easy to understand | Parts are really independent |
| Reflection | Only with new information | Else it repeats its opinion | - |
| Second and third agent | For reading, rights, parallel work | Not for roles | - |

@say
"I choose a pattern by the failure that it repairs. ReAct is the base: think, act, look. For long tasks I add a plan that is stored outside and changed when something new appears. Reflection helps if the check brings new information, such as a failed test. Several agents make sense for independent reading, for separate rights and for parallel work, but not to play a company. And much of the quality comes from the harness: what the model sees, how errors are written, and which checks run by themselves."
@end

### Research and sources
@refs
1. Yao et al., "ReAct", ICLR 2023. Thoughts and actions in turn were better than only thinking or only acting in several tasks with search and simulated shops and homes. [Paper](https://arxiv.org/abs/2210.03629)
2. Shinn et al., "Reflexion", NeurIPS 2023. Agents that wrote down why they failed solved more in the next tries, for example in programming with tests. The signal came from outside. [Paper](https://arxiv.org/abs/2303.11366)
3. Huang et al., "Large Language Models Cannot Self-Correct Reasoning Yet", ICLR 2024. Without information from outside, asking models to check themselves did not improve their results on reasoning tests, and often made them worse. The models are older, so test yours. [Paper](https://arxiv.org/abs/2310.01798)
4. Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", 2025. The authors read more than 150 runs of several systems and found 14 kinds of failure: unclear tasks, agents that do not share what they know, and missing checks at the end. [Paper](https://arxiv.org/abs/2503.13657)
@end

## Spot the mistake {must}
@q "More agents mean more intelligence."
They mean more reading at the same time, and more misunderstandings. For connected work, one agent is often better.
@end
@q "Our agent checks its own work, so the quality is assured."
With the same knowledge it finds the same truth. Give it a test, a source or another model.
@end
@q "We use the newest agent framework, so the architecture is solved."
A framework gives you the loop. The hard parts are tools, checks, rights and what the model sees.
@end

## Check yourself {extra}
@q An agent must fill the same tax form for each customer. Which pattern?
None. A fixed process: read the data, calculate by code, fill the form, check. A model is used only for reading free text.
@end
@q You have a plan-and-execute agent. Step 3 of 8 shows that the goal is impossible. What must happen?
The check after the step must be able to end the whole task and not only repeat the step: "Goal cannot be reached, because ...". Without this way out, the agent plans again and again. Give each plan a condition for stopping, written at the start.
@end
