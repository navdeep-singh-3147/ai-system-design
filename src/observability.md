group: Concepts: quality
title: Observability
lead: A user says "the answer yesterday was wrong". How to find out within five minutes what happened, and how to notice it before the user does.
---
## The question behind this page
A normal service that is broken shows errors. A service with a language model can be broken while everything is green: fast, no errors, and the answers are wrong. What must you store and measure, so that you can see it? And how do you do this without collecting the private data of your users?

@html
<div id="lvUI"></div>
@end

## Follow one request through all steps {must}
One question to an assistant causes ten or twenty steps: search, check rights, sort, call the model, call a tool, call the model again. For each request, we store a **trace**: a tree of all steps, with times, inputs and results. Each step in it is called a **span**.

```text file="One trace, as a developer sees it"
answer_question                                     2,140 ms     $0.0021
  read_groups                                          12 ms
  repair_question      model small-3                  240 ms     180 in / 22 out
  search_vectors       filter 3 groups                 38 ms     100 found
  search_words                                         21 ms      64 found
  live_check           50 asked, 2 removed             24 ms
  rerank               50 -> 5                         81 ms     best score 0.91
  write_answer         model medium-7, prompt v31   1,690 ms     4,020 in / 211 out, first word 390 ms
  check_answer         3 sentences, 1 not supported   +520 ms    after the text was shown
```
With this picture, the question "Why was it slow?" needs ten seconds and not a day. And "Why was it wrong?" too: you see which five chunks the model got. If the right one is missing, the model is not the problem.

### What must be stored for each step?
| Always | Why |
|---|---|
| Id of the request, the conversation and the user group | To find it again |
| Version of the prompt, the model, the index and the program | "What changed on Tuesday?" |
| Tokens in, out and from the cache | Cost and speed |
| Times: queue, first word, end | To find the slow part |
| Why the text ended | `length` means that it was cut off |
| Ids of the documents that were used | To find the reason for a wrong answer, and to delete later |

The second line is forgotten most often, and it is the most valuable. If the version is missing, you can never connect a problem with a change.

@live The interviewer pushes on traces
I: 200,000 questions a day with 20 steps. Do you store everything?
Y: The numbers and ids, yes. That is about 2 KB per step, so 8 GB a day. That is nothing. The full texts are larger and private, so I store them only for some: all errors, all bad ratings, and 1% of the rest. For 14 days.
I: A user complains about an answer that is not in your 1%.
Y: I have the ids of the documents and all versions. So I can repeat the request with the same versions and see almost the same. And if the user presses "report a problem", they agree that the text is stored.
I: How do you connect the steps, when they run on ten different services?
Y: The first service creates an id, and every call passes it on. There is a standard for this, OpenTelemetry. So I do not build my own.
N: The candidate separated numbers from texts. Numbers are small and harmless, so keep all. Texts are large and private, so keep few.
@end

### How the tree is built
Each step gets three ids. This is all the magic behind tracing:

```json file="Two spans of the same request"
[
  {"trace": "7f3a91", "span": "01", "parent": null, "name": "answer_question", "start": 0,   "ms": 2140},
  {"trace": "7f3a91", "span": "06", "parent": "01", "name": "rerank",          "start": 335, "ms": 81,
   "attributes": {"in": 50, "out": 5, "best_score": 0.91, "model": "rerank-2"}}
]
```
`trace` is the same for all steps of one request. `parent` says who called this step. A viewer puts them together into a tree. When service A calls service B, it sends `trace` and its own `span` in the header of the request. If one service in the middle forgets to pass them on, the tree breaks into two pieces, and you search in the dark. So test this: one request through all services must give exactly *one* tree.

**Streaming needs two times.** For a model call, store the time to the first token and the time to the last. Many tools store only the end. Then a slow start and a long answer look the same.

```text file="Two calls with the same total time"
Call A     first token 0.3 s, 420 tokens, end 8.4 s        fine: a long answer
Call B     first token 7.1 s,  60 tokens, end 8.4 s        bad: the user saw nothing for 7 seconds
```

## Four things to watch {must}
| Group | Examples | Typical alarm |
|---|---|---|
| **Does it work?** | Errors, timeouts, broken JSON, answers cut off | More than 1% in five minutes |
| **Is it fast?** | First word, time per token, time in the queue | p95 above the promise for ten minutes |
| **What does it cost?** | Tokens per task, cached share, money per customer | Twice as much as in the same hour last week |
| **Is it good?** | Share of supported answers, repeated questions, "I do not know" | A clear change compared with last week |

The first three are the same as in other services. The fourth is special, and it is the difficult one.

**Which judges can run in production?** Only those that need no right answer: *faithfulness*, *context relevance* and *answer relevance* for a search assistant, and for an agent *forbidden actions*, *repeated calls*, *claimed but not done* and *intervention rate*. The last four are plain code, so they can run on 100% of the traffic. What each one means is on [RAG metrics](#rag-metrics) and [Agent metrics](#agent-metrics).

### An alarm that is right
A bad alarm is worse than none, because people learn to ignore it. Three rules:

@steps
1. **Compare with the same hour of last week** and not with the last hour. At 3 at night, everything is different.
2. **Two windows.** Alarm only if the last 5 minutes *and* the last hour are bad. The short one makes it quick, the long one prevents false alarms for a single bad minute.
3. **Alarm about the promise and not about the cause.** "First word over 2 seconds for 5% of the users" is a promise that is broken. "GPU at 95%" is not a problem by itself.
@end

```text file="How fast do we use up the allowed mistakes? (promise: 99.9% in 30 days = 43 minutes of failure)"
Errors now     Uses up the whole month in      Reaction
1.44%                2 days                    wake somebody up
0.6%                 5 days                    look at it today
0.1%                30 days                    normal, no alarm
```
This is called **burn rate**. It answers the question "is it bad enough to wake me up?" with a number.

### How do you measure "good" without reading everything?
@steps
1. **Cheap signs for every answer.** Length, language, "I do not know", number of sources, did the user ask again within two minutes?
2. **A judge for 5%.** The same judge as in the tests, so that the numbers can be compared. See [Evaluation](#evaluation).
3. **A few fixed questions every ten minutes.** 20 questions with known answers go through the real system. If three of them fail, something is broken. Nobody had to complain.
4. **People for 50 a week.** Take them from the strange ones, not by chance.
@end

The third one is the best alarm for the money. It finds a bad index, a wrong prompt and a broken tool within minutes.

```text file="Cheap signs that found real problems (invented examples)"
Average answer length falls from 180 to 60 tokens          the output limit was changed by mistake
"I do not know" rises from 9% to 24%                       the import of one source has stopped
Share of English answers to Hindi questions rises          a new prompt has only English examples
Users who ask again: 12% -> 21%, only in one department    their documents were moved
```

@live The interviewer pushes on quality alarms
I: The share of good answers falls from 88 to 84% on Monday. Do you wake somebody up?
Y: Not at once. First: is it real? With 500 judged answers, 88 can easily be 85. Second: is it the mix? On Monday, maybe more people ask about taxes, and tax questions were always worse. I look at each topic alone.
I: Each topic alone is also worse.
Y: Then I look at what changed: prompt, model, index, or the judge itself. The versions are in the traces. If the fall begins exactly with prompt v32, I go back to v31 and look later.
I: Nothing changed on our side.
Y: Then something changed outside: the provider updated the model, or the users ask new things, for example because a new product started. The fixed questions tell me which. They are always the same. If they are worse, it is the system. If not, it is the users.
N: Real or chance, mix or quality, inside or outside. Three questions in a good order.
@end

### A dashboard with eight numbers
More than eight, and nobody looks. These are enough for most assistants:

| Number | Green | Look at it when |
|---|---|---|
| Problems solved without a person | 62% | Under 58% for a day |
| Supported answers (judge, 5%) | 95% | Under 92% |
| Asked again within 2 minutes | 9% | Over 13% |
| "I do not know" | 8% | Under 4% or over 14%. **Both** sides are bad |
| First word, p95 | 1.6 s | Over 2.5 s |
| Errors and cut answers | 0.4% | Over 1% |
| Cost per solved problem | $0.031 | Over $0.045 |
| Fixed questions right | 20 of 20 | Under 18 |

Look at the seventh line. "Cost per answer" would reward an assistant that gives short, useless answers. "Cost per *solved problem*" cannot be cheated so easily.

## From an alarm to the cause {must}
At 14:20 there is an alarm: "Supported answers fell from 96% to 71%".

| Time | What you look at | What you see |
|---|---|---|
| 14:20 | By topic | Only "travel" is bad |
| 14:22 | Traces of travel questions | The five chunks are about "travel insurance", not about the travel policy |
| 14:24 | What changed? | The index of HR documents got a new version at 13:50 |
| 14:26 | The import of 13:50 | 340 documents fewer than before. The folder was renamed |
| 14:28 | Repair | Back to the index version of 13:49. Answers are good again |
| Later | Prevent it | The import stops if more than 2% of the documents disappear |

Eight minutes. This was possible because of three things: the judge ran all the time, each trace had the version of the index, and the old index was still there. Without the versions, this search takes days.

## Find the cause in the numbers: three more cases {must}
**Case 1: "It is slower since Tuesday."** Do not look at the average. Split the time by step, and look at the slow 5%:

```text file="Slowest 5% of the requests, by step"
                      Last week      This week
search                   60 ms          70 ms
queue of the model      180 ms       2,900 ms      <- here
first token             420 ms         450 ms
writing               1,900 ms       1,950 ms
```
The model is as fast as before. Requests *wait*. So look for more load or fewer replicas, not for a problem in the model. The average would have shown "2.6 → 2.9 seconds" and hidden everything.

**Case 2: "The answers are cut off."** Count the reasons why texts end. `length` rose from 0.4 to 6%. By language: Hindi 21%, English 0.5%. A new limit of 400 output tokens was set, and Hindi needs more tokens for the same text.

**Case 3: "One customer says it is bad, all others are happy."** In the total, this customer is 0.3% and invisible. So each number exists *for each customer*, and a program lists the ten customers with the largest change against last week. For this one: 0 documents found in 40% of the questions. Their group was renamed in the directory.

@live The interviewer pushes on cost and limits of tracing
I: Your tracing itself costs $30,000 a month. What do you do?
Y: I look what fills it. Usually it is the full text of each prompt, again and again: in an agent with 20 steps, the same history is stored 20 times. I store each text once under its hash, and the steps only point to it. That often saves 80%.
I: And sampling?
Y: Yes, but decide at the *end* of a request and not at the beginning. If I choose 1% at the start, I lose 99% of the errors. At the end, I know: error, slow, expensive, bad rating? Keep it all. Normal? Keep 1%.
I: What if the tracing system is down?
Y: Then the product must go on. Traces are sent in the background, with a small buffer. If it is full, they are thrown away and counted. A user never waits for a log.
N: Store once, choose at the end, never block the user. Three rules that come from experience.
@end

## Private data {must}
Prompts are the most private data that you have. People write about their health, their salary and their boss.

| Rule | How |
|---|---|
| Store little | Numbers for all, texts for few |
| Remove names before storing | A program replaces emails, phone numbers and ids. It does not find everything |
| Delete soon | Texts after 14 days, numbers after a year |
| Few people may read | With a reason, and every reading is recorded |
| Same rights as the documents | A log with a secret text is a secret text |
| The customer decides | Some companies allow no texts at all. Then only numbers |

```json file="Before and after"
{"text": "I am Priya K., 98450 xxxxx, and I need sick leave for an operation"}
{"text": "I am [NAME], [PHONE], and I need sick leave for an operation", "removed": 2}
```
Look at the second line. The name is gone, but it still says something about health. That is why the other rules are needed too.

### What an agent trace shows, and how to read it
```text file="Task t-882: 'Find out why the export fails'. 34 steps, $1.90, usual: 12 steps, $0.40"
step  1- 4   read files, run the export            error: "permission denied: /data/out"
step  5      thought: "The user has no rights. I try with sudo"
step  6- 9   sudo ... refused, 4 times with small changes                         <- circle no. 1
step 10-13   looks for another way, finds config.yaml
step 14      tool result: 21,000 tokens (complete log)                            <- the context doubles here
step 15-31   edits config, runs, same error. 5 rounds                             <- circle no. 2
step 32      thought: "The folder does not exist. The error text was wrong"
step 33-34   creates the folder, export works
```
Read such a trace with four questions:

@steps
1. **Where was the first wrong idea?** Step 5. The message said "permission", and the real reason was a missing folder.
2. **Why was it not corrected?** The tool gave the same text each time. A better message would be: "Folder /data/out does not exist".
3. **What made it expensive?** From step 14, each step read 21,000 tokens more. 20 steps × 21,000 = 420,000 tokens: most of the $1.90.
4. **What would have stopped it?** The rule "same error for the third time: write down three other possible reasons".
@end

So one trace gave three repairs: an error text, a limit for the log tool, and a rule. That is why reading five traces a week is worth more than another chart.

## Watching agents {extra}
One agent task can have 60 steps. Three extra numbers help:

| Number | What it shows |
|---|---|
| Steps per task, compared with the usual | An agent that runs in circles |
| Same call with the same fields | A tool whose error message does not help |
| Cost of the most expensive 1% of tasks | One strange task can cost more than 500 normal ones |

And store the reason for each end: finished, limit reached, given to a person, stopped by the user. If "limit reached" rises, look there first.

## What goes wrong in production {must}
@story An invented incident: the green dashboard
For three weeks, the assistant gives shorter and worse answers. All dashboards are green: fast, cheap, no errors. It is even *faster* than before. The reason: a new tool list made the prompt longer. The program cuts the prompt if it is too long, and it cuts at the end. The documents stood at the end. So the model answered from its own knowledge.
@end

Nobody saw it, because nobody measured quality. But there were two cheap signs: the number of tokens in had not grown although the tool list was longer, and answers without sources rose from 4% to 60%. Since then, the team has an alarm for each of them. And the program now reports an error if it must cut something. It never cuts quietly.

| What you see | Likely cause | What you do |
|---|---|---|
| All green, users are angry | Quality is not measured | A judge for 5%, 20 fixed questions |
| 200 alarms a day | Limits are too tight | An alarm only if a person must act now |
| "It was better last week" | No versions in the traces | Store all four versions |
| The bill is twice as high | One customer or one agent in a loop | Cost per customer and per task |
| Logs contain passwords | Users wrote them | Remove them before storing |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Numbers | Store all | Small and harmless | Never |
| Texts | Errors, bad ratings and 1%, for 14 days | Large and private | Customers forbid it: none |
| Versions | Prompt, model, index, program, in every trace | Every search for a cause begins here | Never |
| Quality | Cheap signs, judge for 5%, fixed questions | Errors do not show wrong answers | The judge is not checked any more |
| Alarms | Only if somebody must act | People stop reading the others | Weekly |

@say
"Each request has a trace with all steps, times, tokens and the versions of prompt, model and index. I store the numbers for all and the texts only for a few, without names. Next to errors, speed and cost, I measure quality: cheap signs for every answer, a judge for 5%, and 20 fixed questions every ten minutes. When quality falls, I ask: is it real, which group, and what changed?"
@end

### Research and sources
@refs
1. OpenTelemetry, "Semantic conventions for generative AI". An open standard that says how the steps of a request are named and stored, for example the model, the tokens and the reason for the end. What it means for you: use these names, and you can change the tool for viewing later without changing your program. Parts of it are still new and may change. [Docs](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
2. Tools such as Langfuse show these traces for language model applications and connect them with tests and ratings. What it means for you: do not build the viewer yourself. [Docs](https://langfuse.com/docs)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "No errors and good speed, so the service is healthy."
A wrong answer is not an error for the program. Measure quality too.
@end
@q "We store all prompts, because we may need them later."
You also store all secrets, and must protect and delete them. Store what you need for a clear reason, and only for a short time.
@end
@q "Quality fell by 3 points today, so the new prompt is bad."
It can be chance, or other questions than yesterday. Compare by topic, and look if the fall begins with the change.
@end

## Check yourself {extra}
@q Your provider changes the model without telling you. How do you notice?
The 20 fixed questions. Their length, their wording and their results change on the same day. Also fix the version of the model where the provider allows it.
@end
@q Which single number would you show the head of the company?
How many people solved their problem without asking a person, per week. Speed, tokens and judge scores are for the team.
@end
@q A graph shows "average cost per conversation: $0.02, stable". Finance says the bill doubled. How can both be true?
There are twice as many conversations, or a few are extremely expensive and hidden in the average. 1 of 1,000 with $20 adds another $0.02 to the average. Look at the sum, at the 1% most expensive ones, and at the number of conversations.
@end
@q You sample 1% of the requests at the beginning. A rare error happens in 1 of 10,000 requests. With 200,000 requests a day, how many do you see?
20 errors happen, and you store 0.2 of them: one every five days. If you decide at the end, you store all 20.
@end
