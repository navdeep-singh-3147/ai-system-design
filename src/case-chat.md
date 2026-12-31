group: Cases · Rank 3
title: Design a ChatGPT-style assistant
lead: 50 million people a day talk to one assistant. It answers word by word, remembers the conversation, and must keep working when a model, a server or a phone connection fails.
meta: 45-minute design round
---
## The question {must|1}
> "Design ChatGPT. People write messages, get streamed answers, and can come back to old conversations."

**What it really tests.** Can you separate the *product* (conversations, history, stop, continue) from the *model service* behind it? Do you know which part is really expensive? And do you think about the long conversation, which gets slower and more expensive with each message?

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Streaming](#streaming) | Tokens go to the user one by one over an open connection. Give each a number and keep them for some minutes, so that a user can come back and continue. | Several devices, lost connections |
| [Prompt caching](#prompt-caching) | If two prompts have exactly the same *beginning*, that part is not calculated again. So fixed text stands first, and one changed letter at the start destroys the gain. | The order of the prompt, and the cost |
| [Context and memory](#agent-memory) | The model remembers nothing between calls. You choose each time what it sees: clear old results, write summaries, keep important facts outside. | Conversations with 300 messages |

The GPUs behind it are [case 1](#case-inference).

**Helpful for deeper questions, not required:** [How LLMs generate text](#llm-basics), [GPU and capacity math](#capacity), [Releasing and operating](#llmops).

<!--/pre-->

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
### What to ask
1. Is the model given, or must I design its service too?
2. How many people a day, and how many messages for each?
3. Do free and paying users get the same service?
4. Must conversations be available on several devices, and for how long?
5. Are images, files and tools in scope?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Users | 50 million a day, 11,600 messages per second at the peak | Given. 8 messages for each person, and the peak is 2.5 times the average | GPUs, not databases |
| First word | p95 under 1 second | After a second, people think that it does not work | Router, cache, short queue |
| A sent message is never lost | Always | They typed it. Losing it is the worst thing a chat can do | Store before anything else |
| Continue after a lost connection | Within 5 minutes, without missing text | A tunnel, a lift, a change from phone to laptop | A buffer with numbers |
| History | Opens in 200 ms | People look for something and scroll quickly | Conversations of one user are stored together |
| Overload | Clear steps, paying users last | Everybody comes at the same time after big news | Decided before |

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

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Messages | Cassandra, DynamoDB or a divided PostgreSQL | Always read by one key: the user | You need free searches over all users |
| List of conversations | Same store, second small table | One read for the first screen | - |
| Running answers | Redis Streams | Short life, numbered, many readers | One cluster is full: divide by conversation |
| Search in history | OpenSearch, one index part for each group of users | Words and meaning together | Few people use it: search only the last 90 days |
| Background work | Kafka and workers | Titles, summaries and facts may wait | - |
| Old conversations | File storage such as S3 | 10 times cheaper | - |

**Why not a relational database with joins?** You can use one. But look at the reads: "the conversations of this user", "the messages of this conversation". There is no join over users. So the important property is not the query language. It is that all data of one person sits in one place.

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

### Where the first second goes
| Step | Typical | Bad moment | What helps |
|---|---|---|---|
| Phone to our door | 60 ms | 250 ms | A place near the user, connection stays open |
| Store the message | 10 ms | 40 ms | Write to two of three copies, not to all |
| Build the context | 15 ms | 60 ms | Summary and facts are already prepared |
| Safety check of the question | 20 ms | 40 ms | Runs at the same time as the next step |
| Queue at the model | 30 ms | 400 ms | See [case 1](#case-inference) |
| Read the new tokens | 100 ms | 200 ms | Cache |
| **First word** | **235 ms** | **990 ms** | |

### Edge cases on this path
| Case | What happens |
|---|---|
| The app has no network | The message is shown with a clock sign and sent later, with the same id |
| The message has 200,000 characters | It becomes a file. The model gets the beginning and can search in the rest |
| The user sends "stop" as a text | A normal message. Only the button stops an answer |
| The answer reaches its maximum length | It is stored with the mark "cut". A button "continue" sends the same context again, which is almost free with the cache |
| The conversation was deleted on another device | The server answers "gone", and the app removes it. It must not come back by a late write |
| The clock of the phone is wrong | The order comes from the parent, never from the time |

The last two are typical questions of a careful interviewer. Both have the same answer: the server and the tree decide, not the device.

## Deep dive: how the messages are stored {must|5}
**The problem.** 440 TB in the first year, and every person expects that the list opens at once.

First write down how the data is *read*. The design of the tables follows from it.

| Read | How often | Must be fast? |
|---|---|---|
| List of my last 50 conversations | At each start of the app, 100 million a day | Yes, 100 ms |
| One conversation, last 30 messages | 150 million a day | Yes, 200 ms |
| Older messages when I scroll up | Seldom | 500 ms is fine |
| Search over all my conversations | Very seldom | 1 second is fine |
| "All messages of all users about X" | Never by the product | No. That belongs in a data warehouse |

```text file="Two tables are enough"
conversations   key: user_id            sorted by: last_used (newest first)
                title, last_used, open_branch, model, deleted

messages        key: user_id + conversation_id      sorted by: created
                id, parent, role, text, model, state (done | stopped | cut), tokens
```

```text file="How many servers?"
Fast storage for 90 days       1.2 TB x 90 = 108 TB, three copies = 324 TB
4 TB on each server            = 81 servers, with some room about 100
Writes at the peak             11,600 messages + 11,600 answers = 23,200 per second = 232 for each server
```
So the number of servers comes from the *size* and not from the traffic. 232 writes per second is nothing. This tells you what to optimize: move old chats to cheap storage earlier. With 30 days and not 90, you need 27 servers and not 81.

**Why user first and then conversation?** If you divide only by conversation id, one person's 2,000 conversations are on all 100 servers. The first screen would ask all 100, and be as slow as the slowest. With the user id in front, one server has everything.

**One user with a million messages.** A program that uses a normal account can do that. Then one server gets too full. The protection is simple: a limit for each account, and very large accounts get the month added to the key.

@live The interviewer pushes on storage
I: Two copies in two data centers. The user writes on the phone in one, and opens the laptop in the other. The message is missing.
Y: That can happen for some hundred milliseconds. So each user has a home region, and all writes go there. The laptop also reads from the home region. If I read from a copy, I send the number of the last message that this device has seen. If the copy is older, it asks the home region.
I: The home region is down.
Y: Then the other region takes over after about a minute. The last second of messages may be missing there. I accept that for a chat, and say it clearly. For payments, I would not.
I: Why do you store the text three times, and also in a search index?
Y: The three copies are for failures. The index is made from the messages and can be made again, so it needs only one copy. If it is lost, search does not work for some hours, and nothing else breaks.
N: Each copy has a reason, and the candidate knows which data can be made again. That is the best way to talk about storage.
@end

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
Send everything, no cache                       2.0 million
Drop the oldest each time (window of 8,000)     0.8 million, because the cache never helps
Send everything, with cache                     0.05 million, but each step reads 40,000 tokens of KV cache
Summary once, with cache                        0.06 million, and the context stays under 30,000
```

@live The interviewer pushes on forgetting
I: The user says "as I told you at the beginning", and the summary does not have it.
Y: The full history is in the database. So the model has a tool: search in this conversation. It uses it when the user refers to something that it does not see. That is slower, but rare.
I: Who writes the facts, such as the allergy?
Y: A small model looks at the conversation in the background, when nobody has written for ten minutes. It writes only things that stay true. The user can see and delete each fact.
I: The user says: "I am not allergic any more."
Y: Then the old fact is replaced, not kept beside the new one. For health facts, I would ask once: "Shall I remove the nut allergy?"
N: Three levels: summary, facts, search. Each one catches what the one before it loses.
@end

### When exactly is the summary made?
The summary is made when nobody waits for it. Look at one conversation:

```text file="A conversation that grows"
Tokens     What happens
24,000     Nothing
25,000     A background worker writes a summary of messages 1 to 80, 600 tokens. It is stored, but not used yet
30,000     The next message uses: instructions + facts + summary + messages 81 to 104
           New size: 1,500 + 100 + 600 + 7,200 = 9,400 tokens. The cache is lost once: 0.4 seconds
30,400     Normal again. Every message finds its beginning in the cache
```
If you make the summary only when the limit is reached, the user waits ten seconds for it. With a distance of 5,000 tokens between "prepare" and "use", nobody notices.

**What must a summary keep?** Tell the model exactly: decisions, names, numbers, open questions, and what the user *refused*. The last one is often forgotten. Then the assistant proposes the hotel again that the user did not like.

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

### The sorting model at work
```text file="The first message of six conversations, and what is decided"
"Hi, how are you?"                                          small   nothing to think about
"What is the capital of Kenya?"                             small   short fact
"Write a birthday poem for my mother"                       small   taste, not difficulty
"Why does my React component render twice?"                 large   code
"My chest hurts since this morning"                         large   health: always the best model, whatever it costs
"Can you check this?" + 3 pages of a contract               large   long, and mistakes are expensive
```
The fifth line shows that "difficult" is the wrong question. The right one is: *how bad is a weak answer here?* Such topics are a fixed list, decided by people.

**How do you test the sorting model?** Take 5,000 messages, let *both* models answer, and let a judge compare. If the small answer is as good, "small" was right.

```text file="Result for one version (invented)"
Sent to small, small was good enough         52%      saved money
Sent to small, but large was clearly better   4%      <- users feel this
Sent to large, small would have been enough  18%      money lost, no harm
Sent to large, and needed                    26%
```
The two kinds of mistakes are not equal. The 4% cost trust, the 18% cost money. So move the limit until the 4% are under 2%, and accept that the 18% grow.

## Deep dive: memory over all conversations {must|4}
**The problem.** On Monday, Priya says that she is a vegetarian. On Friday, in a *new* conversation, she asks for a dinner recipe.

@flow How a fact is born, used and removed. Click a box.
col: m|Conversation|ends or rests|bx|After 10 minutes without a message, the conversation is looked at once.|Cheap, and the complete context is known.|Look at each message.|Twice the cost, and "I hate fish today" becomes a fact.
col: x|Find facts|small model|b|Gives a list: new facts, changed facts, facts that are no longer true.|-|-|-
col: r|Rules|code|r|No passwords, no health data without a yes, nothing about other people.|A model alone forgets rules.|-|-
col: f|Facts|max. 100 for each user|t|Short sentences with source and date.|The user can read and delete each one.|Hidden memory.|People feel watched.
col: c|Context|the 10 that fit|a|Chosen by meaning for the new question, at the start of the conversation.|Few tokens.|All 100 facts always.|The assistant mentions your cat in a tax question.
edge: m>x, x>r, r>f, f>c
@end

```json file="What the small model gives back"
{
  "add":     [{"fact": "Is a vegetarian", "from": "c-771", "quote": "I don't eat meat"}],
  "replace": [{"old": "f-12: Lives in Pune", "new": "Lives in Bangalore since November", "from": "c-771"}],
  "ignore":  ["Wants pizza tonight (only for today)"]
}
```

```text file="What it costs"
100 million conversations a day x 1,500 tokens, small model at $0.02 per million   = $3,000 a day
Facts: 50 million people x 30 facts x 100 bytes                                    = 150 GB
```

**Three mistakes that make users angry**

| Mistake | Example | Protection |
|---|---|---|
| A guess becomes a fact | She asks about diabetes for her father. The memory says "has diabetes" | Only what the person says about themselves, with the quote |
| Used at the wrong place | "As a vegetarian, you may like this SQL query" | Choose by meaning, and tell the model: use only if it changes the answer |
| Cannot be removed | She deletes the fact, and it comes back from an old chat | Deleted facts leave a mark "do not add again" |

@live The interviewer pushes on memory
I: Why do you choose the facts only once, at the start of the conversation?
Y: The facts stand near the beginning of the context. If I changed them with each message, everything after them would be read again. If the topic changes completely, the model can ask for facts with a tool, and the result comes at the end, where it does not hurt the cache.
I: A family uses one account.
Y: Then facts get mixed. "Is a vegetarian" and "loves steak" are both true. The quotes and dates help me see the conflict. But the right answer is separate profiles, as in a video app. I would not try to guess who is typing.
I: A company customer does not want any memory.
Y: One switch for the whole company, and one for each conversation, "do not remember this". The second also means: not in the history, not in training, deleted after 30 days.
N: The cache comes back in the first answer. The candidate keeps the most expensive part of the design in mind all the time.
@end

## Deep dive: stop, try again, two devices {must|4}
| Case | What happens |
|---|---|
| Stop | The cancel goes to the engine within 100 ms. The text so far is stored with the mark "stopped" |
| Two messages quickly | The second waits, or it stops the first answer. One running answer for each branch |
| The app sends twice | Same id: the server returns the same answer stream |
| Try again | A new child of the same question. Arrows let the user go between answers |
| Connection lost | The model finishes the answer anyway, and it stays in the buffer for 5 minutes. The app comes back with the last number |
| Two devices write at the same time | Both become children of the same message. The user sees two branches. Nothing is lost |

The last row is the interesting one. With a list, one message would overwrite the other. With a tree, the conflict solves itself.

### Two devices, message by message
```text file="Priya's phone is in a tunnel, the laptop is open"
10:00:00   phone     sends "And if it rains?" (id 9f3e)          the server stores it, the answer starts
10:00:02   phone     loses the connection after token 40
10:00:03   laptop    opens the conversation: "an answer is running" -> reads tokens 1 to 75, then live
10:00:07   server    the answer is complete, 211 tokens, stored
10:00:20   phone     is back. It does not know if its message arrived, so it sends it again (id 9f3e)
10:00:20   server    knows 9f3e -> does not store it, gives back the finished answer from token 41
```
Three ideas work together: the id from the app, the numbered tokens, and the answer that belongs to the conversation. If one of them is missing, Priya sees her question twice, or half an answer.

@live The interviewer pushes on the tree
I: A tree is complicated. Why not a list and a flag "old"?
Y: With a list, "try again" is easy. But then the user edits message 3 of 20. Messages 4 to 20 belong to the old text. With a flag, I must mark 17 messages, and if the user wants to go back, I must unmark them. With a tree, I add one child, and nothing else changes.
I: How do you load one conversation quickly, if it is a tree?
Y: All messages of a conversation are stored together, so I read all of them, usually under 100, and the app builds the path. For a very long conversation, I store the path of the open branch as a list of ids. Then I load the last 30.
I: What does the model see from the other branches?
Y: Nothing. Only the path. If the user says "take the first version again", they must switch the branch. Otherwise the model would mix two versions, and nobody would understand why.
N: The candidate compares both ways with one concrete action. That convinces more than "trees are flexible".
@end

## Failures {must|2}
| What fails | How you notice | Users see | What we do |
|---|---|---|---|
| One replica | No answer to the health check for 3 seconds | A pause of about four seconds | Continue on another one, with the text from the buffer |
| The buffer store | Errors when writing, tokens without numbers | No continue after a break | Send directly, store at the end |
| Database for one group of users | Reads fail for one part of the users | History does not open | A copy takes over. New messages wait in a queue |
| The large model | Waiting time over 300 ms | A smaller model, with a note | Steps from the interview above |
| Bad new version | "Try again" rises in the 1% group | Strange answers | 1% first, old version stays ready |

## One bad evening, minute by minute {must|4}
@story A big news evening
At 20:00, something happens that everybody talks about. The normal peak is 11,600 messages per second. Now 17,400 arrive, 50% more. 7,060 GPUs can do 16,500 at most, without any reserve. The numbers are made for practice.
@end

| Time | What happens | What the system does | What users feel |
|---|---|---|---|
| 20:00 | 11,600 per second, 70% busy | Normal | Nothing |
| 20:04 | 14,500, 88% busy | Background work stops: titles, summaries, facts | Titles are missing |
| 20:06 | 16,000, the queue is over 300 ms | Free users: answers of at most 400 tokens. New replicas are ordered, ready in 6 minutes | Shorter answers |
| 20:08 | 17,400, more than we can do | 30% of the messages, free users with easy questions, go to the small model. The large one now gets 12,200 and is 74% busy | A note: "Quick mode because many people are here" |
| 20:14 | The new replicas are ready | Paying users first, then free ones come back step by step | Normal |
| 21:30 | 9,000 | Background work starts again and needs an hour for the rest | Titles appear |

```text file="Where does the small model get its GPUs?"
30% of 17,400 = 5,200 messages per second. A 9 times cheaper model needs about 350 GPUs for them
These GPUs normally do work that can wait: background jobs of the chat and batch work of other teams
It was stopped at 20:04, so they are free at 20:08
```
This is the point to make in the interview: **the reserve is not empty, it does work that can wait.**

**What went wrong the first time** (also invented): in the first version, the switch to the small model happened for *running* conversations. The small model had to read 3,000 tokens for each of them, because its cache was empty. That was four times more reading than planned, and the small cluster broke down as well. Since then, only new conversations go there.

## How do you know that it is good? {must|3}
| Signal | What it tells you | Danger |
|---|---|---|
| "Try again" within 30 seconds | The answer did not help | People also use it for fun, for example with poems |
| The same question in other words | Not understood | - |
| Stop in the first 3 seconds | Wrong direction, or too long | Some only read the beginning |
| Thumb down | A clear no | Only 1 in 200 presses it |
| Comes back within 7 days | The product is useful | Slow, and other things change it too |

Look at them for each *kind* of question: code, writing, facts, conversation. A new version can be better for code and worse for writing, and the average says "no change".

### Rolling it out
@steps
1. **Shadow:** the new version answers 1% of the real questions, and nobody sees it. A judge compares. Two days.
2. **1% of new conversations.** Old conversations stay on the old version. One week.
3. **10%, then 50%.** Between them, look at cost too: the new version may write 30% more tokens. That is 250 replicas more for writing.
4. **All, and 2% stay on the old version** for a month. Without them, you cannot tell if a change comes from the model or from the school holidays.
@end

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

@q How do you store 400 million titles without paying for 400 million model calls?
Only new conversations need a title, about 100 million a day. A small model reads the first question and writes five words, in the background: 100 million × 200 tokens is about $400 a day. Until it is ready, show the first words of the question.
@end
@q A user wants all data as a download.
A background job reads the user's rows, which are all in one place, and the old ones from file storage. It writes one file and sends a link that is valid for one day. Ask for the password again before that, because this file is everything the person has ever said.
@end
@q How would you show "thinking" of a model that reasons before it answers?
The hidden thinking can take 30 seconds, so the user needs a sign of life. Send short status texts, such as "comparing three routes". Store the thinking separately, for a short time, and do not send it to the model again with the next message. It would fill the context quickly.
@end
@q Interviewer: "Do the same for a company with 5,000 people."
50 messages per minute, one database, a bought model API. Tree, id, buffer and context stay the same. What becomes more important: login of the company, who may see logs, and how long texts are kept.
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
