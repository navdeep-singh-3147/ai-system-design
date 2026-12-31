group: Concepts: quality
title: Observability
lead: A user says "the answer yesterday was wrong". How to find out within five minutes what happened, and how to notice it before the user does.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [8](#case-agents), [11](#case-api).

<!--/use-->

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
With this picture, the question "Why was it slow?" needs ten seconds and not a day. And "Why was it wrong?" too: you see which five pieces the model got. If the right one is missing, the model is not the problem.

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

## Four things to watch {must}
| Group | Examples | Typical alarm |
|---|---|---|
| **Does it work?** | Errors, timeouts, broken JSON, answers cut off | More than 1% in five minutes |
| **Is it fast?** | First word, time per token, time in the queue | p95 above the promise for ten minutes |
| **What does it cost?** | Tokens per task, cached share, money per customer | Twice as much as in the same hour last week |
| **Is it good?** | Share of supported answers, repeated questions, "I do not know" | A clear change compared with last week |

The first three are the same as in other services. The fourth is special, and it is the difficult one.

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

## From an alarm to the cause {must}
At 14:20 there is an alarm: "Supported answers fell from 96% to 71%".

| Time | What you look at | What you see |
|---|---|---|
| 14:20 | By topic | Only "travel" is bad |
| 14:22 | Traces of travel questions | The five pieces are about "travel insurance", not about the travel policy |
| 14:24 | What changed? | The index of HR documents got a new version at 13:50 |
| 14:26 | The import of 13:50 | 340 documents fewer than before. The folder was renamed |
| 14:28 | Repair | Back to the index version of 13:49. Answers are good again |
| Later | Prevent it | The import stops if more than 2% of the documents disappear |

Eight minutes. This was possible because of three things: the judge ran all the time, each trace had the version of the index, and the old index was still there. Without the versions, this search takes days.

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
