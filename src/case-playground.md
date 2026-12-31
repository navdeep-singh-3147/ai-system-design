group: Cases · Rank 5
title: Design a prompt playground
lead: A page where people write a prompt, try it on several models, compare, save versions and share. It looks like a simple form. The interesting parts are versions, streams and trust.
meta: 45-minute design round
---
## The question {must|1}
> "Design a playground where users can write prompts, run them on different models, compare the results, save them and share them."

**What it really tests.** This is a product question. The interviewer wants to see if you ask what users do, design clear data and a clean API, and handle details such as "what exactly did I run last Tuesday?". The model is only a service that you call.

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Streaming](#streaming) | Tokens go to the user one by one over an open connection. Give each a number and keep them for some minutes, so that a user can come back and continue. | Three answers at the same time |
| [Evaluation](#evaluation) | Test with real cases, compare two versions case by case, and look at each group. A model can be the judge, if you have tested the judge against people. | Comparing two versions of a prompt |

The word *case* below means a test input.

**Helpful for deeper questions, not required:** [Prompting and in-context learning](#prompting), [How LLMs generate text](#llm-basics), [Releasing and operating](#llmops).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a prompt playground.
W: "A text box, a send button, and we call the model."
S: "Who is it for? ... Developers who want to use the prompt in their product later. Then the real product is not the text box. It is the way from a first idea to a prompt that runs in production: try, compare, save, share, use by API. So a prompt is a thing with versions, like code, and each run must be repeatable."
N: The candidate found the real product with one question. Everything later follows from "like code".
---
T: 5
Q: How large?
W: "Millions of users, so we need sharding."
S: "100,000 people a day with 20 runs are 2 million runs, 23 per second, about 70 at the peak. Many compare two or three models, so 150 model calls per second. A run is about 10 KB of text, so 20 GB a day, 7 TB a year. One normal database for prompts, and cheap storage for the texts of old runs. This is not a large system. So I spend my time on the data model and on the user's experience."
N: A strong candidate also says when something is small.
---
T: 10
Q: Show me the data model.
W: "A table 'prompts' with id, text and user."
S: "Three things. A *prompt* has a name and an owner. A *version* belongs to a prompt and never changes: text, variables, model, settings. A *run* belongs to a version and stores the exact input, the answer, tokens, time and cost. If you press save, a new version appears. If you run without saving, there is a hidden draft version. So for every answer, I can show exactly what made it."
N: The hidden draft version is the detail that shows experience: people run 30 times before they save once.
---
T: 17
Q: The user compares three models side by side. What happens?
W: "The browser calls three APIs."
S: "Then our keys would be in the browser. No. The browser sends one request: this version, these inputs, three models. The server creates three runs and starts three model calls. All three streams come back on one connection, each piece marked with its run. If one model fails, the two others continue, and the failed one shows a button 'try again'."
N: Keys, one connection, partial failure. Three good points in a short answer.
---
T: 23
Q: Same prompt, same model, same settings. Yesterday it was good, today it is different. The user is angry.
W: "Models are random."
S: "There are three possible reasons, and the page should show which one it is. One: chance. With temperature above 0, answers differ, and even at 0 small differences remain, because of how batches are calculated. Two: the model name 'medium' points to a new version. So we store the exact version and show 'the model was updated on Monday'. Three: a file or a variable has changed. We store a copy of every input. And there is a button 'run ten times' that shows how stable the prompt is."
N: The candidate turns an angry user into a feature.
---
T: 30
Q: A user shares a prompt by link.
W: "We create a public URL."
S: "First question: what is in it? A prompt often contains a real email or a customer's name in the inputs. So sharing asks: only the prompt, or also the runs? The default is only the prompt. The link shows one fixed version. And the reader runs it on their own account, so that a link on a popular page does not cost the owner $5,000."
N: "Who pays for the run?" is a question that most candidates forget.
---
T: 35
Q: How does the prompt get into production?
W: "They copy the text into their code."
S: "Many will. We offer a better way: the code calls a name, 'refund-answer, label production'. The label points to version 14. To release version 15, they move the label, and to go back, they move it back. The code keeps a copy in memory, so if our service is down, their product still works with the last version."
N: The playground must never be able to stop somebody's product. The candidate said it without being asked.
---
T: 40
Q: How do people find out if version 15 is really better?
W: "They try some examples."
S: "They save inputs as cases, up to a few hundred. One click runs 14 and 15 on all of them, and shows won and lost. That is a small version of the evaluation platform. For the start, I would build only this: a table with inputs, two columns with answers, and a thumb up or down."
N: The candidate knows the big solution and proposes the small one.
@end

## The answer in one minute {must|1}
@say
"A prompt is like code. It has versions that never change, and each run stores the version, the exact model, the input and the answer. The browser sends one request, and the server starts one call for each model and sends all streams back on one connection. Keys stay on the server. A shared link shows one fixed version, without private inputs, and the reader pays for their own runs. In production, the code asks for a label, such as 'production', and keeps a copy. So a release is only a moved label, and our failure never stops their product."
@end

## Requirements {must|3}
### What to ask
1. Is this for our own people, or for customers outside?
2. Do they want to try things, or bring prompts into production?
3. Which models: only ours, or also from other companies?
4. Do teams work together on one prompt?
5. Who pays for the runs?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| First word | Under 1 second | People try 20 times in a row. Each second of waiting is felt 20 times | Streams, a short way to the models |
| Compare | Up to 4 models at once | More than four columns do not fit on a screen | One request, several runs |
| Repeat | Any run can be shown again exactly | "What did I run?" is the most frequent question | Versions that never change, copies of inputs |
| Do not lose work | No typed text is lost when the browser closes | The browser can crash at any time. Two seconds of typing are easy to write again | Draft saved every 2 seconds |
| Share | By link, with clear rights | Prompts contain customer data more often than people think | One version, no private data by default |
| Production use | Our failure does not stop them | Our release must never be a risk for their product | Label, copy in memory |
| Cost | A user cannot spend more than they want | One click can start 2,400 calls | Estimate before, limit per day |

**Not in this round:** training of models, long agents, a marketplace. Say it aloud.

## How big is it? {must|2}
```text file="The numbers"
100,000 people x 20 runs             = 2 million a day, 23 per second, 70 at the peak
1.5 to 2 models for each run         = up to 150 model calls per second
Open streams: 150 x 10 seconds       = 1,500. One server could hold them
Storage: 2 million x 10 KB           = 20 GB a day, 7.3 TB a year
Prompts: 1 million people x 30 x 5 KB = 150 GB
```
**So what?** One database with a copy, three servers, and file storage. Say "this is small" with confidence. The interviewer now wants to see quality and not size.

## Architecture {must|4}
@flow The playground. Click a box for the reason, the alternative and the trap.
col: b|Browser|editor, streams|bx|Saves a draft every 2 seconds. Shows up to four streams.|Feels like an editor.|Send each letter.|Too many writes.
col: a|Playground API|prompts, versions, runs|b|Checks rights and limits, fills in the variables, creates the runs.|Keys and rules stay on the server.|Call models from the browser.|Everybody can read the key.
col: g|Model gateway|one way to all models|t|Translates to each provider, counts tokens, retries.|A new model is one new adapter.|Provider code everywhere.|Each new model changes ten files. ;; d|Database|prompts, versions, labels|a|Small and important.|Transactions for versions and labels.|Put runs here too.|The large table makes everything slow.
col: m|Models|own and external|r|Give a stream.|-|-|- ;; f|File storage|texts of runs|a|Large and seldom read.|Cheap.|Keep forever.|Private data stays for years.
edge: b>a, a>g, a>d, g>m, a>f
@end

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Prompts, versions, labels | PostgreSQL | Small, needs transactions | - |
| Texts of runs | S3 or similar, one object for each run | 7 TB a year, seldom read | - |
| List of runs with filters | A table with small columns: time, model, cost, tokens | "My runs from Tuesday, over 1 cent" | Billions of rows: a column store such as ClickHouse |
| Streams | One HTTP connection with server-sent events | Simple, works through company networks | You need to send much from the browser too: WebSocket |
| Tests with 300 cases | A queue and workers | May take minutes, must survive a closed browser | - |
| Labels for production | A small service with a cache at many places | Read a million times, written ten times a day | - |

### The API in five lines
```text file="Endpoints"
POST /runs                          {version or draft, inputs, models}  -> a stream
GET  /prompts/{name}/versions       all versions, newest first
POST /prompts/{name}/versions       save, with "based_on": 14
PUT  /prompts/{name}/labels/{label} move a label, only for some people
GET  /resolve/{name}/{label}        used by products: gives the text of the version
```
The last line has other needs than the four above. It is called by machines, must answer in 20 ms and may never be down. So it runs as its own small service, with its own copy of the data. If somebody breaks the editor with a release, products do not notice.

## One comparison, start to finish {must|4}
Priya tests a prompt that writes answers to refund questions. She wants to compare two models.

```json file="1. What the browser sends"
{
  "prompt": "refund-answer",
  "draft": {
    "system": "You answer for the Kiran shop. Use only the rules below.\n{{rules}}",
    "user": "{{question}}",
    "settings": {"temperature": 0.2, "max_tokens": 300}
  },
  "variables": {"rules": "Refund within 7 days ...", "question": "Phone broken on day 5. What now?"},
  "models": ["medium", "small"]
}
```
@steps
1. **Check.** Are all variables filled? `{{rules}}` and `{{question}}`, yes. If one is missing, the page says so before anything costs money.
2. **Estimate.** 620 tokens in, at most 300 out, two models: at most $0.0007. Under the limit of the user.
3. **Store.** A hidden draft version `v14-draft-7`, and two runs with the state "running".
4. **Call.** Both models at the same time. `medium` means today `medium-2026-11`. The exact name is stored.
5. **Stream.** One connection carries both answers.
6. **Finish.** Tokens, time and cost are written to each run.
@end

```text file="2. What comes back on one connection"
{"run": "r1", "seq": 1, "text": "I am sorry"}
{"run": "r2", "seq": 1, "text": "You can"}
{"run": "r2", "seq": 2, "text": " send it back"}
{"run": "r1", "seq": 2, "text": " that your phone"}
{"run": "r2", "end": "done", "first_word_ms": 210, "total_ms": 1900, "tokens": {"in": 620, "out": 84}, "cost": 0.00006}
{"run": "r1", "end": "error", "why": "model is overloaded", "try_again": true}
```
Run 1 failed in the middle. The page keeps the text that has arrived, marks it as not complete, and offers "try again" for this one only.

### Edge cases on this path
| Case | What happens |
|---|---|
| The user presses run twice | The second click joins the running runs: same draft, same inputs, within 2 seconds |
| A variable contains `{{name}}` itself | Variables are filled once. The result is not searched again for variables |
| A model is slower than the others | Each column shows its own clock. The fast ones can be read already |
| The text is too long for one of the models | This column says so before the run. The others start |
| The user closes the tab | Runs finish on the server. After a return, they are in the list |
| 10 MB of text are pasted | It becomes a file with an id. The editor shows the first lines |

The second row looks small, but it is a security question. If the filled text were searched again, a customer's text could contain `{{secret_rules}}` and pull in another variable.

## Deep dive: versions {must|5}
**The problem.** Priya says: "Last Tuesday I had a perfect answer. How do I get it back?"

```text file="The four tables"
prompt    id, name, owner, team
version   id, prompt_id, number, content (never changes), author, note, created
run       id, version_id, exact_model, inputs, answer, tokens, time, cost, created
label     prompt_id, name ("production"), version_id, moved_by, moved_at
```
| Question of the user | How the data answers it |
|---|---|
| "What did I run on Tuesday?" | Runs of the user, by date. Each knows its version |
| "What is different between 12 and 14?" | Both texts are stored, so the page shows the lines that changed |
| "Who changed production?" | The history of the label |
| "Go back!" | Move the label from 15 to 14. One row, one second |

**Two people edit at the same time.** Priya and Arun both start from version 14. Priya saves: version 15. Arun saves: his request says "based on 14". The server sees that 15 exists. It does not overwrite, and it does not refuse. It saves version 16 with the note "based on 14", and shows both a comparison. For a tool of this size, this is enough. Editing together live, like in a shared document, is much more work, and few people ask for it.

@live The interviewer pushes on versions
I: Each run without saving makes a hidden version. Does that not fill the database?
Y: The same content gets the same id, because the id is made from the content. So 30 runs without a change are one version. Drafts without a name are deleted after 30 days, together with their runs, except the ones the user has marked.
I: The rules text is 50 pages long and is in every run.
Y: Then I store it once, as a file with its own id, and the run points to it. The run is still exact, because the file never changes. A new text is a new file.
I: Why not simply use Git?
Y: For teams of developers, an export to Git is good. But most users here are not developers, and they need "production" to change without a code release. The idea is the same as Git, though: content that never changes, and names that point to it.
N: Each answer is concrete. The comparison with Git shows that the candidate knows where the idea comes from.
@end

## Deep dive: why is the answer different today? {must|5}
**The problem.** The most frequent complaint about a playground. "Nothing changed, but the answer is worse." The page should answer this question, not the support team.

| Reason | How we know | What the page says |
|---|---|---|
| Chance | Same version, same model, same input, other answer | "This prompt gives the same result in 7 of 10 runs" |
| The model was changed | `exact_model` is different | "Updated on Monday: medium-2026-10 to medium-2026-11" |
| An input was changed | Other hash of the input | "The file rules.pdf is different since 12 December" |
| The settings | Stored with the version | "Temperature was 0.2, now 1.0" |
| The provider changed something without a name | Nothing in our data | A weekly test with 20 fixed prompts shows it, and the page says: "This model behaves differently since Tuesday" |

```json file="Two runs, and what the button 'Why different?' compares"
{
  "tuesday":  {"version": 14, "exact_model": "medium-2026-10", "inputs": "a41f", "temperature": 0.2},
  "today":    {"version": 14, "exact_model": "medium-2026-11", "inputs": "a41f", "temperature": 0.2},
  "different": ["exact_model"],
  "tip": "Run version 14 with medium-2026-10 to compare. It is available until 1 March"
}
```

### Run ten times
One answer says little. The button "run 10 times" shows how stable a prompt is. But how do you compare ten texts? Let the user choose a check:

```text file="Prompt: 'Which category? Answer with one word'"
Answers     refund, refund, refund, refund, return, refund, refund, Refund., refund, refund
Exact       refund 8 of 10                              looks unstable
Cleaned     refund 9 of 10 (small letters, no dot)      the format is the first problem, not the meaning
```
The user learns two things: the model sometimes adds a dot, and once in ten it chooses another category. The first is repaired with a fixed format. The second needs a better description of the two categories.

@live The interviewer pushes on temperature 0
I: I set the temperature to 0. Now it must be the same each time.
Y: Almost. The model always takes the most probable token. But the GPU adds numbers in another order, depending on who else is in the batch, and the last digits differ. If two tokens are almost equally probable, the winner can change. From there on, the text is different. So I promise "very similar" and not "the same".
I: Some providers have a seed.
Y: It helps with chance, not with the order of adding, and not with a new model version. I store it and pass it on. But the honest way to repeat a run is to show the stored answer, and not to calculate it again.
N: The candidate separates "show it again" from "calculate it again". The first is always possible.
@end

## Deep dive: sharing and safety {must|4}
| Risk | Example | What we do |
|---|---|---|
| Private data in a shared link | The input contains a real customer email | Share only the prompt by default. If runs are included, show them first |
| The owner pays for everybody | A link is posted in a forum, 50,000 runs | The reader's account pays. Without an account: read only |
| A dangerous page | An answer contains HTML with a script | Show text and safe formatting only, never run what a model writes |
| Free model for others | Someone uses a script to get free answers | Limits per account, a check at sign-up |
| Company rules | A prompt with secrets leaves the company | A team can switch off public links |

The third row is a real attack: a prompt asks the model to write a page that sends the reader's session to somebody. If our page shows this as HTML, the reader's account is stolen. If the user wants to *see* a web page that the model wrote, it runs on a different domain, in a closed frame.

### What a link really shows
```text file="Before the link is made, the page shows exactly this"
You share         refund-answer, version 14
Included          system text, user text, settings, model
Not included      your 31 runs, your input "email_priya.txt"
Found             1 email address in the system text: meera@kiran.example      [remove it] [keep it]
Who can open it   [only my team]   [everybody with the link]
Valid             30 days
```
The fourth line is a simple search for addresses, phone numbers and keys. It finds real secrets every day, because people write examples into the system text and forget them.

@live The interviewer pushes on sharing
I: The link shows version 14. I save version 15. What do my readers see?
Y: Still 14. A link that changes after I sent it is dangerous: somebody approved 14, and later it says something else. If I want to show the newest one, I can share the *prompt* and not the version. The page says which of the two it is.
I: Somebody shares a prompt that tells people how to do harm.
Y: Public prompts are content, like posts. So the same checks as in [case 14](#case-moderation) run when a link becomes public, and there is a button to report it. Private prompts are only checked when they run, by the rules of the model.
I: A reader copies my prompt and sells it.
Y: Technically I cannot stop that. A shared text can be copied. I would say this honestly in the window: "Everybody with the link can copy this prompt." If a customer wants to share the *use* but not the text, they should offer an own page or API with their prompt behind it.
N: Honest about what technology can do, and three different answers for three different problems.
@end

## Deep dive: 300 cases on 4 models {must|4}
**The problem.** A user has saved 300 inputs and wants to compare version 14 and 15 on four models. That is 300 × 2 × 4 = 2,400 calls from one click.

```text file="What this click means"
2,400 calls x (1,000 in + 300 out)           = 2.4 million + 0.7 million tokens. About $1 on our model
Alone, 10 at the same time, 11 seconds each  = 44 minutes
100 at the same time                         = 4.4 minutes
50 users click at 9:00                       = 120,000 calls. Interactive runs would wait
```
So this must not go the same way as a normal run.

@steps
1. **Show the price first.** "2,400 calls, about $1. Start?"
2. **Look for old results.** Version 14 was run yesterday on the same 300 cases with the same exact model. Those 1,200 answers are taken from the store. Half of the work is gone.
3. **Put the rest into a queue** with one row for each user, and lower priority than interactive runs.
4. **Respect the limits of each provider.** Each model has its own number of calls at the same time. If one says "too many", only this one slows down.
5. **Show results while they come.** After 30 cases, the user often sees that version 15 is broken, and presses stop. This saves 90% of the cost.
6. **At the end:** won, lost, same. The lost ones are on top, with both answers side by side.
@end

```text file="What the user sees after one minute"
version 15 against 14, model medium           60 of 300 ready
won 9     lost 2     same 49
lost:  case 17   "Can I get my money back in cash?"      v14: correct     v15: forgets the time limit
       case 41   (Hindi)                                 v14: Hindi       v15: answers in English
[stop]  [show all]
```
The order in point 6 is a design decision. A page with the score on top tells people *that* it is better. A page with the lost cases on top tells them *what to repair*.

@live The interviewer pushes on limits
I: One provider allows only 60 calls per minute, and three users test at the same time.
Y: The limit belongs to our account at this provider, so it is shared. The gateway has one counter for each provider, and the queue gives each user the same share: 20 per minute each. The page says "this model: about 15 minutes, others: 2". The user can bring an own key, then they have their own limit.
I: You store other people's keys?
Y: Yes, encrypted, and only the gateway can use them. They are never shown again after saving, not even to the owner. And they are never in a log. If I do not want this responsibility, I do not offer own keys.
N: Two honest consequences: the waiting time is visible, and own keys are a responsibility and not only a feature.
@end

## Deep dive: use in production {must|4}
```text file="How the customer's code uses it"
on start:            get "refund-answer / production" -> version 14, keep it in memory and on disk
every 60 seconds:    has the label moved? yes -> load version 15
playground is down:  continue with the last version
each answer:         log "refund-answer v14", so that quality can be connected to a version
```
**The model call does not go through the playground.** The code takes only the prompt from us and calls the model itself. If all calls went through us, we would be a new part that can fail in the product of each customer, and we would add time.

@live The interviewer pushes on releases
I: Somebody moves the label by mistake. All customers get a bad prompt.
Y: Three protections. Only some people may move "production". The page shows the difference and the results on the saved cases before the click. And a label can be moved for 5% first: the code gets both versions and chooses by user. If it goes wrong, the way back is one click and takes at most 60 seconds.
I: Version 15 has a new variable, `{{country}}`. The code does not send it.
Y: Then the prompt would contain an empty place. So a label may only move to a version with new variables if they have a default value. The page checks this. It is the same rule as for a public API: old callers must keep working.
N: The second question is a hidden trap, and it happens in real life. The candidate used a known rule from API design.
@end

### The label service in numbers
```text file="Small traffic, large responsibility"
20,000 customer servers x one question per minute       = 333 per second
Answer: "still version 14" (50 bytes) in 99.9% of them  = almost no data
Memory for all production prompts: 50,000 x 5 KB        = 250 MB, fits into every server
```
So this service is three small machines in each region, with everything in memory. It does not even need the database to answer. If the database is down, labels cannot be *moved*, but they can be *read*. This is the reason to separate it from the editor.

## Deep dive: never lose what somebody typed {must|3}
**The problem.** People work for an hour on a prompt. Then the browser crashes. If the text is gone, they never come back.

```text file="Three places for the same text"
Each key           -> memory of the page
After 0.5 s pause  -> storage of the browser, on the same computer
After 2 s pause    -> server, as a draft of this user
```

| Event | What saves the work |
|---|---|
| The tab crashes | The storage of the browser |
| The computer is lost | The draft on the server |
| No network for an hour | The storage of the browser, sent later |
| The same prompt is open in two tabs | See below |

**Two tabs.** In tab A, Priya changes the first line. In tab B, open since yesterday, she changes the last one. Both save drafts every two seconds, and each overwrites the other. Her change in A is gone, and she does not notice.

The solution is a number: each draft has a counter. Tab B sends "I change draft 41". The server is already at 57 and says no. Tab B shows: "This prompt was changed in another window. Show the difference?" Without the counter, the last one always wins, and "last" is only chance.

@live The interviewer pushes on saving
I: Why not save every key to the server? Then nothing is ever lost.
Y: 100,000 people, four keys per second while they type: at the peak maybe 20,000 writes per second, for texts that nobody reads. With a pause of two seconds, it is about 1,000. And the storage of the browser holds the last two seconds. So the result for the user is the same, for a twentieth of the work.
I: The draft and the saved versions: what is the difference for the user?
Y: Versions are steps that they chose, "save". The draft is only a net under them. When they come back, the page says: "You have unsaved changes from yesterday, 17:40. Continue or throw away?" A draft is never used by anybody else, never shared, and deleted after 30 days.
N: The same comfort for a twentieth of the cost, and a clear border between the net and the real thing.
@end

## Failures {must|2}
| What fails | How you notice | What happens | What we do |
|---|---|---|---|
| One model | Errors by model, on one page | One column shows an error | The others continue, "try again" for one |
| Connection of the browser | The stream has no reader any more | The stream stops | The server finishes the run. After a reload, the answer is there |
| Database | Writes fail | No saving | The draft stays in the browser, and it is sent later |
| Playground completely | Health check of the small label service, from outside | No new prompts | Products continue with their copy |

## One bad afternoon, minute by minute {must|3}
@story The wrong label
A bank uses the prompt "loan-questions" in its app, through the label "production". A new colleague wants to try something and moves the label by mistake. Invented for practice.
@end

| Time | What happens |
|---|---|
| 14:02:10 | Lena moves "production" from version 31 to 38. Version 38 is an experiment: "answer like a pirate" |
| 14:02:40 | Half of the bank's servers have asked for the label and loaded 38 |
| 14:05 | First customers send screenshots |
| 14:09 | The bank calls us: "Your model is broken" |
| 14:11 | Support sees in the history of the label: moved at 14:02 by Lena |
| 14:11:30 | Label back to 31 |
| 14:12:30 | All servers have 31 again |

Ten minutes with a pirate in a bank. What did we change after that?

@steps
1. **A question before the move.** The page shows the difference between 31 and 38, and the result on the saved cases: "38 loses 74 of 80. Move anyway?"
2. **Rights.** Only two people of a team can move "production". Everybody can move "test".
3. **First 5%.** The code gets both versions for ten minutes. If the customer's own numbers do not change, all get it.
4. **A message.** Each move of "production" sends a message to the team's channel. Someone would have seen the pirate at 14:02 and not at 14:09.
@end

**The lesson for the interview:** a text field that changes a live product is a *release tool*. It needs what a release tool needs: tests, rights, steps and a way back.

## How do you know that it is good? {extra|2}
| Number | Good sign |
|---|---|
| Time from the first run to a saved version | Falls |
| Share of prompts with at least 10 saved cases | Rises. These teams make fewer mistakes |
| Runs that end with an error of ours | Under 0.5% |
| Prompts that are used in production by label | The real goal of the product |
| Labels moved back within an hour | Shows bad releases. More than 5% means: the tests before the move are too weak |

### Rolling it out
Start with own teams for a month. Then open the comparison, which is the part that people love. Labels for production come last, with ten customers, because from this moment our mistakes stop other people's products.

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: playground v1"
 1.  The browser calls the model provider directly, with our key.
 2.  "Save" overwrites the text of the prompt.
 3.  The run stores the prompt id and the answer.
 4.  The model is stored as "medium".
 5.  A shared link shows the prompt with all its runs.
 6.  The answer is shown as HTML, so that tables look nice.
 7.  Products call our API for each answer, and we call the model.
 8.  All runs are kept forever in the main database.
```
@q Line 1: who can use this key?
Everybody who opens the developer tools of the browser. Keys stay on the server.
@end
@q Line 2: what can Priya never get back?
Her perfect version from Tuesday. Versions never change. "Save" makes a new one.
@end
@q Line 3: what is missing to repeat a run?
The version, the settings, the inputs and the exact model.
@end
@q Line 4: what changes in March, without anybody doing anything?
"Medium" points to a new model. Store the exact version and tell the user.
@end
@q Line 5: what do you share by accident?
The real customer data in the inputs. Share only the prompt, by default.
@end
@q Line 6: what can the text of a model do on our page?
Run a script and steal the reader's session. **This is a security hole.** Show safe formatting only.
@end
@q Line 7: what happens to all customers when we are down for an hour?
Their products stop. Give them the prompt, let them call the model, and let them keep a copy.
@end
@q Line 8: name two problems.
The table grows by 7 TB a year and slows everything, and private data stays forever. Use file storage and an end date.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Data | Prompt, version, run, label | Every answer can be explained | - |
| Versions | Never change, id from the content | Repeat, compare, go back | - |
| Compare | One request, several streams on one connection | Simple browser, keys stay safe | - |
| Production | Label and a copy at the customer | A release in seconds, no dependence | Customers want us to call the model: a separate, larger service |
| Editing together | New version, no live editing | Enough for most teams | Users ask for it |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Who uses it, what is out | "A prompt is like code" |
| 5 to 9 | 70 runs per second | "This is small, so quality is the subject" |
| 9 to 22 | Four tables, one comparison | "For every answer, I can show what made it" |
| 22 to 35 | "Yesterday it was better", sharing | "Who pays for the run?" |
| 35 to 45 | Labels in production, cases | "Our failure must not stop their product" |

## Follow-up questions {extra|3}
@q How do you add a new model provider?
One adapter in the gateway: it translates messages, settings, streams and errors into our format. A small table says what the model can do: images, tools, longest input. The page reads this table and hides settings that the model does not know.
@end
@q How do users try prompts with tools?
In the playground, a tool is a description plus a sample answer that the user types. So they can see if the model calls the right tool with the right arguments, without any real system. Real tools need the protections from the page [Tools and the agent loop](#agent-loop).
@end
@q How do you show the cost before the run?
Count the tokens of the filled prompt, and take the maximum for the answer. "At most $0.004." For 300 cases on 4 models, ask for a yes above a limit.
@end
@q The interviewer says: "Now for our 500 employees only." What do you remove?
Public links, the check at sign-up, and the limits per account become one limit per team. Versions, labels and stored runs stay. They are the product.
@end

@q How do you support long conversations and not only one question?
A version then holds a list of messages, and a run can start from any point: "continue from message 4 with another model". Store the messages as a tree, as in [case 3](#case-chat). So the user can compare two ways of the same conversation.
@end
@q Users want help with writing prompts.
A model can propose a better version from the lost cases: "in 5 of 7, the format is wrong, so I added an example". It is saved as a normal version with the author "assistant", and the user sees the difference. It must win on the cases before anybody uses it.
@end
@q How long do you keep runs?
Runs with a mark or in a test: until they are deleted. All others: 30 days, because they contain private inputs. A company can choose a shorter time. The small row with time, model and cost stays for the bill, without text.
@end
@q A model is removed by its provider next month. What do you do?
Find all labels in production that use it, and tell the owners now. Run their saved cases on the proposed new model and send the result with the message. That turns a threat into a task of ten minutes.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Form and model call | Prompt, version, run | Finds the real product: from idea to production |
| Comparison | Three calls | One request, partial failure | Explains why answers differ, and shows it |
| Sharing | A public link | Private data | Who pays, dangerous content, company rules |
| Production | Copy the text | Label | Works without us, rules for variables |

@keys Remember these five
- A prompt is like code: versions that never change, and names that point to them.
- Store the exact model, the inputs and the settings with each run.
- One failed model must not stop the comparison.
- Never run what a model wrote on your own page.
- The playground must not be able to stop a customer's product.
@end

@refs
1. OWASP, "Top 10 for Large Language Model Applications". A list of the most frequent security problems. "Improper output handling" is the one from row three of the sharing table: text of a model is used without a check. What it means for you: treat the output of a model like the input of an unknown user. [Site](https://genai.owasp.org/)
2. The way that streams continue after a lost connection is on the page [Streaming](#streaming).
@end
