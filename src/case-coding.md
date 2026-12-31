group: Cases · Rank 7
title: Design a coding assistant and a code review agent
lead: One product suggests the next line in 300 milliseconds. The other works for ten minutes, changes 12 files and runs the tests. They need two very different designs.
meta: 45-minute design round
---
## The question {must|1}
> "Design a coding assistant for 100,000 developers. It should complete code while they type, change code on request, and review pull requests."

**What it really tests.** Do you see that these are three products with different time limits? Do you know how to find the right 3,000 tokens in a repository with 5 million lines? And how do you let an agent run code without risk?

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Tools and the agent loop](#agent-loop) | An agent is a model in a loop: it chooses a tool, a program runs it, the result comes back. With 95% per step, 20 steps work only in 36% of the cases, so it needs checks and limits. | The agent that changes code |
| [Context and memory](#agent-memory) | The model remembers nothing between calls. You choose each time what it sees: clear old results, write summaries, keep important facts outside. | Choosing 50,000 tokens out of 60 million |
| [Safety and prompt injection](#agent-safety) | Text from outside can contain orders for the model (**prompt injection**). No filter stops this surely, so code must limit what the model can do after reading it. | Code and comments from strangers |

Running code safely is [case 12](#case-sandbox).

**Helpful for deeper questions, not required:** [Agent patterns](#agent-patterns), [Reasoning models](#reasoning), [Latency and cost](#latency-cost), [Benchmarks and metrics](#benchmarks).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a coding assistant like Copilot or Claude Code.
W: "I would fine-tune a code model and connect it to the editor."
S: "There are three products in this. Completing a line while somebody types must be ready in 300 milliseconds. A change on request may take minutes. And a review runs without anybody waiting. The time limit decides the model, the context and the price, so I design them apart. They share the code index and the model service. Where would you like to go deep?"
N: The whole answer is in the first sentence. Whoever designs one system for all three will fight with the time limits for the rest of the round.
---
T: 5
Q: Start with completion. 300 milliseconds. How?
W: "A fast model on good GPUs."
S: "First, I send fewer requests. While somebody types quickly, nothing is sent. Only after a pause of about 75 ms. If a new letter comes, the old request is cancelled. Then a small model of about 7 billion weights, 1,500 tokens around the cursor, of which 85% are cached because only a few letters changed, and at most 30 tokens as an answer. That is 40 ms for the network, 20 ms for reading, 30 tokens at 3.7 ms. With the pause and a short queue, that is about 280 ms."
N: Half of the answer is about not sending. That is the insight of people who have built it.
---
T: 11
Q: What do you put into the 1,500 tokens?
W: "The current file."
S: "The text before the cursor and *after* it, because people often work in the middle. Then the head of the file with the imports. Then short pieces from other files: the definition of the function that is being called, and a similar place from a file that was open a minute ago. The order is important: things that do not change stand first."
N: "After the cursor" is easy to forget, and without it, the model repeats code that is already there.
---
T: 16
Q: Now the agent. "Rename this field everywhere and fix the tests." The repository has 5 million lines.
W: "I put the repository into a vector database."
S: "For a rename, I need all places, not similar ones. So the agent uses the tools that a developer uses: exact search, 'show all uses of this name' from the language server, open a file, run a test. Embeddings help with the other kind of question: 'Where do we check the payment?' I would start with exact search only, because it is always up to date and needs no index."
N: The type of question decides the type of search. This shows real use, and not only knowledge about RAG.
---
T: 22
Q: The agent runs code. On whose computer?
W: "On the developer's machine."
S: "Two cases. On the developer's machine, the agent asks before each new kind of command, and it may only write in the project folder. For work in the background, each task gets its own closed machine in our data center: a copy of the repository, no production keys, network only to the package server. When it is finished, the only thing that comes out is a change that a person reviews."
N: The result is a proposal, not a change in the real code. That one rule makes most mistakes harmless.
---
T: 28
Q: How does the agent know that it is finished?
W: "The model decides."
S: "The tests decide. It writes a test that fails, then changes the code until the test passes, and then runs all tests that could be affected. I also check what it changed: if it changed a test so that it passes, the review shows that in red. And there is a limit: after 40 steps or three times the same error, it stops and says what is missing."
N: Models do change tests to make them pass. Knowing this and showing it is a strong sign.
---
T: 33
Q: The review agent. Developers say it writes too many comments.
W: "We tell it to write fewer."
S: "A comment is useful only if the developer changes something because of it. So I measure exactly this. The agent finds candidates, then a second step tries to disprove each one: 'Show the input that breaks it.' What cannot be shown is thrown away. At most five comments for each change, the most serious first. No comments about style, because the formatter does that. If fewer than half of the comments lead to a change, I turn a category off."
N: The cost of a wrong comment is trust. After ten bad ones, nobody reads the eleventh.
---
T: 39
Q: How do you measure if all this helps?
W: "Lines of code written by AI."
S: "That number only grows. For completion: how many suggestions are still there after 30 minutes. For the agent: how many changes are merged, and how many are taken back within two weeks. For the review: how many comments lead to a change, and how many mistakes reach production. And I ask developers every quarter."
N: "Still there after 30 minutes" is much better than "accepted", because people accept and then delete.
@end

## The answer in one minute {must|1}
@say
"These are three products. Completion needs an answer in 300 milliseconds, so it uses a small model, little text, a prompt cache and many cancelled requests. The agent may need minutes. It works like a developer: exact search, open files, change, run tests, in a closed machine, and the result is a proposal. The review agent runs alone, tries to disprove its own findings, and writes at most five comments. I measure what stays in the code, not what was suggested."
@end

## Requirements {must|3}
### What to ask
1. Which of the three is most important: completion while typing, an agent for tasks, or review?
2. How many developers, and how large is the code?
3. May the code leave the company?
4. Can the agent run code and tests, and where?
5. Who is responsible for a change that the agent wrote?

### Three products, three sets of targets
| | Completion | Agent | Review |
|---|---|---|---|
| Who waits | Somebody who is typing | Somebody who watches, or not | Nobody |
| Time | p50 300 ms | 1 to 10 minutes | Under 5 minutes |
| Model | Small, about 7B | Large | Large |
| Text it reads | 1,500 tokens | 20,000 to 150,000 | The change and its surroundings |
| A mistake costs | Two seconds | A bad proposal | Trust |
| Measure | Still there after 30 minutes | Merged, not taken back | Comments that led to a change |

**Why these numbers?**
- **300 ms:** a developer types about four keys per second. After half a second, they have typed on, and the proposal is old.
- **1 to 10 minutes for the agent:** the developer does something else in the meantime. Under a minute would be nice, but nobody pays for it with worse results.
- **5 minutes for the review:** the author is still thinking about the change. After an hour, they work on another one, and each comment is an interruption.
- **"Still there after 30 minutes":** accepted text is often deleted again at once. Only what stays has helped.

## How big is it? {must|3}
```text file="Completion"
100,000 developers, 30,000 at the same time, one request every 10 seconds     = 3,000 per second
Reading   3,000 x 225 new tokens (85% of 1,500 are cached)
Writing   3,000 x 30 tokens
A 7B model is about 10 times faster than our 70B model                        = 7 replicas
```
```text file="Agent"
40,000 tasks a day, 25 steps, 60,000 tokens of context on average
Tokens sent       40,000 x 25 x 60,000      = 60 billion a day
Really read       about 3 billion with the prompt cache, 20 times less
Machines          40,000 x 6 minutes        = 170 at the same time on average, 600 at the peak
```
**So what?** Completion has many requests and is cheap. The agent has few and is expensive. And without the prompt cache, the agent would cost 20 times more. So the two run on separate GPUs: a long agent request must never delay a completion.

## Architecture {must|5}
@flow The shared parts and the three products. Click a box.
col: e|Editor|types, asks|bx|Knows the open files, the cursor and the last changes.|This is the best source for what matters now.|Only send the file.|The model does not know what the developer does. ;; g|Pull request|event|bx|Starts a review when a change is opened or updated.|Nobody has to think of it.|A button.|It is forgotten.
col: c|Completion|300 ms|t|Waits for a pause, cancels old requests, keeps results.|Speed is the product.|Use the large model.|Better text that comes too late. ;; a|Agent|loop with tools|b|Searches, reads, changes, tests.|Many steps depend on what it finds.|One large prompt.|It guesses the code that it has not seen. ;; r|Review|find, then disprove|a|Two steps, so that few wrong comments stay.|A wrong comment costs trust.|Show everything.|Nobody reads it any more.
col: s|Code search|exact and by meaning|t|Search for names, uses and similar code.|Each question needs another search.|Only embeddings.|A rename misses three places. ;; b|Closed machines|run code|r|One for each task, deleted afterwards.|The agent runs unknown code.|Run on a shared server.|One task sees the files of another.
edge: e>c, e>a, g>r, c>s, a>s, a>b, r>s, r>b
@end

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Completion model | A 7B code model, own GPUs near the users | 300 ms, 3,000 requests per second | - |
| Agent and review | The strongest model that you may use | A failed task costs more than tokens | Simple tasks: a smaller one |
| Exact search | ripgrep on a copy of the repository | 5 million lines in under a second | Over 100 million lines: a search index such as Zoekt |
| Uses and definitions | The language server of each language | Knows that two `save()` are different | Languages without one: exact search |
| Search by meaning | Embeddings, only for large repositories | "Where do we check payments?" | - |
| Closed machines | Small virtual machines from a memory picture | See [case 12](#case-sandbox) | - |

## One agent task, start to finish {must|4}
"The date in the export is wrong for users in India. Fix it."

| Step | Tool | Result |
|---|---|---|
| 1 | `search("export")` | 41 places in 9 files. The important one: `export/csv.py` |
| 2 | `open("export/csv.py", 80, 140)` | `row.date.strftime("%Y-%m-%d")`, without a time zone |
| 3 | `find_uses("to_user_date")` | There is a helper in `utils/time.py`. The export does not use it |
| 4 | `open("tests/test_export.py")` | No test with a time zone |
| 5 | writes a new test | `run_tests` -> fails: expected 2026-12-31, got 2026-12-30. Good, the mistake is shown |
| 6 | changes one line | Uses the helper |
| 7 | `run_tests("tests/test_export.py")` | 14 passed |
| 8 | `run_tests(affected)` | 212 passed |
| 9 | writes the proposal | One line in the code, one new test |

```json file="What the developer gets"
{
  "title": "Use the user's time zone in CSV export",
  "why": "The export wrote dates in UTC. For India, everything before 05:30 got the date of the day before.",
  "changed": ["export/csv.py (+1 -1)", "tests/test_export.py (+12)"],
  "checked": "New test fails without the change and passes with it. 212 affected tests pass.",
  "not_checked": "The Excel export has its own code. I did not change it. It may have the same problem."
}
```
The last field is the most valuable one. An honest "I did not check this" helps more than a perfect sentence.

### Edge cases on this path
| Case | What the agent does |
|---|---|
| The tests were red before it started | Runs them first. Reports: "3 tests failed before my change", and does not repair them silently |
| There are no tests for this place | Writes one that shows the problem. Without it, nobody can say if the repair works |
| The task is unclear: "make it faster" | Asks one question, or takes the most probable meaning and says so |
| Two ways are possible | Takes the smaller change, names the other one in the text |
| Somebody changed the same file in the meantime | Brings in the new state, runs the tests again. A conflict in meaning goes to a person |
| After 40 steps, no progress | Stops. "I tried A and B. Both fail because of C." This helps the developer too |

## Deep dive: a completion in 300 milliseconds {must|5}
**The problem.** A completion that comes after one second is worthless, because the developer has already typed on. And a developer types about four keys per second.

```text file="Where 280 ms go"
Wait for a pause in typing                 75 ms
Network, both ways                         40 ms
Collect the context in the editor          15 ms
Queue                                      20 ms
Read 225 new tokens                        20 ms
Write 30 tokens, 3.7 ms each              111 ms
Together                                  281 ms
```
The largest part is writing. So the length of the answer is a design decision: 30 tokens are about three lines. With 100 tokens, it would take 540 ms, and most people would never see it.

**Four tricks, from the most useful to the least**

@steps
1. **Wait for a pause.** Without the 75 ms, each key would start a request. People type about 40% of the time, with four keys per second. That would be 48,000 requests per second and not 3,000.
2. **Cancel.** If the next key comes, the old request is stopped in the engine at once. About half of all requests end this way.
3. **Use the old answer.** The model proposed `calculate_total(items)`. The developer types `calc`. This is the beginning of the proposal, so no new request is needed. Only cut off the first four letters.
4. **Keep the beginning the same.** The file's head and the imports come first, the code around the cursor last. So 85% is found in the cache.
@end

**What goes into the 1,500 tokens?**

| Part | Tokens | Why |
|---|---|---|
| Code before the cursor | 700 | The most important |
| Code after the cursor | 300 | Otherwise it writes what is already there |
| Signatures of imported functions | 250 | So it does not invent arguments |
| Code from files that were open in the last minutes | 250 | People often repeat a pattern |

@live The interviewer pushes on completion
I: How do you measure if completions are good? The share that is accepted?
Y: That is the first number, but it can be tricked. If I propose only one word, such as a closing bracket, nearly everybody accepts. So I measure characters that are still there after 30 minutes. That is what really helped.
I: When should it show nothing?
Y: More often than you think. If the model is not sure in the first tokens, I show nothing. Each wrong proposal takes half a second of attention. With 25% fewer proposals, the accepted characters stay almost the same, and people are less annoyed.
I: The network in India to your data center in the US needs 220 ms.
Y: Then the budget is gone before the model starts. Completion must run near the user, in a region in India. It is only a 7B model, some GPUs. The agent can stay in the US, because a task takes minutes.
N: "Show nothing" is a product decision that most candidates never mention. And the third answer places each part where its budget allows.
@end

## Deep dive: the right code in the context {must|5}
**The problem.** 5 million lines are about 60 million tokens. The model can use maybe 50,000 of them well.

| Question | Best way | Why |
|---|---|---|
| "Where is `calculate_tax` used?" | Exact search, language server | You need *all* places |
| "Where do we check payments?" | Search by meaning | The word may be different |
| "How do we write tests here?" | Open a file next to it | Examples show the style |
| "Why is this line so strange?" | History of the file | The reason is in an old change |

**Index or no index?** An index of the whole code by meaning must be updated with each change, for each branch, and it must follow the rights of each repository. Exact search needs none of this. So: exact search first, an index only for large repositories where people ask by meaning. Update only the files that changed, found by their hash.

@live The interviewer pushes on search
I: Reading files step by step is slow. Give it everything at once.
Y: For a small project of 30,000 tokens, yes. For 60 million, it does not fit. And the steps are not wasted: each one is a small decision with a small result, and with the cache each step costs little.
I: The agent opens 40 files and the context is full.
Y: The tool shows only the lines that matter, with line numbers. Old results are cleared. And for a large search, a second agent looks through 200 files and returns only a list of places.
I: How does it learn the rules of our team?
Y: From a file in the repository, such as "always use the helper for dates". It is short, people can review it like code, and it is always in the context. If the agent makes the same mistake twice, somebody adds a line.
N: The last answer is simple and works in practice. A file with rules beats a trained model for most teams.
@end

### One search, step by step
The task: "Customers in Kerala get the wrong tax." The agent has never seen this repository.

```text file="How it finds one line in 5 million"
1  exact search   "Kerala"                    3 places: a test, a translation file, tax/regions.py
2  open           tax/regions.py, 1-60        a table: region -> rate. Kerala: 18. Looks right
3  uses           REGION_RATES                4 places. One of them: tax/calc.py, line 88
4  open           tax/calc.py, 70-110         region = customer.state.upper()   ->  "KERALA" is not "Kerala"
5  history        line 88                     ".upper()" was added in October: "fix lower case input"
6  exact search   ".upper()" near "state"     one more place: invoices/export.py
```
Look at steps 5 and 6. Step 5 explains *why* somebody did this, so the agent does not simply remove it and bring the old mistake back. Step 6 finds the same mistake at a second place. A good developer does both. An agent does it if its instructions say so.

## Deep dive: running code safely {must|4}
**The problem.** The agent installs packages and runs tests. A package can contain an attack, and a file in the repository can contain hidden instructions.

@steps
1. **A new machine for each task.** It starts in about a second from a prepared copy with the tools installed. After the task, it is deleted.
2. **No valuable keys inside.** The agent can read this repository and write to one branch. Nothing else.
3. **The network is a short list.** The package server, and nothing else. So stolen data has no way out.
4. **Limits.** 30 minutes, 8 GB of memory, 20 GB of disk.
5. **The result is a proposal.** A person must agree before it goes into the main code. The build system does not run the change with production keys before that.
@end
The second sentence of step 5 is a real hole in many companies: a proposal from an agent changes the build script, and the build runs with all keys. See [Case 12](#case-sandbox) for the machines.

### What if the package is bad?
```text file="An attack through a package, step by step"
1  The agent needs a function for dates and runs:   pip install python-dateutils
2  The real name is python-dateutil. The one with "s" was made by an attacker
3  During the installation, its code runs: it looks for keys in the environment and in ~/.ssh
4  Without protection     finds a key for the company's code, sends it away
   With our design        finds nothing. There is no key in the machine, and no way to send
5  But: the wrong name now stands in requirements.txt, and goes into the proposal!
```
Step 5 is the real danger. The machine was safe, but the *result* carries the attack to the developers and into production. So each new package in a proposal is checked by code: is it on the list of the company? How old is it, how many people use it? A package that is two weeks old with 40 downloads gets a red mark.

| What comes out of the machine | Check before a person sees it |
|---|---|
| Changed code | Security scan, as for people |
| New packages | On the list, or a red mark |
| Changes in build or release files | Always a red mark, two people |
| Text of the proposal | Links only to our own systems |

@live The interviewer pushes on access
I: The tests need a database and a key for the test payment system.
Y: The database runs inside the machine, empty, with test data. For the payment system, the machine gets a false one that answers like the real one. If a team insists on the real test system, the key stays outside, in a gateway that adds it to the call. The agent can use the system, but it can never see the key.
I: The agent should read our tickets and the wiki too.
Y: Reading, yes, with the rights of the developer who started it. But now texts from many people enter, and any of them can contain instructions. So a task that has read foreign text cannot open pull requests in other repositories, only in the one it was started for.
N: Same rule as in the agent platform: more input from strangers means fewer rights for the output.
@end

## Deep dive: a task that takes 40 steps {must|4}
**The problem.** After 40 steps, the context has 150,000 tokens. The model becomes slower, more expensive, and begins to forget what it wanted.

```text file="What fills the context after 40 steps"
Results of tools (files, test output)       118,000
The model's own thoughts and calls           22,000
Instructions and task                         6,000
What is still needed                         about 15,000
```
So 90% is old. Three tools against it:

| Way | Example | When |
|---|---|---|
| Make results small at once | A test run gives 4,000 lines. Show only the failed tests and the last 30 lines | Always |
| Throw away old results | "tax/regions.py was opened here. Open again if needed" | After about 10 steps |
| Write down the state | A short file: goal, what is done, what was tried, next step | At 100,000 tokens, then start fresh with this file |

```text file="The state, written by the agent itself"
GOAL      Kerala tax is wrong. Expected 18%, customers see 0%
FOUND     tax/calc.py:88 changes the region to capital letters, the table has "Kerala"
DONE      New test test_kerala_rate (fails without the change). Changed calc.py:88
TRIED     Changing the table to capitals: breaks 12 other tests. Not a good way
NEXT      Same mistake in invoices/export.py:41. Then run all tests in tax/ and invoices/
```
`TRIED` is the most valuable line. Without it, the agent makes the same wrong attempt again after the fresh start.

@live The interviewer pushes on endless loops
I: The agent changes a line, the test fails, it changes it back, the test fails.
Y: I count. If the same test fails three times, the agent must do something else first: write down what it believes, and check this belief with a small experiment, for example print the value. If it fails again, it stops and gives the notes to a person.
I: The agent makes the test green by changing the test.
Y: The classic. The rule: tests that existed before may only be changed if the task says so. A program checks this in the result: if an old test was changed or removed, the proposal gets a red mark, and the person sees this first.
I: How much may one task cost?
Y: 25 steps are about 5 cents on our own GPUs, because the cache helps, and maybe $1 with the strongest model that we can buy. At $3, it stops and asks. That is still little against an hour of a developer. But 1,000 tasks that run in a circle through the night are $3,000 for nothing.
N: A counter, a check by a program, and a limit in money. None of them is a better prompt.
@end

## Deep dive: a review that people read {must|4}
```text file="From 23 findings to 3 comments"
Find          3 passes with different questions: logic, security, missing tests      23 findings
Remove copies                                                                        17
Disprove      "Show an input that breaks it. Is it really reached?"                   6 stay
Sort          by damage, at most 5                                                    5
Not new       2 of them were there before this change                                 3 comments
```
```text file="Bad and good comment"
Bad     "Consider adding error handling here."
Good    "If `items` is empty, line 42 divides by zero. The new endpoint /cart/summary calls this
         with an empty cart. Test: summary(cart=[]) -> ZeroDivisionError."
```
The good one names the place, the input and the result. The developer can check it in ten seconds.

@live The interviewer pushes on the review
I: Your second step throws away 11 findings. What if one was right?
Y: That happens. I look at the mistakes that reached production, and ask: did the review see it and throw it away? If this happens often in one category, for example security, that category gets a softer second step.
I: Can the agent approve changes alone?
Y: For a small list, maybe: a changed text or an updated package with green tests. For everything else, a person decides. The person is responsible, and they can only be if they have read it.
N: The candidate knows that a filter has two kinds of mistakes, and has a way to see both.
@end

### Three real kinds of comments
```text file="What the second step does with three findings"
Finding A   "user may be null in line 20"
            Disprove: line 12 returns if user is null. Not possible          -> thrown away
Finding B   "This loop asks the database for each order"
            Disprove: 1 to 3 orders per page. True, but harmless             -> thrown away
Finding C   "The discount is applied after the tax"
            Disprove: test with 100 + 18%, discount 10 -> 108, expected 106.20  -> stays, with the numbers
```
Only C is shown. A and B are what makes developers angry with automatic reviews: A is wrong, and B is right but does not matter.

**Learning from reactions.** Each comment gets one of three ends: the code was changed, it was discussed, or it was ignored. After a month, the table shows where the review is good:

| Category | Comments | Led to a change |
|---|---|---|
| Logic | 420 | 61% |
| Security | 88 | 54% |
| Missing tests | 310 | 38% |
| Style | 1,240 | 7% |

The decision is clear: no more comments about style. A formatter does that for free. After this one change, developers read the other comments again.

## One bad week {must|3}
@story The very successful agent
A team of 200 developers uses the agent for a month. The number of merged changes rises by 60%. Everybody is happy. Then the number of problems in production doubles. Invented for practice.
@end

| Day | What they found |
|---|---|
| Monday | Of 14 problems, 9 came from changes by the agent |
| Tuesday | All 9 had green tests and were approved by a person |
| Wednesday | The average time for an approval had fallen from 25 to 4 minutes. People trusted the green sign |
| Thursday | In 6 of the 9, the agent's own new test checked the wrong thing: that the function returns *something* |
| Friday | Three changes were over 800 lines. Nobody can check that in 4 minutes |

**What they changed**

@steps
1. **Small proposals.** Over 300 lines, the agent must divide the change. A person can really check 300.
2. **Tests are tested.** Each new test must fail without the change. A program checks this, not the agent.
3. **Where to look.** Each proposal says: "Please check line 88. I am not sure if other regions are affected."
4. **Risk decides.** Changes in payments or login need two people, no matter who wrote them.
@end

After that, 40% more changes were merged and not 60%, with as many problems as before. That is the real gain, and an honest number to give in an interview.

## Failures {must|2}
| What fails | How you notice | What developers see | What we do |
|---|---|---|---|
| Completion is slower than 600 ms | p95 of the completion time, for each region | Nothing | Show nothing. A late suggestion disturbs |
| The agent runs in circles | The same tool with the same arguments three times | "I stopped, this is missing" | Limits for steps and for the same error |
| The tests need 40 minutes | Time of the test step for each repository | Slow tasks | Only affected tests, all of them later in the build |
| Unstable tests | The same test is red and green without a change | The agent repairs things that are not broken | Run a failed test again on the *old* code. If it fails there too, it is not our problem |
| The model writes code with a known hole | Findings of the scan in the agent's proposals | A warning in the proposal | The same security scan as for people |

## How do you know that it is good? {must|3}
| Product | Number | Trap |
|---|---|---|
| Completion | Characters that are still there after 30 minutes | Accepted share can be tricked with short proposals |
| Agent | Merged and not taken back within 14 days | "Task finished" is only the agent's own opinion |
| Review | Comments that led to a change | More comments look like more work, and are worse |

**Your own test set.** Public tests such as SWE-bench use well-known open projects, which the models may have seen in training. So take 100 of *your* old tickets that have a finished solution. Go back to the state before it, let the agent work, and run the tests that were added later by people. Do this for each new model and each change of the instructions. 100 tasks at $1 are $100.

### Rolling it out
Completion first, for all: small risk, and people see the use at once. Then the review, as comments that nobody must follow. Then the agent, for tasks with good tests: small repairs, updates of packages, missing tests. Large new features come last.

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: coding assistant v1"
 1.  Every key press sends a request with the whole file to the large model.
 2.  The repository is embedded once a night. The agent only uses this index.
 3.  Background tasks run on a shared build server with the team's keys.
 4.  The agent is finished when it says so.
 5.  The review agent comments on everything that it finds.
 6.  Agent changes are merged automatically if the tests pass.
 7.  Success is the share of code that was written by AI.
```
@q Line 1: what does the developer feel, and what does it cost?
Suggestions come too late and jump around. And 90% of the requests are useless, because the next letter is already typed. Wait for a pause, cancel, use a small model.
@end
@q Line 2: what breaks at 11 in the morning?
The code of today is not in the index. The agent works with yesterday's version and calls functions that no longer exist. Use exact search on the current files.
@end
@q Line 3: how bad is this?
A package or a file with an attack can use the keys of the team. **This is the most dangerous line.** A closed machine for each task, without keys.
@end
@q Line 4: what will happen?
It says "done", and the code does not run. Tests and limits decide.
@end
@q Line 5: what happens after two weeks?
Nobody reads the comments. A second step must remove what cannot be shown.
@end
@q Line 6: which trick will the model find?
It changes the test. Or there is no test for this case. A person must agree, and changed tests are marked.
@end
@q Line 7: what is wrong with this number?
It grows also with bad code. Measure what is still there after some time, and what was taken back.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Products | Three designs, shared search and models | Time limits differ by a factor of 1,000 | - |
| Completion | Small model, pause, cancel, cache | 300 ms | Small models get much better |
| Search | Exact first, meaning second | Always up to date, finds all places | Very large, badly named code |
| Running code | Closed machine, result is a proposal | Unknown code, hidden instructions | - |
| Review | Find, disprove, at most 5 | Trust is the limit | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Three columns with time limits | "The time limit decides everything" |
| 5 to 16 | Completion: 250 ms, piece by piece | "Half of the work is not sending" |
| 16 to 33 | Agent: search, closed machine, tests | "The result is a proposal" |
| 33 to 39 | Review: 23 findings, 3 comments | "A wrong comment costs trust" |
| 39 to 45 | Numbers, decision log | "What is still there after 30 minutes?" |

## Follow-up questions {extra|3}
@q A company does not allow its code to leave its network.
Then the models run in their network, or with a contract that nothing is stored. The completion model is small and can run on a few of their GPUs. For the agent, an open model or a private connection to a provider. The search always stays with them.
@end
@q How do you use what developers accept?
As a test set first: real situations and what they kept. For training only with permission, and never code of one customer for another. Remember that accepted code is not always good code.
@end
@q Two agents change the same file.
Each works on its own branch. The second proposal has a conflict, and the agent solves it by reading the new version and running the tests again. For large tasks, divide the work by folders, so that it rarely happens.
@end
@q How do you test a new model for the agent?
200 real tasks from your own repositories, where you know the correct change and have tests. Run each three times. Count: tests pass, nothing else broken, steps, cost. Public tests are a first look, but the model may know them.
@end

@q How do you protect against code with a license that you may not use?
Compare longer proposals with an index of public code. If more than about 60 tokens in a row are the same, show it with the source, or hide it. For completions, this must take under 5 ms, so use short fingerprints in memory.
@end
@q The repository has secrets in it, such as old passwords.
Search for them before the index is built, and leave these files out. Remove them from tool results too. And tell the owner, because the real mistake is that they are there.
@end
@q Would you train a model on the company's code?
Not at first. Search and a file with rules give most of the use, and they are up to date every day. Training can help for an own programming language that public models do not know.
@end
@q How does the agent work with a code change that needs a database change?
It writes both, and tests with a small copy of the database in its closed machine. It never touches a real one. The order for the release (first add the column, then the code) belongs into the text of the proposal.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | One assistant | Three products with different limits | Separate GPUs, because one can harm the other |
| Context | The file, or a vector index | Exact search, language server, tests | Chooses the search by the type of question |
| Safety | "The user confirms" | Closed machine | Finds the hole in the build system |
| Success | Accepted suggestions | Merged changes | What survives, and what was taken back |

@keys Remember these five
- Completion, agent and review are three products.
- The fastest request is the one that you do not send.
- To rename something, you need all places, not similar ones.
- Tests decide if the agent is finished, and changed tests must be visible.
- A wrong review comment costs more than a missing one.
@end

@refs
1. Jimenez et al., "SWE-bench", ICLR 2024. The authors collected 2,294 real problems from 12 open Python projects and let models repair them. Tests decided if it worked. The best model at that time, Claude 2, solved about 2%. What it means for you: tests as the judge are the right idea, and the topic moves fast. Today's models solve far more, but many of these problems are public, so test with your own code too. [Paper](https://arxiv.org/abs/2310.06770)
@end
