group: Concepts: agents
title: Tools and the agent loop
lead: How a language model does things and not only talks: which step the model decides, which step your program decides, and why long tasks fail so often.
---
## The question behind this page
A customer writes: "Cancel my order and send the money to my wallet." A language model can only write text. It cannot cancel anything. So how does the text become an action? And who makes sure that it is the right action?

@html
<div id="lvUI"></div>
@end

## How a tool call works {must}
You give the model a list of tools. For each one, it gets a name, a description and the fields that it needs.

```json file="One tool, as the model sees it"
{
  "name": "cancel_order",
  "description": "Cancels an order that has not left the restaurant. Returns the refund amount. Do not use it for orders that are already on the way.",
  "parameters": {
    "order_id": {"type": "string", "description": "For example BLR-20931"},
    "reason": {"type": "string", "enum": ["late", "wrong_item", "changed_mind", "unknown"]}
  }
}
```

@flow The agent loop. Click a box.
col: a|Goal|from the user|bx|"Cancel my order and send the money to my wallet."
col: b|Model|chooses the next step|b|Reads everything so far. It writes either a tool call or the final answer. It never runs anything.
col: c|Your program|checks|r|Is the tool allowed? Are the fields valid? Does this order belong to this user? Is a yes needed? This part is normal code.
col: d|Tool|does it|a|The order system cancels the order and returns a result.
col: e|Answer|when finished|t|The model sees that the goal is reached and writes the answer.
edge: a>b, b>c:tool call, c>d:allowed, d>b_:result, b>e^:finished
@end

The important point: **the model only asks. Your program decides and acts.** So all rules that must always hold belong in your program, not in the prompt.

```text file="A complete run"
Step 1   model    get_order(order_id = "BLR-20931")
         result   {"status": "preparing", "total": 540, "user": "u-88"}
Step 2   model    cancel_order(order_id = "BLR-20931", reason = "changed_mind")
         program  the order belongs to u-88, who is signed in. Under 1,000 rupees: no extra yes needed
         result   {"cancelled": true, "refund": 540}
Step 3   model    refund_to_wallet(order_id = "BLR-20931", amount = 540)
         result   {"ok": true, "wallet_balance": 740}
Step 4   model    "Your order is cancelled, and 540 rupees are in your wallet."
```

@live The interviewer checks who decides
I: The model wrote refund_to_wallet with amount 5,400 and not 540. What happens?
Y: The program refuses. It does not trust the amount from the model. It reads the refund amount from the order system. In a good design, the tool has no amount field at all: refund_to_wallet(order_id), and the system knows the rest.
I: So you remove decisions from the model?
Y: Yes, all that do not need language. The model understands what the customer wants. Amounts, rights and limits come from systems.
I: And if it calls a tool that does not exist?
Y: The program returns an error as text: "There is no tool cancel_all. Available: get_order, cancel_order, ..." The model reads it and usually corrects itself. After three errors in a row, I stop and give the case to a person.
N: "Remove the field" is a strong answer. A mistake that cannot be written cannot happen.
@end

## Why long tasks fail {must}
Suppose each step is right in 95% of the cases. That sounds good. But all steps must be right.

| Each step is right in | 5 steps | 10 steps | 20 steps | 50 steps |
|---|---|---|---|---|
| 90% | 59% | 35% | 12% | 1% |
| 95% | 77% | 60% | 36% | 8% |
| 99% | 95% | 90% | 82% | 61% |
| 99.9% | 99.5% | 99% | 98% | 95% |

This table explains most problems with agents. With 95% per step, a task of 20 steps succeeds only once in three times. So there are only three ways to make an agent reliable:

@steps
1. **Fewer steps.** One tool that does a complete job is better than five small ones.
2. **Better steps.** Clear tools, few of them, good error messages.
3. **Notice and repair mistakes.** A check after a step turns a failure into one more try.
@end

The third way is the strongest. If a check finds 80% of the mistakes and the second try is as good as the first, a step with 95% becomes one with about 99%.

```text file="Before: five small tools, five chances to fail"
find_customer -> list_orders -> get_order -> check_refund_rule -> create_refund
```
```text file="After: one tool that does the job"
refund_last_order(customer_id)  ->  {"refunded": 540, "order_id": "BLR-20931"}
                                 or {"error": "too_late", "message": "Refunds are possible for 24 hours"}
```

### The program around the loop, complete
People draw the loop as a circle. This is what really stands in it. It is about 40 lines in every framework:

```python file="The heart of every agent"
def run(task, user, tools, limits):
    messages = [system_prompt(tools), task]
    seen = Counter()
    for step in range(limits.steps):
        if spent(messages) > limits.money or clock() > limits.time:
            return finish(messages, reason="limit")          # one last answer WITHOUT tools

        reply = model(messages, tools)
        save(step, reply)                                    # before anything is done
        messages.append(reply)
        if not reply.tool_calls:
            return check_result(reply)                       # is it really done?

        for call in reply.tool_calls:                        # may be several at once
            seen[call.key()] += 1
            if call.name not in tools:       result = error("No such tool. Available: ...")
            elif not valid(call.args):       result = error(explain(call))
            elif not allowed(user, call):    result = error("Not allowed for this user")
            elif seen[call.key()] > 2:       result = error("Same call again. Try another way")
            elif needs_yes(call):            return pause(messages, call)
            else:                            result = execute(call, user, id=f"{task.id}-{step}")
            messages.append(shorten(result, max_tokens=2000))
    return finish(messages, reason="steps")
```
Read it with the eyes of an interviewer. The model appears in *one* line. All others are normal code, and there are nine decisions in it: limits, saving, finding the end, known tool, valid fields, rights, repetition, a yes, and the size of the result. If somebody asks "what does a framework do for you?", these lines are the answer.

**Several calls at once.** If the model asks for three independent reads in one answer, run them at the same time. One step and not three: faster, cheaper, and by the table above also more reliable. But never two *writes* at once that touch the same thing.

## Good tools {must}
Many teams work on the prompt for weeks, when the tools are the problem. Compare:

| | Bad | Good |
|---|---|---|
| Name | `api_call_v2` | `search_orders` |
| Number of tools | 80 in one list | 5 to 15 that fit the task |
| Fields | `query: string` for everything | `status`, `from_date`, `to_date` |
| Result | 40,000 tokens of raw data | The 10 fields that matter, and "there are 230 more" |
| Error | `500` | "Date must look like 2026-12-31. You sent 31/12/26" |

**The error message is for the model.** It cannot look into a log or ask a colleague. The text of the error is all it has to do better.

```json file="A result that helps the model to continue"
{
  "orders": [{"id": "BLR-20931", "date": "2026-12-30", "status": "delivered", "total": 540}],
  "shown": 1,
  "total_found": 14,
  "hint": "Use from_date to see older orders"
}
```

### Too many tools
Each tool description is text that must be read in every step. 80 tools with 200 tokens each are 16,000 tokens, before the user has said a word. And similar tools confuse the model. Three ways out: give each kind of task its own small list, let the model *search* for a tool first, or combine similar tools into one.

### One way to connect tools: MCP
**MCP** (Model Context Protocol) is an open standard. A tool provider writes one server, and every assistant that knows MCP can use it. It is similar to USB: one plug for many devices. It solves the *connection*. It does not solve who may use the tool, and it does not make a badly described tool better. And a tool from somebody else is also a risk: its description goes into your prompt. What is really sent, the login, and the attacks are on [MCP](#mcp). Hundreds of tools for a whole company are [design 22](#case-mcp).

## One agent, a fixed process, or many agents? {must}
Not every task needs an agent. This question comes in almost every interview.

| | How it works | Use it when | Weakness |
|---|---|---|---|
| Fixed process | Your code decides the order. The model does single steps | You know the steps | Cannot handle surprises |
| One agent | The model decides the next step | The steps depend on what it finds | Harder to test |
| Many agents | A lead divides, workers do parts at the same time | Independent parts, such as research in ten sources | Expensive, and information is lost between them |

```text file="The same task in two ways: a refund request"
Fixed process    read request -> find order -> check rule (code) -> refund or refuse (code) -> write answer
                 the model is used twice. 90% of all refund requests fit into this

Agent            the customer writes: "The driver called me, I was in a meeting, and now the app says delivered"
                 nobody planned this. The agent looks at the order, the call log and the rules
```
**Choice for most products:** a fixed process for the frequent cases, and an agent only for the rest. It is cheaper, faster and much easier to test.

@live The interviewer pushes on many agents
I: I would like five agents: a planner, a researcher, a writer, a critic and a manager.
Y: What gets better with five? Each one needs the full story, or it works without important facts. So we pay for the same text five times, and at each handover something is lost.
I: But people also work in teams.
Y: People are slow, so they work at the same time. That is also the good reason here: if there are ten independent questions, ten agents need the time of one. For a chain of steps, where each needs the last one, one agent is better.
I: And the critic?
Y: Checking is useful. But a check by code or by a test is better than an opinion. If I use a model as a critic, I give it only the result and the rules, not the whole conversation. Then it looks with fresh eyes.
N: The candidate accepted two good reasons, working at the same time and a fresh view, and refused the rest.
@end

**And how do you measure it?** By the final state in the system, by the calls, and by repeating each task. All numbers are on [Agent metrics](#agent-metrics).

## Limits that every agent needs {must}
An agent without limits can run forever. One strange task then costs more than a thousand normal ones.

```text file="Limits for one task"
Steps              at most 25
Time               at most 5 minutes
Tokens             at most 300,000
Money              at most $0.50
Same call twice    stop after the third time with the same fields
```
**What happens at the limit?** Not an error page. The agent gets one last step without tools: "Write what you have done and what is missing." Then a person can continue.

### How much does a task cost?
Each step sends everything again. This grows quickly.

```text file="30 steps, 3,000 tokens of instructions and tools, 800 new tokens per step"
Read without a cache      438,000 tokens
Read with a prompt cache   26,000 tokens
```
That is why the [prompt cache](#prompt-caching) decides if an agent is affordable, and why the next page is about keeping the context small.

## How does it know that it is finished? {must}
"The model says so" is the weakest form. In a study of failures, agents that stop too early or never belong to the most frequent problems. Three stronger ways:

| Way | Example | Strength |
|---|---|---|
| **The state of the world** | The order has the status "cancelled" | Strongest. Code checks |
| **A list from the start** | "1. cancel, 2. refund, 3. tell the customer". All three have a result | Strong |
| **A second look** | A fresh model gets the task and the result: "What is missing?" | Medium |
| The model says "done" | - | Weak |

```text file="Why the check matters"
Model:   "I have cancelled your order and refunded 540 rupees."
Check:   order BLR-20931: status "cancelled"  ok      refunds for this order: 0      NOT ok
Program: gives back "The refund does not exist yet. Finish it or explain why not."
Model:   refund_to_wallet(...)
```
The first sentence was a lie without bad will: the model wrote what usually comes at the end. The check costs one database query.

@live The interviewer asks about a hard case
I: The goal is "find the cheapest hotel near the office". When is that finished?
Y: It has no exact end, because there could always be a cheaper one. So I turn it into something that can be checked: "Three hotels under 2 km, prices from today, from at least two sources". Then code can count.
I: The agent finds one after two steps and stops.
Y: Then the list from the start helps: "at least two sources" has only one entry. The program returns that as an open point.
I: And if the second source is down?
Y: Then it must be allowed to end with a gap: "Only one source was available." An agent that is never allowed to fail invents a result.
N: Make the goal countable, check it by code, and allow an honest failure.
@end

## When must a person say yes? {must}
| Kind of action | Example | Rule |
|---|---|---|
| Only reads | Look at an order | Always allowed, within the user's rights |
| Can be undone | Create a draft, add a label | Allowed, and written to a log |
| Hard to undo, small | Refund under 1,000 rupees | Allowed up to a limit per day |
| Hard to undo, large | Refund of 50,000 rupees, delete data | A person must say yes |

The question to the person must be complete, because they will not look anything up:

```text file="Bad and good"
Bad      "The agent wants to run refund_v2. Allow?"
Good     "Refund 52,000 rupees to Priya K. for order BLR-20931 (delivered 28 December, reported as broken).
          This cannot be undone. Allow?"
```
If people get 100 such questions a day, they press "yes" without reading. So ask rarely, and only when it matters.

## What goes wrong in production {must}
@story An invented incident: 700 emails
An agent answers customers about late deliveries. The mail tool returns an error: "timeout". The agent tries again. But the first email *was* sent, only the reply came too late. The agent tries four times, and the customer gets four emails. On this evening, 170 customers are affected.
@end

The agent did what most people would do. The tool was wrong. Two fixes: each email gets an id before it is sent, and the mail system sends each id only once. And the error must say what is known: "No answer. The email may have been sent. Check with get_sent_emails before you try again." More on this in [Saving state and recovery](#agent-state).

| What you see | Likely cause | What you do |
|---|---|---|
| The same call again and again | The error message does not help | Better text, stop after the third time |
| The wrong tool is chosen | Two tools have similar descriptions | Say when *not* to use each one, or combine them |
| "Done", but nothing happened | The model believed its own text | Check the real state after the task |
| Very expensive single tasks | No limit | Limits for steps, tokens and money |
| Good in tests, bad with real users | Test users say everything at once | Test with users who forget things and change their mind |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Who acts | The program, never the model | Rules must always hold | Never |
| Kind of system | Fixed process first, agent for the rest | Cheaper and easier to test | Many cases do not fit |
| Tools | 5 to 15, each does a complete job | Fewer steps, fewer mistakes | The task changes |
| Fields | Only what needs language | A field that is not there cannot be wrong | Never |
| Limits | Steps, time, tokens, money | One task must not cost a thousand | Real tasks reach the limit |

@say
"The model chooses the next step, but my program checks and runs it. Amounts, rights and limits come from systems and not from the model. Because mistakes multiply over the steps, I use few tools that each do a complete job, and I check the result after important steps. Frequent cases go through a fixed process, and only the rest needs an agent. Every task has a limit for steps, time and money."
@end

### Research and sources
@refs
1. Yao et al., "ReAct", ICLR 2023. The authors let a model write a short thought before each action, and read the result before the next one. They tested it on questions with a Wikipedia search and on tasks in simulated environments. It was better than models that only think or only act, and people could follow why it did something. What it means for you: this is the loop on this page. [Paper](https://arxiv.org/abs/2210.03629)
2. Yao et al., "tau-bench", ICLR 2025. The authors tested agents as customer service for a shop and an airline, with a simulated customer and written rules. The best models of 2024 solved fewer than half of the tasks. And if the same task was repeated eight times, they solved it all eight times in fewer than 25% of the cases in the shop. What it means for you: one success proves nothing. Repeat each test. Newer models are better, but the method is still right. [Paper](https://arxiv.org/abs/2406.12045)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "Each step works in 95% of the cases, so the agent is 95% reliable."
Only with one step. With 20 steps it is 36%.
@end
@q "We wrote in the prompt that refunds above 1,000 rupees need a yes."
The model follows this most of the time. For money, that is not enough. The program must check it.
@end
@q "More tools make the agent more powerful."
They also make it slower, more expensive and more confused. Give it the tools for this task.
@end
@q "The agent says that the order is cancelled, so it is cancelled."
It only wrote a sentence. Look into the order system.
@end

## Check yourself {extra}
@q When would you not use an agent at all?
If the steps are known. "Read an invoice, check the sum, store it" is a fixed process with one model call. An agent would do the same with more cost and more ways to fail.
@end
@q How do you test an agent?
Set up a test system with known data. Give it a task and look at the *data* at the end: is the order cancelled, is the right amount refunded, was nothing else changed? Do not judge the text. Repeat each task five to ten times. See [Evaluation](#evaluation).
@end
@q A tool needs four minutes. What does the agent do in this time?
Nothing that costs money. The tool returns a job id at once. The agent's state is saved, and it continues when the job sends its result. Never keep a model call or a connection open for four minutes.
@end
@q In the program above, why is `save` called before the tools run and not after?
If the server dies during a tool, the decision of the model is already stored. The next worker continues with the same decision and does not ask the model again, which could choose something else. See [Saving state and recovery](#agent-state).
@end
@q Your agent has 95% per step and needs 12 steps. You can (a) go to 97% or (b) join steps so that only 7 are left. Which is better?
(a) 0.97^12 = 69%. (b) 0.95^7 = 70%. About equal, and today it is 54%. (b) is often easier: write two better tools. And both together give 0.97^7 = 81%.
@end
