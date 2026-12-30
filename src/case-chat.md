group: Cases · Rank 3
title: Design a ChatGPT-style assistant
lead: 50 million people a day talk to one assistant. It answers word by word, remembers the conversation, and must keep working when a model, a server or a phone connection fails.
meta: 45-minute design round
---
## The question {must|1}
> "Design ChatGPT. People write messages, get streamed answers, and can come back to old conversations."

**What it really tests.** Can you separate the *product* (conversations, history, stop, continue) from the *model service* behind it? Do you know which part is really expensive? And do you think about the long conversation, which gets slower and more expensive with each message?

**Read these first:** [Streaming](#streaming), [Prompt caching](#prompt-caching), [Context and memory](#agent-memory). The GPUs behind it are [Case 1](#case-inference).

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design ChatGPT.
W: "I need a chat window, an API, a database and a GPU cluster."
S: "It has two halves: the product around the conversation, and the service that runs the model. I would spend most time on the first, and treat the model service as a component with known limits, unless you want the opposite. In scope: send, stream, stop, history, several devices. Out of scope: images, tools, payment. Fine?"
N: The question is huge. Cutting it in the first minute is the most important step.
---
T: 4
Q: How large is it?
W: "Millions of users, so we need sharding everywhere."
S: "50 million people a day with 8 messages are 400 million messages, 4,600 per second on average, about 11,600 at the peak. A message with its answer is about 3 KB, so 1.2 TB a day. That is a normal size for a database. The GPUs are the real cost: with 750 new tokens to read and 350 to write, I need about 1,770 replicas, 7,000 GPUs. So every percent of cached text matters more than any database choice."
N: One comparison shows where the money is. Now a discussion about SQL or NoSQL takes one minute and not ten.
---
T: 9
Q: A user sends a message. What happens?
W: "The message goes to the model, and the answer comes back."
S: "First I store the message, before anything else, so it is never lost. The app created an id for it, so a second try does not store it twice. Then I build the context: instructions, a summary of the old part, the last messages. The request goes to a replica that already knows this conversation. Tokens go into a buffer, and from there to all devices of the user. At the end, I store the complete answer."
N: "Store first" and "an id from the app" are two small sentences that prevent two common failures.
---
T: 15
Q: The conversation has 300 messages. What do you send to the model?
W: "The last 20 messages."
S: "Then it forgets that the user is allergic to nuts, from message 5. I keep three parts: a summary of the old messages, the user's important facts, and the last messages as they are. The summary is made rarely, for example at 30,000 tokens, because each change of the beginning destroys the prompt cache. The full history stays in the database, and the user always sees all of it."
N: What the user sees and what the model sees are two different things. Many candidates mix them up.
---
T: 20
Q: The user starts on the phone, and opens the laptop while the answer is still being written.
W: "The laptop reloads the page."
S: "The answer is not connected to the phone. It is written into a buffer with numbers. The laptop asks for the conversation, sees that an answer is running, and reads the buffer from the start. Both devices see the same text. If the user presses stop on the laptop, it stops for both."
N: This works for free if the answer belongs to the conversation and not to a connection.
---
T: 25
Q: The user presses "try again" and then edits an old message. How do you store that?
W: "I overwrite the old message."
S: "Then the user cannot go back. I store a tree: each message knows its parent. A second answer is a second child of the same question. An edited message starts a new branch. The conversation remembers which branch is open. The model only gets the path from the root to the open message."
N: The tree solves three features with one idea. Without it, each one becomes a special case.
---
T: 31
Q: The large model is overloaded. What do users see?
W: "An error message."
S: "In this order: free users wait a little longer and get shorter answers. Then easy questions go to the smaller model, and I say so in the window. Then new free conversations are refused with a clear text, but running ones continue. Paying users notice nothing until the last step. All of this is decided before, not in the night."
N: "And I say so in the window" is honest. Users notice a weaker model anyway.
---
T: 36
Q: How do you know that a new model version is better?
W: "We run benchmarks."
S: "Benchmarks first, then 1% of the users for a week. I look at how often people ask the same again, press 'try again', stop the answer, or come back the next day. A conversation stays on one version until its end, because people notice a change of character. And one group of users always stays on the old version, so I can compare."
N: "Come back the next day" is the number that the company really cares about.
---
T: 41
Q: A user deletes a conversation. When is it gone?
W: "I delete the row."
S: "It disappears from the window at once. Then a job removes it from the database, the search index, the summaries, the memory facts that came from it, and the caches. Backups expire after 30 days. If it was used for training, that is a separate promise, and it must be clear in the settings."
N: The list of copies shows experience. The word "backup" comes up in every real review.
@end

## The answer in one minute {must|1}
@say
"The product and the model service are two parts. A message is stored first, with an id from the app. The context is built from a summary, a few facts and the last messages, always in the same order, so that the prompt cache works. The answer goes into a buffer with numbered tokens, so any device can read it and continue after a break. Conversations are stored as a tree, because people try again and edit. The database is small. The 7,000 GPUs are the cost, so cached text and the choice of model decide the bill."
@end

## Requirements {must|3}
| Requirement | Target | What it decides |
|---|---|---|
| Users | 50 million a day, 11,600 messages per second at the peak | GPUs, not databases |
| First word | p95 under 1 second | Router, cache, short queue |
| A sent message is never lost | Always | Store before anything else |
| Continue after a lost connection | Within 5 minutes, without missing text | A buffer with numbers |
| History | Opens in 200 ms | Conversations of one user are stored together |
| Overload | Clear steps, paying users last | Decided before |

## How big is it? {must|3}
```text file="Traffic and storage"
400 million messages a day        = 4,600 per second, 11,600 at the peak
Open answers                      = 11,600 x 350 tokens x 37 ms   = 150,000 at the same time
Storage                           = 400 million x 3 KB            = 1.2 TB a day, 440 TB a year
```
```text file="The model"
A conversation has 3,000 tokens on average. 75% are found in the cache
Reading     11,600 x 750 = 8.7 million tokens per second          = 385 replicas
Writing     11,600 x 350 = 4.1 million tokens per second          = 851 replicas
At 70% use                                                        = 1,766 replicas, 7,060 GPUs
Without the cache, reading alone needs 1,540 replicas             = 3,416 replicas, 13,700 GPUs
```
**So what?** The prompt cache saves about half of all GPUs. Every design decision must protect it: the order of the context, rare summaries, and a router that sends a conversation back to the same place.

## Architecture {must|5}
@flow The way of a message. Click a box for the reason, the alternative and the trap.
col: a|App|creates the id|bx|Shows the text, remembers the last token number.|A second try must not create a second message.|The server creates the id.|Then the app cannot know if the first try worked.
col: c|Chat service|stores, builds context|b|Stores the message, collects summary, facts and last messages.|It knows the conversation. The model does not.|The app sends the whole history.|Slow on phones, and the user can change it.
col: r|Model router|which model, which place|a|Chooses the model size and the replica that knows this conversation.|Saves half of the GPUs.|Any free replica.|The cache is almost never hit.
col: m|Model service|Case 1|r|Writes the tokens.|One service for all products.|Own GPUs for the chat.|Two half-empty clusters.
col: b|Buffer|numbered tokens|t|Keeps each running answer for some minutes.|Any device can read it.|Send directly to the app.|A lost connection loses the answer.
edge: a>c, c>r, r>m, m>b, b>a_:stream
@end

@flow What is stored where. Click a box.
col: d|Conversations|database by user|b|Messages as a tree. Divided by user id, so all conversations of one person are in one place.|People only read their own history.|Divide by conversation id.|Then the list of conversations asks all servers.
col: s|Summaries, facts|small table|a|Made from the messages, can be made again.|The model needs a short version.|Summarize in each request.|Expensive, and the cache breaks.
col: i|Search in history|index|t|Built in the background.|"Where did we talk about Goa?"|Search in the database.|Slow for people with thousands of chats.
col: o|Old conversations|cheap storage|bx|After 90 days without use.|Most old chats are never opened again.|Keep all in the fast database.|You pay for years of silence.
edge: d>s, d>i, d>o
@end

## One message, start to finish {must|3}
Priya writes from her phone: "And if it rains?"

```json file="What the app sends"
{"conversation": "c-771", "parent": "m-212", "message_id": "9f3e-4c1a", "text": "And if it rains?"}
```
@steps
1. **Store, 10 ms.** The message goes into the database. If the id already exists, the stored result is returned.
2. **Build the context, 15 ms.** Instructions (1,500 tokens), facts (100), summary (600), last messages (900), the new one (6).
3. **Choose, 1 ms.** A question about a trip: the medium model is enough. Replica 88 has this conversation in its cache.
4. **Write.** 3,000 tokens are found, only a few are new. The first word appears after 0.3 seconds.
5. **Stream.** Each token gets a number and goes into the buffer. Phone and laptop read from there.
6. **End.** The complete answer is stored as a child of the message. A title for the conversation is made in the background.
@end

```json file="Three rows of the tree"
[
  {"id": "m-212", "parent": "m-211", "role": "assistant", "text": "On day two, take the ferry to ..."},
  {"id": "9f3e-4c1a", "parent": "m-212", "role": "user", "text": "And if it rains?"},
  {"id": "m-213", "parent": "9f3e-4c1a", "role": "assistant", "model": "medium-7", "text": "Then swap day two and three ..."}
]
```

## Deep dive: long conversations {must|5}
**The problem.** Each message sends everything again. After 100 messages, a conversation has 40,000 tokens.

| Way | Good | Bad |
|---|---|---|
| Send everything | Nothing is forgotten | Slow, expensive, and facts in the middle are missed |
| Only the last 20 messages | Cheap | Forgets the allergy from message 5 |
| Drop the oldest message each time | Always the same size | **The start changes every time, so nothing is cached** |
| Summary, facts and last messages | Small, and the important things stay | A summary loses details |

**Choice:** the last one. At 30,000 tokens, the old part becomes a summary of about 600 tokens. Then the text only grows again until the next time.

```text file="Tokens that must really be read for 100 messages of 400 tokens"
Send everything, no cache                       2.1 million
Drop the oldest each time (window of 8,000)     0.8 million, because the cache never helps
Send everything, with cache                     0.05 million, but each step reads 40,000 tokens of KV cache
Summary once, with cache                        0.06 million, and the context stays under 30,000
```

@live The interviewer pushes on forgetting
I: The user says "as I told you at the beginning", and the summary does not have it.
Y: The full history is in the database. So the model has a tool: search in this conversation. It uses it when the user refers to something that it does not see. That is slower, but rare.
I: Who writes the facts, such as the allergy?
Y: A small model looks at each message in the background. It writes only things that stay true. The user can see and delete each fact.
I: The user says: "I am not allergic any more."
Y: Then the old fact is replaced, not kept beside the new one. For health facts, I would ask once: "Shall I remove the nut allergy?"
N: Three levels: summary, facts, search. Each one catches what the one before it loses.
@end

## Deep dive: which model answers? {must|4}
**The problem.** "Thanks!" and "Plan my tax strategy" cost the same if both go to the large model.

```text file="If 60% of the messages go to a model that is 9 times cheaper"
Large model only                    7,060 GPUs
40% large, 60% small                2,824 + 471  = about 3,300 GPUs
```
That saves more than half. But a wrong choice gives a bad answer to an important question.

| Who chooses | Good | Bad |
|---|---|---|
| The user, in a menu | Clear | Most people never change it |
| A small sorting model, 20 ms | Works for everybody | Wrong in some cases |
| The small model first, and it may hand over | Uses what it learned while trying | Slower for hard questions |

**Choice:** a sorting model with a rule: if unsure, take the large one. And when the user presses "try again", the large model answers. That is the cheapest sign that the choice was wrong, and it trains the sorting model.

@live The interviewer pushes on the router
I: The user is in the middle of a long talk with the large model. Now they write "ok". Small model?
Y: No. The small model has not read this conversation. It would have to read 20,000 tokens for one word. The change costs more than it saves. So I choose at the start of a conversation, or when the topic changes.
I: So your 60% is too optimistic.
Y: For long conversations, yes. I would measure it by tokens and not by messages. My guess is that 40% is realistic, and then I need about 4,500 GPUs.
N: The candidate corrected an own number when the interviewer found the weak point. That is much better than defending it.
@end

## Deep dive: stop, try again, two devices {must|4}
| Case | What happens |
|---|---|
| Stop | The cancel goes to the engine within 100 ms. The text so far is stored with the mark "stopped" |
| Two messages quickly | The second waits, or it stops the first answer. One running answer for each branch |
| The app sends twice | Same id: the server returns the same answer stream |
| Try again | A new child of the same question. Arrows let the user go between answers |
| Connection lost | The answer continues for 30 seconds. The app comes back with the last number |
| Two devices write at the same time | Both become children of the same message. The user sees two branches. Nothing is lost |

The last row is the interesting one. With a list, one message would overwrite the other. With a tree, the conflict solves itself.

## Failures {must|2}
| What fails | Users see | What we do |
|---|---|---|
| One replica | A pause of two seconds | Continue on another one, with the text from the buffer |
| The buffer store | No continue after a break | Send directly, store at the end |
| Database for one group of users | History does not open | A copy takes over. New messages wait in a queue |
| The large model | A smaller model, with a note | Steps from the interview above |
| Bad new version | Strange answers | 1% first, old version stays ready |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: chat assistant v1"
 1.  The app keeps the history and sends all of it with each message.
 2.  The answer is stored when it is complete. The user's message is stored together with it.
 3.  The system prompt begins with the current time and the user's name.
 4.  When the context is full, the oldest message is dropped.
 5.  "Try again" replaces the last answer.
 6.  The answer goes over a WebSocket from the GPU server directly to the phone.
 7.  Titles are made by the large model before the first answer is shown.
 8.  A new model version is switched on for all users on Monday morning.
```
@q Line 1: name two problems.
Long uploads on slow phones, and the user can change what the assistant "said" before. The server must own the history.
@end
@q Line 2: what is lost if the model fails?
The user's message. They must write it again. Store it first. **This is the line that users will hate most.**
@end
@q Line 3: what does this cost?
The first tokens are different in each request, so nothing after them is found in the cache. That is about 6,600 more GPUs. Move both to the end. **This is the most expensive line.**
@end
@q Line 4: why is this worse than it looks?
Two damages: old facts are lost, and the start of the text changes in every message, so the cache never works again. Summarize rarely.
@end
@q Line 5: what do users miss?
Sometimes the first answer was better. Keep both, as two children of one question.
@end
@q Line 6: what happens in a tunnel?
The connection is gone, and with it the answer. Also, the GPU waits for a slow phone. Put a buffer between them.
@end
@q Line 7: who waits?
Everybody, for a title that nobody needs now. Do it later, with a small model.
@end
@q Line 8: what can you not find out?
If it is better. There is nothing to compare with, and a mistake hits everybody. Begin with 1%.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| History | On the server, as a tree, divided by user | Try again, edit, two devices | Group chats: then by conversation |
| Context | Summary, facts, last messages, search as a tool | Small, and protects the cache | Models read long texts cheaply |
| Delivery | Buffer with numbers | Any device, any time | Plain API |
| Model choice | At the start of a conversation, large if unsure | A change in the middle is expensive | One model is cheap enough for all |
| Release | 1%, whole conversations stay on one version | A change of character is noticed | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 4 | Product here, model service there | "I treat the model as a component" |
| 4 to 9 | 11,600 per second, 1.2 TB, 7,000 GPUs | "The cache saves half of the GPUs" |
| 9 to 20 | One message, two stores | "Store first" |
| 20 to 36 | Long conversations, tree, model choice | "What the user sees is not what the model sees" |
| 36 to 45 | Overload, release, deleting | "Decided before the bad night" |

## Follow-up questions {extra|4}
@q How would you add group chats?
The conversation belongs to a group and not to one user, so it is divided by conversation id. Each person has a list of conversations. The model must know who said what, so names go in front of the messages. And decide when it answers: only when somebody calls it, otherwise it talks all the time.
@end
@q A user has 40,000 conversations. The list is slow.
Load 50 at a time, sorted by last use, from a small table that has only the title and the time. The messages are loaded when a conversation is opened.
@end
@q How do you add tools, such as web search?
The answer becomes a loop: the model asks for a tool, the server runs it, the model continues. The stream gets new message types for the steps. See [Tools and the agent loop](#agent-loop). From this moment, untrusted text enters, so read [Safety and prompt injection](#agent-safety) too.
@end
@q Would you store the KV cache of every conversation?
Not for long. 3,000 tokens are about 1 GB, and people come back after hours. The text is 12 KB, and reading it again costs 0.13 seconds. Keep the cache for minutes in CPU memory, and the text forever.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Draws everything | Cuts the question, separates product and model | Shows that GPUs are the cost, and protects the cache everywhere |
| Context | Last N messages | Summary and facts | Knows that a sliding window destroys the cache |
| Storage | A list of messages | A tree, divided by user | Deleting everywhere, old chats in cheap storage |
| Overload | An error | A smaller model | An order that is agreed and visible |

@keys Remember these five
- Store the user's message before you do anything else.
- What the user sees and what the model sees are two different things.
- Never change the start of the context without a good reason.
- Conversations are trees, not lists.
- An answer belongs to the conversation, not to a connection.
@end

@refs
1. The sources for the cache, streaming and long texts are on the pages [Prompt caching](#prompt-caching), [Streaming](#streaming) and [How LLMs generate text](#llm-basics).
@end
