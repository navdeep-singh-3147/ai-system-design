group: Cases · Rank 7
title: Design a coding assistant and a code review agent
lead: One product suggests the next line in 300 milliseconds. The other works for ten minutes, changes 12 files and runs the tests. They need two very different designs.
meta: 45-minute design round
---
## The question {must|1}
> "Design a coding assistant for 100,000 developers. It should complete code while they type, change code on request, and review pull requests."

**What it really tests.** Do you see that these are three products with different time limits? Do you know how to find the right 3,000 tokens in a repository with 5 million lines? And how do you let an agent run code without risk?

**Read these first:** [Tools and the agent loop](#agent-loop), [Context and memory](#agent-memory), [Safety and prompt injection](#agent-safety).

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
S: "First, I send fewer requests. While somebody types quickly, nothing is sent. Only after a pause of about 75 ms. If a new letter comes, the old request is cancelled. Then a small model of about 7 billion weights, 1,500 tokens around the cursor, of which 85% are cached because only a few letters changed, and at most 30 tokens as an answer. That is 40 ms for the network, 20 ms for reading, 30 tokens at 5 ms, together about 250 ms with a short queue."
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
| | Completion | Agent | Review |
|---|---|---|---|
| Who waits | Somebody who is typing | Somebody who watches, or not | Nobody |
| Time | p50 300 ms | 1 to 10 minutes | Under 5 minutes |
| Model | Small, about 7B | Large | Large |
| Text it reads | 1,500 tokens | 20,000 to 150,000 | The change and its surroundings |
| A mistake costs | Two seconds | A bad proposal | Trust |
| Measure | Still there after 30 minutes | Merged, not taken back | Comments that led to a change |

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

## Failures {must|2}
| What fails | What developers see | What we do |
|---|---|---|
| Completion is slower than 600 ms | Nothing | Show nothing. A late suggestion disturbs |
| The agent runs in circles | "I stopped, this is missing" | Limits for steps and for the same error |
| The tests need 40 minutes | Slow tasks | Only affected tests, all of them later in the build |
| Unstable tests | The agent repairs things that are not broken | Run a failed test again on the *old* code. If it fails there too, it is not our problem |
| The model writes code with a known hole | A warning in the proposal | The same security scan as for people |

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
