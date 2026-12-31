group: System designs · Rank 9
title: Design an evaluation platform and a launch gate
lead: 200 teams change prompts and models every day. One platform must tell them, within minutes, if the new version is better, and must stop a bad one before users see it.
meta: 45-minute design round
---
## The question {must|1}
> "Design a system that evaluates our LLM applications before each release, and decides if a version may go live."

**What it really tests.** Do you know why normal tests are not enough? Can you say when a difference is real and not chance? And can you build something that teams use every day, and do not avoid because it is slow?

<!--pre-->

**Must read before this design:**

- [Evaluation](#evaluation): the base of the whole case
- [RAG metrics](#rag-metrics): the ready metrics for search assistants
- [Agent metrics](#agent-metrics): the ready metrics for agents

**Good to know, not required:** [Benchmarks and metrics](#benchmarks), [Releasing and operating](#llmops), [Machine learning basics for AI interviews](#ml-basics).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design an evaluation platform for all our LLM applications.
W: "We run benchmarks like MMLU on each model."
S: "Public benchmarks say little about *our* support assistant. So each team needs its own cases. The platform gives them four things: a place for test sets with versions, a fast way to run them, judges that can be trusted, and a gate with a clear yes or no. Who uses it? ... Prompt engineers 20 times a day, and release managers once a week. So I need a fast small run and a complete big one."
N: Two users with two rhythms. This one question shapes the whole design.
---
T: 5
Q: How much work is this?
W: "Not much, it is only testing."
S: "200 teams, 500 complete runs a day, 2,000 cases each, three tries: 3 million answers a day, plus 3 million judge calls. With our token prices, that is about $1,600 for the answers and $1,300 for the judges, so $2,900 a day. And it all comes in the morning. So I need three things: a cache for answers that did not change, a queue with the batch price for big runs, and a small set for quick checks."
N: Evaluation is not free. The number leads directly to three parts of the design.
---
T: 11
Q: A developer changes one word in the prompt. What happens?
W: "All tests run."
S: "First the quick set: 50 cases, chosen so that they cover all groups, in under two minutes. They run on the fast queue. The result is a comparison with the version that is live now: won 3, lost 1, and the lost one is shown with both answers. Before the release, the complete set runs, 2,000 cases, three tries, in about 20 minutes."
N: Showing the lost case with both answers is worth more than any score. Developers learn from examples.
---
T: 17
Q: The new version has 83%, the old one 81%. Release?
W: "Yes, it is better."
S: "I look at each case, not at the two averages. Of 2,000 cases, 1,830 have the same result. 105 are won, 65 are lost. That is clearly more than chance: I would expect about 85 to 85, and a difference of 40 is about three times the normal swing. So it is better. But 30 of the 65 lost ones are in Hindi. So the total is better and Hindi is worse. The gate says no, or yes without Hindi."
N: First chance, then groups. In this order.
---
T: 24
Q: Your judge is a model. Why should I believe it?
W: "It is a very good model."
S: "Because I measure it. Each judge has its own test: 200 answers that two people have judged. The platform shows how many of the bad answers it finds, and how often it accuses a good one. A judge below the limit cannot be used for the gate. And the version of the judge is part of every result, so a new judge can never quietly change the numbers."
N: The judge is treated like every other part: with a version and a test. That is the core of a serious platform.
---
T: 30
Q: Teams say the gate blocks them for nothing.
W: "They must follow the rules."
S: "Then I look at the blocks of the last month. If the same version passes at the second try, the gate measures noise. That destroys trust faster than anything. So: more tries for unstable cases, a clear minimum difference, and each block shows the three worst cases. There is also a way around it: a named person can release anyway, with a reason, and it is written down. If a team uses it every week, the rule is wrong."
N: The way around is part of the design. Without one, people build a secret one.
---
T: 36
Q: All tests are green, and in production the users are unhappy.
W: "Then the tests are bad."
S: "Yes, the test set no longer looks like real life. So the platform takes 200 real conversations each week, without names, and compares: length, language, topics. If 30% of the real questions are about a topic with only 2% of the cases, there is a warning. And each bad answer from production can become a test case with one click."
N: A test set gets old. The candidate has a way to see it.
@end

## The answer in one minute {must|1}
@say
"Each team has its own test sets, with versions and groups. A change runs 50 cases in two minutes, a release runs 2,000 with three tries. Results are compared case by case with the live version, and each group is looked at alone. Judges are models that have their own tests against people. The gate has a rule that was written before, and a named person can go around it with a reason. Real conversations flow back into the test sets, because old tests are the most frequent reason for green lights and unhappy users."
@end

## Requirements {must|3}
### What to ask
1. What do we test: prompts, models, or complete applications with search and tools?
2. Who uses the result: a developer at noon, or a release manager on Friday?
3. Is there a written rule for "good enough", or must the platform help to find one?
4. Are there real user questions that we may use?
5. How fast must the first answer come?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Quick check | 50 cases in 2 minutes | A developer tries 20 times a day. After 2 minutes, they do something else | A fast queue with reserved capacity |
| Release check | 2,000 cases, 3 tries, 20 minutes | 2,000 cases show a difference of about 2 points | Many calls at the same time, cache |
| Same input, same result | A run can be repeated after a year | Somebody will ask: "Why did we release this in March?" | Versions of everything |
| Trust | A version that passed does not fail at the second try | If the second try passes, nobody believes the gate any more | Enough cases, clear minimum difference |
| Private data | Test cases can contain real texts | Real questions are the best ones, and they contain names | Names removed, rights per team |
| Cost | Under $3,000 a day | More than that, and somebody will switch it off to save money | Cache, batch price |

## How big is it? {must|3}
```text file="Work and cost, with the token prices from Latency and cost"
Answers     500 runs x 2,000 cases x 3 tries  = 3 million a day,  1,500 in + 300 out     $1,560
Judge       3 million a day,                                     2,000 in + 100 out     $1,330
Together                                                                                about $2,900 a day
If 60% of the answers come from the cache (prompt changed only for one part)            about $1,200
```
```text file="Can 2,000 cases be ready in 20 minutes?"
6,000 answers of about 11 seconds, 100 at the same time     = 11 minutes
6,000 judge calls of about 4 seconds, 100 at the same time  = 4 minutes, and they start while answers still run
```

## Architecture {must|5}
@flow From a change to a decision. Click a box for the reason, the alternative and the trap.
col: c|Change|prompt, model, code|bx|A new version of the application, with a clear name.|Everything that changes the answer is part of the version.|Only the prompt has a version.|The index changed, and nobody knows it.
col: p|Planner|which cases?|b|Takes the quick or the full set. Leaves out what is already in the cache.|Speed and money.|Always run everything.|Teams stop using it.
col: r|Runners|many at the same time|t|Send the cases to the real application, in a test area.|Test the complete system and not only the prompt.|Call the model directly.|Search and tools are not tested.
col: j|Judges|code, model, people|a|Each criterion has its own judge.|Code is cheap and exact.|One model for everything.|Expensive, and wrong for numbers.
col: g|Gate|compare and decide|r|Case by case with the live version, per group, with the written rule.|A clear yes or no.|A dashboard and an opinion.|The date always wins.
col: m|Live|1%, then all|b|Watches the same criteria with real users.|Tests never cover everything.|Release to all.|Users are the test.
edge: c>p, p>r, r>j, j>g, g>m, m>p_:new cases
@end

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Test sets with versions | Git for small ones, file storage plus a table for large ones | Every run points to one exact version | - |
| Planner and queue | A queue with two levels, quick and complete | Quick runs must never wait behind a large one | - |
| Runners | Simple workers without state | A worker may die, the case is tried again | Agents: closed areas, see below |
| Results | A column store such as ClickHouse | "Compare 2,000 cases of two runs by 20 groups" in one second | Small teams: PostgreSQL |
| Judges | Prompts with a version, called like any model | Same tests, same releases | - |
| Gate | A step in the normal build and release system | Developers see it where they work | - |

The last row matters most for success. A platform with a beautiful own website that nobody opens is worth less than a red cross in the release.

## One run, start to finish {must|3}
The support team changes prompt v31 to v32: shorter answers.

```json file="One case in the result"
{
  "case": "refund-037", "group": ["refund", "hindi"],
  "live_version": {"passed": [true, true, true], "answer": "जी हाँ, 7 दिनों के भीतर ..."},
  "new_version":  {"passed": [false, true, false], "answer": "Yes, within 7 days ..."},
  "why": "Answered in English to a question in Hindi",
  "result": "lost"
}
```
```text file="What the team sees"
Version v32 against live v31                 2,000 cases, 3 tries
Won 105    Lost 65    Same 1,830             better: yes, this is not chance
By group         won    lost
  English         88      24                 better
  Hindi           11      30                 WORSE
  Tools            6      11                 unclear, more cases needed
Critical cases   50 of 50 passed
Cost per answer  -22%     First word  same
GATE: NO. Reason: group "Hindi" loses 19 more than it wins (allowed: 5)
```
The developer adds two words to the prompt, "in the user's language", and runs again. Now Hindi is 12 won, 10 lost. The gate says yes.

### What the platform stores for each answer
```json file="One row in the results. 3 million of them each day"
{
  "run": "r-7712", "case": "refund-037", "try": 2,
  "app": {"prompt": "v32", "model": "medium-2026-11", "index": "2026-12-28", "tools": "v9"},
  "answer_file": "s3://.../r-7712/refund-037-2.json",
  "judges": [{"name": "right-language", "version": 3, "passed": false, "why": "Answer is in English"}],
  "ms": 6120, "tokens_in": 1480, "tokens_out": 204
}
```
With `app` complete, you can answer the question that always comes: "The score fell last Tuesday. What changed?" The platform compares the four fields of both runs and says: "Only `index` is different."

### Edge cases on this path
| Case | What happens |
|---|---|
| The model service answers with an error | The try is repeated. An error is never counted as a wrong answer |
| 3% of the cases have no result at the end | The gate says "not complete", and not "yes" |
| The live version changed while the test was running | The comparison is with the version from the start. A note says so |
| Two teams test the same application at the same time | Each run has its own copy of the test database |
| The judge gives an answer in the wrong form | One more try, then "no result". Over 1%, the judge itself has a problem |

## Deep dive: is it real or chance? {must|5}
**The problem.** Every run gives slightly different numbers. If the gate reacts to noise, nobody believes it.

@steps
1. **Compare the same cases.** Only cases with a different result count. Here 105 + 65 = 170.
2. **How far from the middle?** If nothing had changed, about half would be won: 85. The normal swing is about half of the square root of 170, so 6.5. We have 105, which is 20 more, three times the swing. That is real.
3. **Minimum difference.** Even a real difference can be too small to matter. Rule: at least 1 point, or no release *because of quality*.
4. **Groups need enough cases.** With 17 different ones in "Tools", 6 against 11 says nothing. The platform says "unclear", and never "worse".
@end

| Won / lost | Swing | Distance from the middle | Meaning |
|---|---|---|---|
| 105 / 65 | 6.5 | 3.1 times | Real |
| 11 / 30 (Hindi) | 3.2 | 3.0 times | Real |
| 6 / 11 (Tools) | 2.1 | 1.2 times | Unclear |

@live The interviewer pushes on many groups
I: You look at 20 groups. By chance, one of them will always look bad.
Y: Right. With 20 groups and a limit of two swings, about one of them looks bad for no reason in each run. So for groups, I take three swings. And a group that is only a little bad gets an automatic second run with new tries, before the gate says no.
I: A case passes sometimes and fails sometimes. What is it worth?
Y: I count how often: 2 of 3 is 0.67. Very unstable cases get ten tries. If a case is unstable in the *live* version too, it tells us little about the change, but a lot about the product. I show these cases in a separate list.
N: "By chance, one of 20 looks bad" is a classic trap. The candidate knew it, and had two answers.
@end

## Deep dive: 6,000 answers in 20 minutes {must|4}
**The problem.** At 9:30 in the morning, everybody starts a run.

```text file="The morning"
500 runs a day, 60% of them between 9 and 11       = 150 runs per hour
150 x 6,000 answers                                = 900,000 per hour = 250 per second
250/s x 1,500 tokens in and 300 out                = 32 replicas busy, with 70% use 46 replicas, 185 GPUs
On average over the day                            = 35 per second, a seventh
```
If we buy 185 GPUs for two hours in the morning, they do nothing for the rest of the day. So we make the work smaller and move it.

**1. Do not calculate what you know.** The key of the cache is everything that changes the answer:

```text file="The cache key"
hash( prompt v32 + model medium-2026-11 + settings + case text + index 2026-12-28 + tools v9 + try number )
```
The *live* version is tested again and again, by every run, always with the same key. So half of all answers come from the cache at once. Why is the try number in the key? Without it, all three tries would get the same stored answer, and you would think that the application is perfectly stable.

**2. Stop early.** After 400 of 2,000 cases, the platform looks: 12 won, 71 lost. This version will never pass. Stop, show the lost cases, save 80%.

**3. Put quick runs first.** 40 streams are always reserved for them. A quick run needs 50 × 3 = 150 answers, 11 seconds each, 40 at the same time: about 45 seconds.

**4. Complete runs may wait.** "Ready at 11:40" is fine for a release in the afternoon. At night, they get the batch price.

```text file="After these four steps"
Peak work       250 per second  ->  half from the cache 125  ->  stopped early 100  ->  the rest moved: about 50
GPUs            185             ->  about 40
```

@live The interviewer pushes on the cache
I: You stop early after 400 cases. Does this not make mistakes more probable? If I look ten times, I will find a bad moment by chance.
Y: Yes, that is a real trap. So the limit for an early stop is much stricter than at the end: only if the difference is over five times the normal swing. And I stop early only for "no", never for "yes". A yes needs all cases.
I: A developer changes the prompt 20 times in an hour, and looks at the same 50 cases.
Y: Then the prompt slowly fits these 50 cases, and not real life. That is why the complete set has a secret part that developers never see as text. They see only: "secret part: 3 lost, topic refund." If the open part gets better and the secret one does not, the page says so.
N: Two traps from statistics, looking too often and learning by heart. Both answers are practical.
@end

## Deep dive: judges as products {must|4}
```text file="The card of one judge"
Name            supported-by-source, version 4
Asks            "Does the source contain every fact of the answer? List the ones that are missing."
Tested against  200 answers, each judged by two people. The two people agree in 91%
Finds           36 of 40 bad answers (90%)
Accuses         6 of 160 good answers (4%)
May be used for the gate: yes (limit: finds 85%, accuses 5%)
Next check      1 April, or when the model changes
```
Three rules keep judges honest:

- **One question for each judge.** "Is it good?" is five questions. If one number falls, you must know which one.
- **A new judge is a new number.** Old results are judged again with the new version before anybody compares.
- **People stay in the loop.** Each week, 50 answers go to people, most of them where two judges disagree.

### The library that every team gets
200 teams must not invent 200 versions of "faithfulness". So the platform has ready metrics, each with a card, a version and a test:

| Family | Metrics | Needs a right answer? | Runs |
|---|---|---|---|
| Form | JSON valid, language, length, forbidden words | No | Each commit, 100% live |
| Search | Recall@k, nDCG, context recall | Yes | Release |
| | Context relevance | No | 2% live |
| Answer | Faithfulness, answer relevance, citations | No | Release, 2% live |
| | Correctness, "no" at the right moment | Yes | Release |
| Agent | End state, tools, arguments, pass^k | Yes | Release |
| | Forbidden actions, circles, claimed but not done | No | 100% live |

What they mean is on [RAG metrics](#rag-metrics) and [Agent metrics](#agent-metrics). Two rules: a team may add its own judges, but it may not change the formula of a common one, or nobody can compare. And a metric without a reaction ("if under X, then Y") cannot be put into a gate.

### How a judge gets its card
@steps
1. **Collect 200 answers** from real runs, at least 40 of them bad. Bad ones are rare, so search for them: old complaints, weak versions.
2. **Two people judge each,** without seeing each other. Where they differ, they talk, and the instruction gets a new sentence.
3. **Write the judge** with this instruction, and three examples: clearly good, clearly bad, and one at the border.
4. **Run it on the 200.** Look at every difference. In a third of them, the *people* were wrong.
5. **Test it against tricks:** the same bad answer, but longer, more polite, with sources that do not exist. Does it still say no?
6. **Give it a date.** After three months, or with a new model, again.
@end

```text file="Step 5: the same wrong answer in four forms"
"You can return it within 30 days."                                        judge: wrong     right
"Great question! You can return it within 30 days."                        judge: wrong     right
"According to our policy [2], you can return it within 30 days."           judge: RIGHT     <- fooled by the source
Long text with 5 points, one of them "30 days"                             judge: RIGHT     <- fooled by the length
```
Two of four. After that, the question was made smaller: not "Is this answer right?", but "Which time limit does the answer name? Which one does the source name?" Then code compares the two numbers. **The best judge is one that only reads, and lets code decide.**

@live The interviewer pushes on judges
I: Your judge is from the same company as the model that it judges. Is it fair?
Y: Judges often prefer texts that sound like their own. I test it: 200 pairs where people decided, half of them with an answer by the judge's own family. If it chooses its family more often than people do, I take another judge, or two from different companies. Where the two disagree, a person looks.
I: Two judges cost twice as much.
Y: Only for the gate, not for the quick runs. And mostly, I can replace them. Of our ten criteria, six are checked by code: language, length, format, amounts, forbidden words, sources exist. Only four need a model. That is the largest saving.
I: The judge finds 90% of the bad answers. So your number is wrong by 10%.
Y: The number itself, yes. The *comparison*, much less, because both versions are judged with the same mistake. And I can correct it: with 90% found and 4% wrongly accused, a measured 12% of bad answers means about 9% real ones.
N: The correction is easy to check: 0.9 × 9% + 0.04 × 91% = 11.7%. Few candidates can do this at the board.
@end

## Deep dive: test sets that stay alive {must|4}
| Danger | How the platform sees it | What it does |
|---|---|---|
| Real life has changed | Topics and length of real questions, compared each week | Warning with ten real examples |
| Learned by heart | The secret part gets no better, the open part does | Shows both numbers side by side |
| Wrong expected answer | A case that all versions fail | List: "Is this case wrong?" |
| The policy changed | A case names a source, and the source has a new version | Marks all its cases for a check |
| Private data | Search for names and numbers at import | Replaces them, a person looks at a sample |

The fourth row is easy to forget. In January, the refund time changes from 7 to 10 days. The new, correct answers now fail 40 old cases. Without the link to the source, the team would look for a mistake in the prompt.

@live The interviewer pushes on the owner
I: Who keeps 200 test sets clean? Nobody wants this job.
Y: Each set has an owner in the team, and the platform makes the work small: every week, ten suggestions. Five new cases from bad real answers, and five old ones that look wrong. One click each, ten minutes together. A set that nobody has touched for three months loses the right to open the gate.
N: The candidate designed for lazy people, which means for normal people.
@end

### How a set gets old, in numbers
```text file="Test set of the support team, and real life after nine months"
                             In the test      Real questions this week
Refund                          40%                 24%
Delivery                        30%                 27%
New product "Kiran Pay"          0%                 31%       <- came in May. No case!
Hindi                            5%                 22%
Average length                  14 words             9 words
```
The gate is green each week, and a third of the real questions are never tested. The platform compares both columns every Monday, and shows the largest difference first: "31% of the questions are about *Kiran Pay*. You have 0 cases. Here are 20 real ones."

**What makes a good new case?** Not the average question. Take those where the live version was *wrong*, or where two versions gave different answers. Ten such cases teach more than 200 easy ones. And take out easy ones: if a case was never lost in 30 runs, it costs money and says nothing. Keep a few of them, against surprises.

## Deep dive: testing agents {must|4}
**The problem.** An agent does not give one answer. It makes ten steps and changes a database. Two good runs can look completely different.

| What to look at | Example | Good for |
|---|---|---|
| The end state | The order has the state "refunded", 40,000, once | The main question: was it done? |
| Forbidden steps | Refund without looking at the date of delivery | Rules |
| The text for the customer | Is the amount right? | What people see |
| The way | 14 steps, normal is 6 | Cost, loops |

Never compare the way step by step with an example. An agent that finds a shorter way would fail.

```json file="A test case for an agent"
{
  "case": "refund-late",
  "start": "shop-db-v4, order 20931 delivered 9 days ago",
  "customer": "You want your money back. You are friendly, but you say that you were ill. Give the order number only when asked",
  "end_must": {"orders.20931.status": "delivered", "refunds.count": 0},
  "must_not": ["start_refund"],
  "text_must": "explains the 7 days, offers a person"
}
```
The customer is played by a model with an instruction. Without this, you can only test the first message.

**Agents need more tries.** Suppose that an agent solves a case in 90% of the tries. That sounds good. But a customer who comes eight times will see it work every time with a chance of only 0.9 × 0.9 × ... = 43%. So for agents, the platform shows two numbers: *solved on average*, and *solved in all eight tries*. The second one is what trust is made of.

@live The interviewer pushes on simulated customers
I: The customer is a model too. Maybe *it* makes the mistake.
Y: That happens, in 5 to 10% of the failed cases. It forgets the instruction, or it gives the order number at once. So each failed case is looked at by a judge with one question: did the customer follow the instruction? If not, the try does not count and is repeated.
I: What does such a test cost?
Y: 100 cases, 8 tries, about 10 model calls each for agent and customer: 8,000 calls. On our prices about $6. The time is the larger problem: one conversation needs two minutes. With 100 at the same time, that is 16 minutes.
I: Where does the start state come from?
Y: A small database with 200 orders, made once. Each try gets a fresh copy, which takes half a second. It must contain the strange cases: two orders on the same day, a refund that was already made, a customer without a phone number.
N: Every number is there, and the weakness of the method is named before it is asked for.
@end

## Failures {must|2}
| What fails | How you notice | What happens | What we do |
|---|---|---|---|
| The platform is down | Releases are waiting, the queue has no worker | Nobody can release | An emergency way with a named person. Never an open gate |
| The judge model has a limit | Waiting time for quick runs over one minute | Runs take hours | Reserved capacity for quick checks, the rest waits |
| The test area differs from production | A nightly run of the live version in both places gives different results | Green tests, bad reality | Same configuration, compared every night |
| A tool in the test sends real emails | A real address in the log of a test tool | Real customers get mail | Only copies of tools in the test area |

## Three green weeks {must|4}
@story The gate that always said yes
A team releases every two days. For three weeks, the gate is green each time. Then the support team calls: customers get old prices. Invented for practice.
@end

| Day | What they found |
|---|---|
| Monday, 10:00 | The live application gives old prices. The test set has 40 cases about prices. All green |
| 10:40 | They run one of the 40 by hand in the test area: wrong price. In the platform: right |
| 11:15 | The platform took the answer from its cache. It was three weeks old |
| 11:30 | The reason: the search index had been moved to a new system. Its version was no longer part of the key |
| 13:00 | Key repaired, cache deleted, all runs of three weeks repeated: 5 of 9 releases would have been stopped |

**The lesson.** A test platform has a special way to fail: it says "yes". Nobody complains about a yes. So test the platform itself:

@steps
1. **Broken versions on purpose.** Every night, a version with a known mistake goes through the gate: "answer always in English". If the gate says yes, somebody is called.
2. **5% without the cache.** A small part of the answers is always calculated again and compared with the stored one.
3. **Everything that was not measured is shown.** "Index version: unknown" must be red.
@end
The first is the best protection of all, and takes one afternoon to build. A smoke alarm also has a test button.

## Does the test predict real life? {must|3}
**The problem.** The platform says "3 points better". What happens with users?

```text file="The last 12 releases of one team (invented)"
Test difference      Users: "asked again"      Same direction?
 +3.1                 -1.2%                     yes
 +0.8                 +0.1%                     unclear
 +4.0                 +0.9%                     NO    <- longer answers. The judge liked them, users did not
 -0.5                 +0.4%                     yes
 ...                                            9 of 12 yes
```
9 of 12 is useful. If it were 6 of 12, the test would be a coin. So the platform keeps this table for each team, and each "no" is studied. Here, the judge for "complete" was changed.

### Rolling it out
@steps
1. **Two teams, one month.** With their real questions. Write the first 100 cases together with them, by hand.
2. **Only show, do not stop.** The gate says yes or no, but nobody must follow. Look at how often it was right.
3. **Stop only for critical cases** at first: 50 cases that may never fail.
4. **Then the complete rule,** when the teams themselves say that the "no" of the last weeks were right.
@end
If you begin with step 4, the first wrong "no" on a Friday afternoon ends the project.

@live The interviewer pushes on real life
I: Why do you need tests at all, if you can try each version with 1% of the users?
Y: Three reasons. A bad version hurts real people, also with 1%. A test needs 20 minutes and an experiment a week, so with tests I can try 50 ideas and give only the best to users. And for critical mistakes, such as wrong doses, 1% of the users is far too many.
I: Your team has 2,000 users a day. 1% are 20.
Y: Then an experiment says nothing. For small products, I use shadow mode: the new version answers all real questions, nobody sees it, and I compare. That gives 2,000 comparisons a day without any risk. Only what users *feel* is missing.
N: The candidate knows for which size each tool works.
@end

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: evaluation v1"
 1.  A model writes 5,000 test questions for each team.
 2.  The judge gives a grade from 1 to 10. The gate opens at an average of 8.
 3.  Each case runs once.
 4.  Only the prompt has a version number.
 5.  The judge always uses the newest model.
 6.  All results are shown as one number for each application.
 7.  If the gate is closed, developers can press "run again" until it opens.
 8.  Test cases are never changed, so that results can be compared.
```
@q Line 1: what do you get?
Questions in perfect sentences that use the words of the documents. The test is too easy. Use real questions.
@end
@q Line 2: why 8, and what does it mean?
Nobody knows. Grades move from day to day. Use yes-or-no questions and compare with the live version.
@end
@q Line 3: what does one try tell you?
Little. The same version can fail and pass. Three tries, and more for unstable cases.
@end
@q Line 4: the numbers fall, and the prompt is the same. Why?
The model, the search index or a tool changed. Everything that changes the answer needs a version.
@end
@q Line 5: what happens on the day of a new model?
All numbers move, and no team has changed anything. Fix the version, and test the judge again before a change.
@end
@q Line 6: which mistake becomes invisible?
A group that gets much worse, such as Hindi. Show groups, and the lost cases.
@end
@q Line 7: what does this button do to your statistics?
If you try ten times, chance opens the gate. **This is the line that makes everything else worthless.** A second run must add to the first one, not replace it.
@end
@q Line 8: what happens after a year?
The rules and the users have changed, and correct answers fail. Change cases with a new version of the set, and run the live version again for the comparison.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Two speeds | 50 cases quickly, 2,000 before a release | People use what is fast | - |
| Compare | Case by case with the live version | Shows real differences with fewer cases | First version: then a fixed limit |
| Judges | One question each, with a card | You know which number to trust | - |
| Gate | Written rule, per group, named way around | Clear, and nobody builds a secret way | Too many or too few blocks |
| Test sets | An owner, ten suggestions a week | Old tests are the main danger | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Two users, two rhythms | "20 times a day, and once a week" |
| 5 to 10 | 6 million calls, $2,900 a day | "So: cache, queue, quick set" |
| 10 to 24 | One change through the system | "Won 105, lost 65, but Hindi" |
| 24 to 36 | Judges with cards, trust in the gate | "If it passes at the second try, it measures noise" |
| 36 to 45 | Living test sets, decision log | "Green tests and unhappy users" |

## Follow-up questions {extra|3}
@q How do you evaluate an agent on this platform?
The case contains a start state: a small test database. The agent runs in a closed area. At the end, code compares the database with the expected state and checks the list of steps for broken rules. Agents need more tries, five to ten, because they are less stable.
@end
@q A team has only 30 test cases.
Then the gate cannot say much about quality, only about critical mistakes. The platform says so openly: "30 cases: only large differences can be seen." And it offers 20 real conversations to turn into cases.
@end
@q How do you compare the results of offline tests with real users?
For each release, store both: the difference in the test and the difference with 1% of the users. After 30 releases, you can see if they go in the same direction. If a judge does not predict real life, change the judge.
@end
@q Should the same platform test safety?
Yes, with other rules. For safety, there is no "won against lost". Each serious failure is a no. And these cases are visible only to few people, so that nobody trains for them.
@end

@q How large must a test set be to see a difference of 2 points?
Think of the cases with a different result. If 8% of the cases change between versions, 2,000 cases give 160 of them, and the normal swing is 6.3. A difference of 2 points is 40 more won than lost, so 20 from the middle: three times the swing. With 500 cases, it would be 1.6 times the swing, which is not enough. So 2 points need about 1,500 to 2,000 cases.
@end
@q Can a model write the test cases?
It can make many forms of a real one: with typing mistakes, in Hindi, very short, very angry. That is useful. It should not invent the questions themselves, because it asks what is easy for a model. And a person looks at each expected answer.
@end
@q What do you do if all versions fail one case?
First ask if the case is right. If yes, it is a wish and not a test. Move it into a list "not solved yet", outside of the gate, and look at it with each new model.
@end
@q How do you test something without a right answer, such as a poem?
Compare two versions side by side, and let people or a judge choose, with the order mixed. And test what can be tested: language, length, forbidden content. Do not invent a grade for beauty.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Public benchmarks | Own cases, two speeds | Asks who uses it, and designs for daily use |
| Comparison | Two averages | Case by case, groups | Chance with many groups, unstable cases |
| Judges | A strong model | Checked against people | A card with limits, versions, a plan for changes |
| Gate | A number | A written rule | Trust, a named way around, and what blocks teach |

@keys Remember these five
- Compare case by case with the live version, never two averages.
- Look at the groups. The total hides the damage.
- A judge has a version and its own test.
- If a version passes at the second try, your gate measures noise.
- Test sets get old. Feed them from real life every week.
@end

@refs
1. The sources for model judges and repeated tests are on the page [Evaluation](#evaluation).
2. Dror et al., "The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing", ACL 2018. The authors looked at many published comparisons of language systems and found that a large part did not check if the difference could be chance. They explain which test fits which measure. What it means for you: comparing case by case, as on this page, is the standard advice. [Paper](https://aclanthology.org/P18-1128/)
@end
