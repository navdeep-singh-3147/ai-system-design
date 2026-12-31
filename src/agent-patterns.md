group: Concepts: agents
title: Agent patterns
lead: ReAct, plan and execute, reflection, teams of agents and the harness around them. What each pattern repairs, what it costs, and how to say no to a complicated one.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [7](#case-coding), [8](#case-agents), [19](#case-research).

<!--/use-->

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

## Several agents {must}
There are only three good reasons for more than one agent:

@steps
1. **Work at the same time.** Five independent questions, five agents, one fifth of the time.
2. **Separate context.** One reads 80,000 tokens and gives back 1,000. The leader stays clean.
3. **Separate rights.** The one that reads web pages has no access to customer data.
@end

"One is the manager, one the engineer, one the tester, like a real company" is *not* a reason. It looks nice, and the agents spend their tokens on talking.

| Form | How it works | Use |
|---|---|---|
| **Leader and helpers** | One divides, collects and writes | Research, large searches |
| **Chain** | Each gives its result to the next | Fixed processes |
| **Handover** | The conversation moves to a specialist, who then has it alone | Support: from general to refunds |
| **Discussion** | Several answer and criticize each other | Rarely worth it |

```text file="Where teams of agents fail (typical causes)"
The task was not clear         "Look at the database" -> two helpers do the same, one does nothing
Knowledge did not travel       Helper 2 chose euros, helper 3 rupees. Nobody told the other
Nobody checked the end         "Done!" says everyone. The parts do not fit together
```

@live The interviewer asks for a decision
I: We want to write software with five agents: planner, coder, tester, reviewer, manager.
Y: I would begin with one agent that has good tools: search, edit, run tests. For one change in the code, everything depends on everything. If two agents work on connected files, each one decides something that the other does not know.
I: When would you add a second one?
Y: For a part that is really separate. For example "find all places where this function is used, in 5 million lines". It reads a lot and returns a list. Or a reviewer at the end with a fresh context, because it sees only the change and not the reasons.
I: And if I have 12 services that must all be changed in the same way?
Y: That is perfect for several: 12 independent tasks, the same instruction, each with its own tests. One leader starts them and checks the results.
N: "Are the parts independent?" decides. Reading can be divided well. Writing connected things cannot.
@end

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

## Tools from other systems: MCP and agents of others {extra}
**MCP** (Model Context Protocol) is a common form for connecting tools: one server for your database can be used by many assistants. It solves the *connection*. It does not solve rights, good descriptions or too many tools. See [Tools and the agent loop](#agent-loop).

For agents that talk to agents of other companies, there are also protocols, such as **A2A**: an agent describes what it can do, another gives it a task and asks for the state. The difficult questions are not in the protocol: who pays, who is responsible, and can you trust the text that comes back? Treat it like a web page.

## What goes wrong in production {must}
@story An invented incident: the two agents that were polite
A company connects a "buyer agent" with the "sales agent" of a supplier. Both are told to be friendly and to answer always. After the deal is done, one writes "Thank you!", the other "You are welcome! Anything else?", "No, thank you!" ... On Monday, there are 41,000 messages and a bill of $380.
@end

Every conversation between machines needs an end that is checked by code: a state "finished", a limit of messages, and a limit of money. No agent may answer a message that contains no question and no task.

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
@q A research agent with five helpers is slower than one agent. How can that be?
The tasks depend on each other, so the helpers wait. Or the leader reads everything that the helpers have read. Then you pay twice and win nothing.
@end
