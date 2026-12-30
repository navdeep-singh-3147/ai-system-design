group: Cases · Rank 5
title: Design a prompt playground
lead: A page where people write a prompt, try it on several models, compare, save versions and share. It looks like a simple form. The interesting parts are versions, streams and trust.
meta: 45-minute design round
---
## The question {must|1}
> "Design a playground where users can write prompts, run them on different models, compare the results, save them and share them."

**What it really tests.** This is a product question. The interviewer wants to see if you ask what users do, design clear data and a clean API, and handle details such as "what exactly did I run last Tuesday?". The model is only a service that you call.

**Read these first:** [Streaming](#streaming), [Context and memory](#agent-memory). The word *case* below means a test input, as on the page [Evaluation](#evaluation).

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
| Requirement | Target | What it decides |
|---|---|---|
| First word | Under 1 second | Streams, a short way to the models |
| Compare | Up to 4 models at once | One request, several runs |
| Repeat | Any run can be shown again exactly | Versions that never change, copies of inputs |
| Do not lose work | No typed text is lost when the browser closes | Draft saved every 2 seconds |
| Share | By link, with clear rights | One version, no private data by default |
| Production use | Our failure does not stop them | Label, copy in memory |
| Cost | A user cannot spend more than they want | Estimate before, limit per day |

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

## Deep dive: versions {must|5}
**The problem.** Priya says: "Last Tuesday I had a perfect answer. How do I get it back?"

```text file="The three tables"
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

## Deep dive: sharing and safety {must|4}
| Risk | Example | What we do |
|---|---|---|
| Private data in a shared link | The input contains a real customer email | Share only the prompt by default. If runs are included, show them first |
| The owner pays for everybody | A link is posted in a forum, 50,000 runs | The reader's account pays. Without an account: read only |
| A dangerous page | An answer contains HTML with a script | Show text and safe formatting only, never run what a model writes |
| Free model for others | Someone uses a script to get free answers | Limits per account, a check at sign-up |
| Company rules | A prompt with secrets leaves the company | A team can switch off public links |

The third row is a real attack: a prompt asks the model to write a page that sends the reader's session to somebody. If our page shows this as HTML, the reader's account is stolen. If the user wants to *see* a web page that the model wrote, it runs on a different domain, in a closed frame.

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

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| One model | One column shows an error | The others continue, "try again" for one |
| Connection of the browser | The stream stops | The server finishes the run. After a reload, the answer is there |
| Database | No saving | The draft stays in the browser, and it is sent later |
| Playground completely | No new prompts | Products continue with their copy |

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
