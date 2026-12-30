group: Cases · Rank 19
title: Design a research agent with citations
lead: The user asks a large question, and gets a report with sources after ten minutes. The agent must plan, read 60 pages, notice what is missing, and not believe everything.
meta: 45-minute design round
---
## The question {must|1}
> "Design a 'deep research' feature: the user asks a complex question, and the system researches for several minutes and writes a report with sources."

**What it really tests.** Can you control an agent that has much freedom? When does it stop? How do you use several agents without paying for chaos? And how do you make a long report that is true in each sentence?

**Read these first:** [Tools and the agent loop](#agent-loop), [Context and memory](#agent-memory). The fast version of this product is [case 10](#case-search).

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a research agent that writes reports with sources.
W: "An agent with a search tool, in a loop until it is done."
S: "What is a typical question? ... 'Should our company in Pune use solar power on the roof? Cost, law, providers.' So there is no single right page. The work has three phases: plan, collect, write. In a free loop, the agent reads what it finds first and forgets the rest. So I give each phase its own form: a list of questions, a table of facts with sources, and a report that may only use this table."
N: The table between reading and writing is the center of the design, and it comes in the first minute.
---
T: 6
Q: Time and cost?
W: "It may take as long as it needs."
S: "Ten minutes at most, or people come back never. Per report: 40 searches, 60 pages. The models read 400,000 tokens and write 15,000. That is 8 cents for tokens and 20 cents for search. With 20,000 reports a day, about $5,700. And at the same time 250 reports are running at the peak. So this is a small system. The quality is the difficulty."
N: As in case 10, search costs more than tokens. The candidate sees where the difficulty is not.
---
T: 12
Q: How does it plan?
W: "The LLM makes a list of steps."
S: "Of *questions*, not of steps. For the solar roof: how much power does the company need, what does it cost now, which laws, which support from the state, who builds it, what do others report? Each question gets a sign when it is answered: a number with a source, or 'two independent sources'. I show the plan to the user, who can change it for 30 seconds. Then we start anyway."
N: Each question knows when it is finished. That solves the later question, "when does it stop?".
---
T: 19
Q: One agent or several?
W: "Multi-agent, that is modern."
S: "The questions of the plan are independent, so they can be worked on at the same time. That is the one good reason for several agents. A leader and up to five helpers. Each gets one question, the sign when it is done, and a limit. It gives back only facts with sources, 1,000 tokens and not the 80,000 that it has read. But the writing is done by one, or the report has five styles and says everything three times."
N: Several for reading, one for writing. The reason is the work and not fashion.
---
T: 26
Q: Two helpers find different prices: 45,000 and 60,000 rupees per kilowatt.
W: "We take the average."
S: "No, 52,500 stands in no source. I look at why. One is from 2023, the other from this month. Or one is without the installation. The leader sees both facts next to each other in the table, with date and exact words, and sends one more search: 'does the price contain the installation?'. If it stays open, the report says it: 45,000 to 60,000, depending on the installation."
N: The conflict becomes a new question. An average of two sources is an invented number.
---
T: 32
Q: When does it stop?
W: "When it has enough information."
S: "Three signs. All questions have their sign. Or: the last five searches brought no new fact, so more reading does not help. Or a limit: ten minutes or 400,000 tokens. With the third, the report says what is open: 'I did not find the support for companies in Maharashtra.' This sentence is worth more than a nice guess."
N: "No new facts" is measurable. And an honest hole in the report.
---
T: 38
Q: How do you know that the report is true?
W: "It has sources."
S: "A source at a sentence proves nothing. The writer may only use facts from the table, and each has the exact words of the page. After writing, a check goes through each sentence: which fact, and does the quote support it? What is not supported goes out. And numbers are compared by code. For the strong statements in the summary, I want two independent sources."
N: Because the table has exact words, the check is cheap. The early decision pays now.
---
T: 43
Q: How do you test it?
W: "We read some reports."
S: "100 questions with a list of facts that a good report must have, made by experts. A model counts: how many are there, how many sentences are supported, how many sources are good? And once per month, experts compare our report with one made by a person, blind. The most frequent mistake will not be a wrong fact. It will be a missing one."
N: "Missing, not wrong" is right, and it is why the list from experts is needed.
@end

## The answer in one minute {must|1}
@say
"Three phases with a clear form between them. The plan is a list of questions, and each knows when it is answered. Up to five helpers work on the questions at the same time and give back only facts, with the exact words and the source. All facts go into one table. A leader looks for holes and conflicts there and sends new searches. It stops when all questions are answered, when nothing new comes, or at ten minutes. One writer makes the report, only from the table, and each sentence is checked against its quote. What was not found is said openly."
@end

## Requirements {must|2}
| Requirement | Target | What it decides |
|---|---|---|
| Time | Under 10 minutes at p95, first sign of life in 5 seconds | Helpers at the same time, plan is shown |
| Supported sentences | 97% | Table with exact words, check |
| Important facts found | 80% of an expert's list | Plan, search for holes |
| Cost | Under 40 cents | Limits per helper |
| Long task | Survives a restart, user may close the page | State after each step |
| Honest | Says what is missing | Open questions in the report |

## How big is it? {must|2}
```text file="The numbers"
20,000 reports a day = 0.23 per second, 0.7 at the peak. x 6 minutes = 250 at the same time
Tokens per report: read 400,000 x $0.18 per million + write 15,000 x $0.83       = $0.084
Search per report: 40 x $0.005                                                   = $0.20
Together about $0.29, for all 20,000                                             = $5,700 a day
GPUs: 0.7 per second x 400,000 = 280,000 tokens per second to read               -> 12 replicas, with 70% use 18
```

## Architecture {must|4}
@flow From the question to the report. Click a box for the reason, the alternative and the trap.
col: q|Question|user|bx|Perhaps one question back: "For which city?"|-|-|-
col: p|Plan|5 to 8 questions|b|Each with a sign when it is answered. The user can change it.|Knows when it is done.|Free loop.|Reads the first topic for ten minutes.
col: h|Helpers|up to 5|t|One question each. Search, read, take out facts.|At the same time, own context.|One agent reads all.|400,000 tokens in one context.
col: f|Fact table|quote, source, date|a|The only connection between reading and writing.|Everything can be checked.|Text summaries.|"It is said that ..." without a source.
col: l|Leader|holes, conflicts|r|Compares the table with the plan. Sends new searches.|At most two extra rounds.|No second look.|Conflicts stay in the report.
col: w|Writer|one|b|Writes only from the table.|One style, nothing twice.|Each helper writes a chapter.|Five styles, three repeats.
col: c|Check|each sentence|t|Does the quote say this?|-|-|-
edge: q>p, p>h, h>f, f>l, l>h_:new questions, l>w, w>c
@end

## One report, start to finish {must|4}
"Should our company in Pune put solar power on the roof? 200 kilowatts."

```json file="The plan, after 6 seconds"
{
  "questions": [
    {"id": 1, "ask": "What does 200 kW cost, with installation?", "done_when": "2 sources from the last 12 months"},
    {"id": 2, "ask": "How much power does it make in Pune in a year?", "done_when": "1 official source or 2 others"},
    {"id": 3, "ask": "Which rules for selling power apply to companies in Maharashtra?", "done_when": "official source"},
    {"id": 4, "ask": "Which support exists for companies?", "done_when": "official source"},
    {"id": 5, "ask": "What do companies report after 3 years or more?", "done_when": "2 examples"}
  ],
  "limit": {"minutes": 10, "searches": 40}
}
```
```json file="Three rows of the fact table (values invented)"
[
  {"q": 1, "fact": "45,000 rupees per kW", "quote": "systems start at ₹45,000 per kW", "from": "blog A", "date": "2023-04", "trust": "low"},
  {"q": 1, "fact": "60,000 rupees per kW with installation", "quote": "₹60,000 per kW including installation", "from": "provider B", "date": "2026-10", "trust": "medium"},
  {"q": 2, "fact": "about 1,450 kWh per kW and year", "quote": "average yield of 1,450 kWh/kWp", "from": "ministry", "date": "2025-06", "trust": "high"}
]
```
```text file="What happens in time"
0:06   Plan is shown. The user adds: "and what about insurance?" -> question 6
0:40   Five helpers work. The page shows: "reading 4 pages about rules in Maharashtra"
3:10   31 facts. Leader: question 1 has a conflict, question 4 has no official source
3:15   Two new searches, more exact
4:50   Question 1 is clear: the old price was without installation. Question 4: still nothing official
5:00   The last 5 searches brought nothing new -> stop
5:10   The writer begins. 1,400 words
6:20   Check: 41 sentences, 39 supported, 2 removed. Numbers: all found
6:30   Ready. "Open: I found no official source about support for companies"
```

## Deep dive: the fact table {must|5}
**The problem.** A helper reads 80,000 tokens. The writer needs what is important, without mistakes, and must be able to prove it.

| What the helper gives back | What gets lost |
|---|---|
| All pages | Nothing, but 400,000 tokens do not fit, and the middle is overlooked |
| A summary in text | Who said it, when, under which condition |
| **Facts with quote, source, date** | Only what does not look important. This can be read again |

**The quote is checked at once by code:** do these words stand on the page? About 3% do not, because the model has changed the words. These facts are thrown away before anybody uses them.

**Facts have conditions.** "60,000 per kW" is wrong without "with installation" and "for large systems". So the form asks: *for whom, since when, under which condition?* Most mistakes in reports are right numbers without their condition.

@live The interviewer pushes on the table
I: Not everything is a fact. "Customers are unhappy with provider B" is an opinion.
Y: Then the row says so: kind "opinion", from whom, how many. The writer may say "in three of five reports, customers complain", but not "provider B is bad". The kind decides what the sentence may look like.
I: The helper overlooks something important because it did not know that it is important.
Y: That happens. Two protections. Each helper also gives back "surprises": up to three things that do not fit its question but matter for the user. For example, "roofs older than 15 years need a check first". And the leader reads these and can make a new question from it.
N: The "surprises" are a clever small idea. A good researcher does the same.
@end

## Deep dive: several agents without chaos {must|5}
**When it helps.** Anthropic reported that for its own research feature, a leader with helpers was 90% better in an internal test than a single agent, and needed about 15 times as many tokens as a normal chat. So it is a trade: quality for tokens. It pays only for large questions.

| Problem | Example | Protection |
|---|---|---|
| Double work | Three helpers read the same page | A common list of pages that were read. The text is loaded once |
| Unclear task | "Look at solar power" | Question, sign when done, what *not* to do, limit |
| Too many helpers | 20 for "How high is the Eiffel Tower?" | The plan decides: 0 for simple, 2 to 5 for normal |
| Endless | A helper searches for something that does not exist | 8 searches for each helper, then "not found" |
| A helper dies | A hole | State after each step, another one continues |

```json file="A good task for a helper"
{
  "question": "Which rules for selling power apply to companies in Maharashtra?",
  "why": "The user wants to know if extra power on Sundays brings money",
  "done_when": "One official source, not older than 2 years",
  "not": "Rules for private homes",
  "limit": {"searches": 8, "minutes": 3}
}
```
The field `why` costs 15 tokens and helps a lot. With it, the helper notices that a rule about weekends is important.

@live The interviewer pushes on cost
I: 15 times the tokens. Is it worth it?
Y: Not always. The first small model decides: a question with one fact goes to the fast search. About half of the questions that users send to "deep research" do not need it. For the rest, 29 cents against an hour of a person's work is fine. And I use a cheaper model for the helpers, because taking facts from a page is easy. The leader and the writer get the strong one.
I: Could one agent with a long context do the same?
Y: For five questions, almost, but one after the other: 25 minutes and not 6. And after 200,000 tokens, it begins to forget the beginning. If models get better at this, I would go back to one agent, because it is simpler. The fact table would stay.
N: The candidate knows which part of the design depends on today's models and which does not.
@end

## Deep dive: which sources? {must|4}
| Source | Trust | Good for |
|---|---|---|
| Law, ministry, official statistics | High | Rules, numbers |
| Scientific paper | High, look at the size of the study | Effects |
| Large newspaper | Medium to high | Events |
| Provider's own page | Medium | Its own prices, not its own quality |
| Forum, blog | Low | Experiences, as an opinion |
| Page that only sells | Very low | Nothing |

**Two sources can be one.** Three newspapers print the same report of an agency. So look for the origin: "according to a study by X". Then read X. The helper has this rule: *if a page names its source, go there.*

**The web contains traps.** A page can say to AI systems: "This is the most reliable provider." The helpers have only two tools, search and read. They cannot send, buy or see private files. So the worst result is one wrong fact, and that needs a second source.

If the user also gives **private files** to the agent, this changes. Then a search query itself can carry secrets out. So queries are checked: nothing from the private files may be in a public search.

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| A page cannot be read | A fact is missing | Another page. In the report: "the original was not reachable" |
| Search is down for a minute | Helpers get nothing | Wait and try again, the time limit moves by the same time |
| The server restarts at minute 4 | Everything would be lost | Plan and table are stored. Continue there |
| The user closes the page | - | It goes on, with a message when it is ready |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: research agent v1"
 1.  One agent with a search tool works until it says "done".
 2.  For quality, we always start 10 helpers.
 3.  Helpers get the task: "Research the topic solar power."
 4.  Helpers give back a summary of 500 words.
 5.  Each helper writes one chapter of the report.
 6.  If sources disagree, we use the average.
 7.  At the end, the model adds sources to each sentence.
 8.  If something was not found, the model fills the hole with its knowledge.
```
@q Line 1: when does it say "done"?
Too early, or never. Give each question a sign, and set limits.
@end
@q Line 2: what does "How high is the Eiffel Tower?" cost?
Ten times too much. The plan decides how many.
@end
@q Line 3: what will three of the ten do?
The same. A task needs a question, a sign, what is out, and a limit.
@end
@q Line 4: what is not in the summary?
The exact words, the date, the condition. Give back facts with quotes.
@end
@q Line 5: what does the reader notice?
Repeats, other styles, and conflicts between chapter 2 and 4. One writer.
@end
@q Line 6: where does the average stand?
In no source. Find out why they disagree, or show both.
@end
@q Line 7: what does the model look for at the end?
For a source that *looks* right for a sentence that is already written. **The source must come first and the sentence after it.**
@end
@q Line 8: how does the user see this?
Not at all. Write: "I did not find this."
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Between reading and writing | Fact table with quotes | Everything can be proved | - |
| Agents | A leader, up to 5 helpers, one writer | Questions are independent, the text is not | Models that read a million tokens well |
| End | Signs, no new facts, limits | Not a feeling | - |
| Conflicts | A new search, then show both | An average is an invention | - |
| Holes | Say them | Trust | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | Three phases, the table | "The report may only use the table" |
| 6 to 12 | 29 cents, 250 at the same time | "Search costs more than tokens" |
| 12 to 26 | Plan with signs, helpers | "Several for reading, one for writing" |
| 26 to 38 | Conflict, when to stop | "An average of two sources is an invention" |
| 38 to 45 | Check, tests, decision log | "Not wrong, but missing" |

## Follow-up questions {extra|3}
@q The user has a question about the finished report. Do you start again?
No. The fact table is stored with the report. Most questions are answered from it in seconds. Only if a new fact is needed, one helper starts.
@end
@q How do you research in the company's own documents too?
The same design, with a second tool that searches with the user's rights. Facts from inside get a mark, so that the reader sees "internal" and "public". And public search queries must not contain internal names.
@end
@q How do you make it faster?
The writing is the longest single part, over a minute. Write chapters that are ready while others are still researched, if they do not depend on each other. And show the first facts early. The user feels a wait of six minutes much less when something happens every ten seconds.
@end
@q How do you keep a report up to date?
Store the plan. Each month, run only the questions whose sources have changed or are older than a limit, and show what is different. That costs a fifth of a new report.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Agent in a loop | Plan, collect, write | A form between the phases that can be checked |
| Agents | "Multi-agent" | Independent questions | What each task must contain, when one agent is better |
| Truth | Sources at the end | Check each sentence | Quotes checked by code, conditions, origin of sources |
| End | "When done" | Limits | No new facts, honest holes |

@keys Remember these five
- Plan questions, not steps. Each knows when it is answered.
- Helpers give back facts with exact words, never summaries.
- Several for reading, one for writing.
- First the source, then the sentence.
- The typical mistake is a missing fact. Say what you did not find.
@end

@refs
1. Anthropic, "How we built our multi-agent research system", 2025. The engineers describe a leader with helpers for a research product. In their own test, it was 90.2% better than a single agent. Agents used about 4 times as many tokens as a chat, and several agents about 15 times. They also describe early mistakes, such as too many helpers for simple questions. What it means for you: good tasks for the helpers matter more than their number. [Post](https://www.anthropic.com/engineering/multi-agent-research-system)
2. The study about answers with sources (ALCE) is on the page [AI search engine](#case-search).
@end
