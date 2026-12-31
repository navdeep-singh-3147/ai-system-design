group: Concepts: systems
title: Releasing and operating
lead: From "it works on my laptop" to a system that a team can change every day without fear: versions, tests in the pipeline, careful releases, drift, and the day your provider removes the model.
---
## The question behind this page
"How do you deploy an LLM application?" Many candidates talk about Docker and Kubernetes. That is only half. In normal software, the same code gives the same result. Here, the behavior also depends on the prompt, the model, the documents and the settings. Each of them can change the result without any change in the code.

@html
<div id="lvUI"></div>
@end

## What is a version? {must}
A normal release has one number: the version of the code. An LLM application has six moving parts:

```yaml file="One release, completely described"
release: support-2026-12-30-1
code: 4f2a91c
prompt: refund-answer@v41
model: large-2026-11-15          # the exact version, never "latest"
settings: {temperature: 0.2, max_output: 600}
index: help-pages@2026-12-29     # which documents, which embedding model
tools: orders-api@v7
tests: {set: support@v18, passed: 463, of: 480}
```
With this file, you can answer the question "why was it different last Tuesday?" Without it, you cannot. And **going back** means: set all six back together, not only the code.

@live The interviewer pushes on versions
I: Where do prompts live: in the code or in a separate tool?
Y: It depends on who changes them. If only engineers do, in the code: one review, one release. If support experts also change them, in a separate store with versions and a label "production". But then the *same tests* must run before the label moves. A prompt change without a test is a release without a test.
I: Your provider improves the model without telling you.
Y: So I never use a name like "latest". I use the exact version. And each hour, 50 fixed questions run against production. If the results change and I have changed nothing, I know it before the users do.
N: "A prompt change is a release" is the sentence that the interviewer wants to hear.
@end

## The way of a change {must}
@flow From an idea to all users. Click a box.
col: a|Change|prompt, model, code|bx|Each change goes the same way, also "only one word in the prompt".
col: b|Quick test|50 cases, 2 min|b|Runs with each commit. Finds obvious damage.
col: c|Full test|500 cases|a|Before merging. Compared case by case with the live version. By group: language, topic.
col: d|Shadow|real questions, no effect|t|The new version answers in the background. Nobody sees it. Shows speed, cost and strange cases.
col: e|1%, 10%, 50%|real users|r|With a stop that works by itself: more errors, more cost, more "talk to a person".
col: f|All|old one stays ready|bx|Going back takes one minute, for at least a week.
edge: a>b, b>c, c>d, d>e, e>f, e>a_:stopped: learn and repair
@end

**What does the pipeline block, and what only warns?** Tests of language models are never completely stable. If a pipeline fails by chance every third time, people will ignore it.

| Check | Reaction |
|---|---|
| The form is wrong (no valid JSON) | Block |
| A safety case fails | Block |
| More than 2 points worse than the live version, more than chance | Block |
| 5 single cases lost, others won | Warn, show the cases |
| 15% more expensive | Warn, a person decides |

### How long must a canary run?
"First 1% of the users" is a good habit. But how many answers do you need to *see* that something is worse?

```text file="How many answers in EACH group to notice a change (calculated, usual certainty)"
Bad answers before       after the change       Needed in each group
2%                             4%                       1,140
2%                             3%                       3,800
10%                           12%                       3,800
12%                           15%                       2,000
```
With 200,000 answers a day, 1% are 2,000 answers a day. So a doubling from 2 to 4% is seen on the first day, and a rise from 2 to 3% after two days. If your product has only 5,000 answers a day, 1% are 50, and you will see *nothing* for weeks. Then a canary with 1% is only theater. Take 20%, or compare in shadow mode with a judge, where each question is answered by both versions.

**Automatic stop.** Do not wait for certainty if something is terrible. Use two rules: a hard one, checked each minute (errors over 5%, cost over twice, form broken) and a careful one, checked each day (quality).

## Tests that are cheap and catch much {must}
Not every test needs a model:

```text file="A pyramid for LLM applications"
Many, each commit        code without a model: does the parser read the answer? are the limits checked? (seconds, free)
                         a saved model answer is used again: does the rest of the program work?
Some, each merge         real model, 500 cases, exact checks and a judge (20 minutes, some dollars)
Few, each release        complete conversations, people read 30 of them (hours)
```
The second line is often forgotten. Save real model answers in files, and test your program with them. Then 90% of your code can be tested without the network, and always with the same result.

## Drift: it gets worse, and nobody changed anything {must}
| What moves | Example | How you see it |
|---|---|---|
| **The questions** | A new product, a festival, another country | Topics and languages of this week against last month |
| **The documents** | Old pages stay, new ones contradict them | Age of the sources that are used |
| **The model** | The provider changes something | 50 fixed questions each hour |
| **The users** | They learn to write shorter, or find tricks | Length, number of repeated questions |
| **The meaning of "right"** | The refund rule is 14 days now and not 7 | The test set itself is old! |

The last row is the worst one: all tests are green, because they check for the old rule. So each test case needs an owner and a date, and a change of a rule must also change the test cases.

@live The interviewer asks about a slow fall
I: Over three months, satisfaction falls from 82 to 74%. No release explains it.
Y: Then I compare *the questions* and not the system. I take 200 from three months ago and 200 from this week, sort both by topic, and look at the share and the result for each topic. There are two possibilities. Either one topic is new and we are bad at it, or all topics are equally worse.
I: The first one. A new subscription product, 18% of the questions, 51% satisfaction.
Y: Then 18% times the difference of about 31 points explains 5 to 6 of the 8 points. So most of it. I add documents and test cases for it. For the rest, I look at the age of the sources.
I: How would you have seen it earlier?
Y: With an alarm for a new topic: a group of questions that did not exist last month and is larger than 3%. And with a rule in the company: a new product is not launched before the assistant has its pages.
N: The calculation "18% times 31 points" shows how much a cause explains. Few people do this step.
@end

### A release that went wrong, minute by minute
```text file="Release support-2026-12-30-2: new prompt v42"
10:00   1% of the users. Version is written into each trace
10:06   hard rules: errors 0.2%, cost +4%, form fine
10:40   "talk to a person": 9% -> 13% in the new group. 380 conversations, so it may be chance
11:30   1,100 conversations: 9.1% against 12.8%. Not chance any more. The program stops the release by itself
11:31   all users have v41 again. 1,100 people saw the new version
11:45   somebody reads 40 of the lost conversations: 31 are about invoices
12:10   cause: the new prompt has the sentence "For money questions, offer to connect to a person."
        meant were disputes, and it applies to each invoice
14:00   v43 with "disputed payments", quick test + 12 new cases about invoices
```
What made this a small story and not a big one? The version in each trace. A number that shows real behavior ("talk to a person") and not only errors. A stop without a meeting. And the 12 new cases, so that this mistake cannot come back.

## The day the model goes away {must}
Providers retire models, often with some months of notice. Your prompt was tuned for the old one. So plan it like a move:

@steps
1. **Keep a second model ready,** always, tested once per month with the full set. It is also your plan for an outage.
2. **First, the old prompt on the new model.** Often it is 90% as good at once.
3. **Read the lost cases.** Usually there are three to five causes: another form, longer answers, other limits.
4. **Remove old repairs** from the prompt before you add new ones.
5. **Compare cost and speed for a real answer** and not for a million tokens. The new one may think longer.
6. **Shadow, 1%, 10%, all.** Keep the old one until its last day.
@end

A thin layer in the code between your application and the provider helps: one function, one form for messages and tools. But do not hope that you can change a model with one line. The *form* is the easy part, the behavior is not.

### Prompts in a store: what must it be able to do?
| Ability | Why |
|---|---|
| Each version is fixed for ever | "v41" always means the same text |
| Labels that point to a version: `production`, `test` | A release is: move the label. Going back too |
| Who changed what, and why | For the question on Monday morning |
| Tests run before the label can move | Otherwise it is a way around your pipeline |
| **The app has a copy** | If the store is down, the app must start with the last known version |

```python file="Load a prompt, so that nothing can surprise you"
prompt = store.get("refund-answer", label="production", timeout=0.2, fallback=PACKED_IN_THE_APP)
trace.set("prompt", f"{prompt.name}@{prompt.version}")       # in every trace
assert set(prompt.variables) == {"question", "documents"}      # a missing variable is found here
```
The last line prevents a silly and frequent failure: somebody renames `{documents}` to `{context}` in the store. The program still fills in `documents`, and the model gets the word "{context}" and no text at all.

### Two releases that touch each other
On Tuesday, team A changes the search, and team B changes the prompt. Both have good tests, each *alone*. Together the result is worse, because the new prompt expects five sources and the new search returns three. So:

- One release at a time goes through the canary. The second one waits, or
- both are tested **together** with the full set before the second one starts.
- In the trace, both versions are visible, so that the four combinations can be compared.

## Where does it run? {extra}
| Way | Good | Bad | Choose it when |
|---|---|---|---|
| API of a provider | No GPUs, best models | Data leaves, price for each token | Nearly always at the start |
| A model in your cloud account | Data stays in your cloud, bills together | Fewer models, limits | Companies with rules for data |
| Own GPUs | Full control, cheap at high use | People, nights, empty GPUs | Constant large traffic, or data that may not leave |

```text file="When are own GPUs cheaper? (example: a 70B model on 4 GPUs)"
Own      4 x $2.50 x 24 h                                  = $240 a day, used or not
API      $0.60 per million tokens (mix of in and out)      = $240 for 400 million tokens
So: under 400 million tokens a day, the API is cheaper. And that does not include the people who run it.
One replica at 70% could do more than one billion a day. The question is: do you have the traffic at 3 at night?
```

## What happens in one hour of operation {must}
People ask: "What does your team do after the release?" A good answer is a rhythm:

| How often | What | Time |
|---|---|---|
| Each hour, by program | 50 fixed questions, prices, errors | 0 |
| Each day | Look at new alarms, the 10 most expensive requests, the 10 longest conversations | 15 minutes |
| Each week | Read 50 bad conversations, sort by cause, repair the largest group. Topics against last week | 3 hours |
| Each month | 20 new test cases from real failures, delete old ones, test the second model | 1 day |
| Each quarter | Is the test set still like real life? Try a new model. Turn off the main provider for 10 minutes on purpose | 2 days |

The last point is called a **game day**. A second provider that was never used under real load does not work when you need it: the key has expired, the limit is too low, or the tool calls have another form.

@live The interviewer describes a real problem
I: Your bill rose by 40% in a month. The number of users is the same. Find the reason.
Y: Cost is users × conversations × steps × tokens × price. I look which factor has changed. Conversations for each user: same. Steps for each conversation: from 3.1 to 3.2. Input tokens for each step: from 4,000 to 6,900. There it is.
I: Why did the input grow?
Y: Three usual reasons: a longer tool list, more or longer search results, or the history is not shortened any more. In the traces, I compare one typical request from each month, part by part. Let us say: a new tool returns 3,000 tokens of JSON.
I: How do you prevent it?
Y: The release test measures tokens for each solved case, and more than 10% needs a yes. And each tool has a maximum size for its answer, by code.
N: The candidate wrote the bill as a multiplication and went through the factors. This works for nearly each "suddenly more expensive" question.
@end

### Who may change what?
| Change | Who | Before it goes live |
|---|---|---|
| Text on a help page | The department | Automatic import. 50 fixed questions after it |
| Prompt | Product and engineering together | Full test, canary |
| Model or its settings | Engineering | Full test, shadow, canary |
| A new tool | Engineering + security | The question of the three dangers, see [Safety](#agent-safety) |
| Test cases | The expert for the topic | A second person reads them |

The first line is often forgotten: an editor who deletes a page changes the behavior of the assistant within minutes, and nobody calls it a release.

## What goes wrong in production {must}
@story An invented incident: the small correction on Friday
At 17:40, a product manager corrects a typing error in the prompt, directly in the tool. "Answer in JOSN" becomes "Answer in JSON". For a year, the model had ignored the wrong word and answered in plain text. Now it obeys. The app shows curly brackets to 60,000 customers until 19:15.
@end

The change was right, and still it broke the product. Nobody saw it as a release. Now the tool has no direct way to production: each change of a prompt runs the 50 quick cases, and one of them checks the form.

| What you see | Likely cause | What you do |
|---|---|---|
| "It was better last week", nobody can prove it | No complete version | The release file above, stored with each answer |
| Tests are green, users complain | The test set is old | 20 new cases each month, from real failures |
| Costs rise by 30% without more users | Longer answers or more steps after an update | Cost per solved request as an alarm |
| A provider is down | No second way | A second model, tested, with a switch |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Model name | The exact version | "Latest" changes without you | A planned move |
| Prompt changes | Through the same tests as code | They change the behavior | - |
| Release | Shadow, then 1% | Tests never show everything | No users yet |
| Alarm | Fixed questions each hour, plus topics each week | Two different kinds of drift | - |
| Hosting | API first | Own GPUs need constant traffic | Over some hundred million tokens a day |

@say
"A release of an LLM application is code, prompt, model version, settings, documents and tools together, and I store this with each answer. Every change, also one word in the prompt, goes through the same way: 50 quick cases, 500 full cases compared one by one with the live version, shadow, then 1% with an automatic stop. In production, I watch for drift: fixed questions each hour show changes of the model, and topics each week show changes of the users. And I always have a second, tested model, because models are retired and providers fail."
@end

### Research and sources
@refs
1. Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015. Engineers at Google described how small the part with the model is, compared with everything around it, and how changing anything changes everything. The best-known paper of this field, and still true. [Paper](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems)
2. Chen et al., "How is ChatGPT's behavior changing over time?", 2023. The same product name gave clearly different results for some tasks between March and June 2023. Some of the differences came from the form of the answer and not from ability. What it means for you: use exact versions and your own hourly test. [Paper](https://arxiv.org/abs/2307.09009)
3. Shankar et al., "Who Validates the Validators?", 2024. People change their idea of "good" while they judge answers. So rules and test cases must be reviewed again and again. [Paper](https://arxiv.org/abs/2404.12272)
@end

## Spot the mistake {must}
@q "It is only a change in the prompt, we do not need a release."
It changes the behavior for all users at once. It *is* a release.
@end
@q "We have an abstraction layer, so we can change the provider at any time."
The code runs, but the behavior is another one. Without a test of the second model, it is only a hope.
@end
@q "Our tests are green for six months."
Then they are probably old. Which real failure was added last?
@end

## Check yourself {extra}
@q Which of these need a full test: a new icon, a new embedding model, another order of the tools, a new version of the JSON parser?
The embedding model (and a new index) and the order of the tools, because both change the behavior. The parser needs the tests with saved answers. The icon needs none.
@end
@q In shadow mode, the new version costs 20% more, and the answers are equally good. Release?
Only if there is another reason. First look where the 20% come from. Often it is longer answers, and one sentence in the prompt repairs it.
@end
@q Your product has 2,000 answers a day. You want to notice if bad answers rise from 10 to 12%. What do you do?
You would need about 3,800 answers in each group, so four days with half of the users in each. Better: let both versions answer the same 500 saved questions and compare them case by case. This needs far fewer answers, because each question is compared with itself.
@end
@q The provider announces: "The model will be retired in 60 days." Write a plan in five lines.
Week 1: old prompt on two candidates, full test. Weeks 2 and 3: read the lost cases, clean the prompt. Week 4: shadow with real questions, compare price and speed. Weeks 5 and 6: 1, 10, 50, 100%. The last two weeks stay free for surprises.
@end
