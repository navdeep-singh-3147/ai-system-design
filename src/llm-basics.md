group: Concepts: foundations
title: How LLMs generate text
lead: How a model reads your question and writes an answer, word by word. Once you have seen this, everything else on the site makes sense.
---
<!--use-->

**Used in case [1](#case-inference).** Also helpful for [3](#case-chat), [5](#case-playground). This case has a short version of what you need, so this page is optional for it.

<!--/use-->

## The question behind this page
A normal web request is quick, and each one costs about the same. A request to a language model is different. It can take a fifth of a second or a full minute, and nobody knows which one when it arrives. To build a good system for this, you first need to know what the machine does in that time.

@html
<div id="lvUI"></div>
@end

## One request, step by step {must}
Take the prompt "The capital of France is".

@steps
1. **Tokenize.** The text is cut into **tokens**, which are common pieces of words, and each gets a number. In English a token is about four characters.
2. **Read the prompt (prefill).** The model reads all tokens of the prompt together. For each token it writes down two short lists of numbers, called the **key** and the **value**. They are notes that the model will need later.
3. **Keep the notes.** These notes stay in the GPU's memory. Together they are called the **KV cache**.
4. **Pick the first token.** The model outputs a score for every token it knows. One is chosen: "Paris".
5. **Write the next token (decode).** Now the model reads only the new word, "Paris". For everything before it, it uses the notes. Then it adds the notes for "Paris" and chooses the next token.
6. **Repeat step 5** until the model writes a special end token or reaches the length limit.
@end

```text file="What goes through the model at each step"
Step 0  prefill   The | capital | of | France | is      5 tokens in,  "Paris" out
Step 1  decode    Paris                                  1 token in,   "."     out
Step 2  decode    .                                      1 token in,   <end>   out

Without the KV cache, step 1 would read 6 tokens again and step 2 would read 7.
For a 2,000-token prompt and a 300-token answer that is about 645,000 tokens of work, not 2,300.
```

## What the keys and values are for {must}
Step 2 says that each token gets a key and a value. Here is what they do, with a sentence that needs them.

> "The trophy did not fit in the suitcase because **it** was too big."

What does "it" mean? You look back at the earlier words, and so does the model. For every new token it does this in each layer:

@steps
1. The token "it" creates a **query**, a list of numbers that says what it is looking for. Roughly: "I need a thing that can be big."
2. The query is compared with the **key** of every earlier token. A key says what that token offers. "Trophy" and "suitcase" match well, "because" does not.
3. Each earlier word gets a share, and all shares add up to 1. For example: trophy 0.7, suitcase 0.2, all others 0.1.
4. The **values** of those tokens, which carry their content, are mixed in these shares. The result flows into "it", which now carries the meaning of the trophy.
@end

The query is used once and thrown away. The keys and values are needed again by *every later token*. So the model keeps those two and nothing else. That is the KV cache, and it explains three facts you will use all the time:

| Fact | Because |
|---|---|
| The cache grows with every token | Each new token adds one key and one value per layer |
| Old entries never change | A token only looks back, so later words cannot alter it |
| Two prompts with the same start have the same cache | The start never saw what came after it |

The third fact is the whole basis of [prompt caching](#prompt-caching).

@live The interviewer keeps asking
I: Why do we store keys and values, but not queries?
Y: A query belongs to the token that is being written now. Once that token is done, nobody needs it. Keys and values are read again by every later token.
I: Then why not store the final output of each layer too, and skip even more?
Y: Every new token must still go through all layers, because its own values are new. What we save is recomputing the *old* tokens. Their outputs are only needed through their keys and values.
I: So what is the most expensive part of writing token 2,001?
Y: Memory reads. All the weights, 70 GB here, plus about 655 MB of keys and values for this user. The calculation is small.
N: Three short answers, each with a reason. The last one connects the theory to hardware, and that is where the interviewer wanted to go.
@end

## Inside the model: where the 70 GB are {must}
Llama 3.1 70B has 80 layers, one after another. Every token goes through all of them. Each layer does two things:

@flow The way of one token through the model. Click a box.
col: a|Token|a number|bx|The number is looked up in a table. The result is a list of 8,192 numbers that stands for this token.
col: b|Attention|looks at earlier tokens|b|Here the token uses the keys and values of all earlier tokens. This part needs the KV cache. It holds about 17% of the weights.
col: c|Feed-forward|works on one token|a|Here each token is processed alone, without looking at the others. This part holds about 80% of the weights.
col: d|Scores|for 128,256 tokens|t|After the last layer, the model gives one score to every token that it knows. The next token is chosen from these.
edge: a>b, b>c, c>d, c>b_:80 layers
@end

```text file="Count the weights yourself, from the published model settings"
Attention, one layer         151 million
Feed-forward, one layer      705 million
80 layers x 856 million      68.5 billion
Two token tables             2 x 128,256 x 8,192 = 2.1 billion
Total                        70.6 billion       at 1 byte each: 70 GB
```

Why should a system designer care? Because the two parts are limited by different things:

- **Attention grows with the length of the text.** Each new token looks at all earlier ones. This is why long chats need more memory and become slower.
- **Feed-forward does not care about the length.** It costs the same for token 10 and token 10,000. In a [mixture of experts](#multi-gpu), this is the part that is split into experts.

### When long prompts cost more than you think
For short prompts, reading time grows in a straight line. Twice the tokens, twice the time. For very long prompts this is no longer true, because every token is also compared with all earlier ones.

| Prompt | Simple rule, 22,600 tokens/s | Extra work for the comparisons | Better estimate |
|---|---|---|---|
| 2,000 tokens | 0.09 s | 2% | 0.09 s |
| 16,000 tokens | 0.71 s | 15% | 0.81 s |
| 100,000 tokens | 4.4 s | 94% | 8.6 s |

So use the simple rule up to about 16,000 tokens. Above that, say: "The comparisons grow with the square of the length, so 100,000 tokens take about twice as long as the simple rule says." Few candidates know this.

@live The interviewer goes one level deeper
I: You said attention holds only 17% of the weights. Then why does everybody talk about attention?
Y: Because its *other* cost grows. The weights are fixed, but the KV cache grows with every token and every user. With 96 users, 68 GB of KV cache are read in each step, almost as much as the 70 GB of weights.
I: So with short chats, what would you optimize first?
Y: The weights, because then they are most of what is read. Storing them in 8 bits halves that part. With long chats I would look at the KV cache first.
I: And how would you know which case you have?
Y: I multiply. Active users times tokens per user times 0.33 MB. If that is more than 70 GB, the KV cache is the larger part.
N: The candidate gave a rule that depends on the traffic, and a sum that decides it. "It depends" is only a good answer if you also say on what.
@end

## Two phases with opposite needs {must}
@flow The two phases of one request. Click a box.
col: p|Prompt|2,000 tokens|bx|Everything the model must read: system instructions, documents, chat history and the question.
col: f|Prefill|all at once|a|2,000 tokens in one pass. The GPU calculates all the time. This phase is limited by calculation speed.
col: k|KV cache|655 MB here|r|2,000 tokens at 0.33 MB each on a 70B model. It stays in GPU memory until the answer ends.
col: d|Decode|one at a time|b|300 passes for 300 tokens. Each pass must read all the weights from memory to produce one token per stream. This phase is limited by memory speed.
col: o|Answer|streamed|t|Tokens reach the user as they are written.
edge: p>f, f>k:stores, k>d:reads, d>o
@end

| | Prefill | Decode |
|---|---|---|
| What it does | Reads the whole prompt | Writes the answer |
| Tokens per pass | Thousands | One per stream |
| Limited by | Calculation speed | Memory speed |
| User feels it as | Wait before the first word | Speed of the text |
| Sharing the GPU helps | A little | A lot |

## Why decode is limited by memory {must}
To write one token, the GPU needs **all** the weights, the numbers that make up the model. They lie in its memory, and they must travel to the part that calculates. For a 70B model at one byte per weight, that is 70 GB per step.

```text file="Example: 70 GB of weights on four H100 GPUs"
Memory speed      4 x 3.35 TB/s = 13.4 TB/s on paper, about 8 TB/s in practice (assumed 60%)
Read the weights  70 GB / 8 TB/s = 8.7 ms
One stream        at most 1000 / 8.7 = 115 tokens per second

The arithmetic for that one token takes well under 0.1 ms. The GPU is waiting for memory.
```

If 50 users need their next word at the same time, the weights are still read only once. That is why [batching](#kv-batching) is the most important idea in LLM serving.

### Is it always the memory?
The interviewer may ask: "With enough users, does the calculation become the limit?" Compare what one more user adds to each step on our replica:

| | Reading memory | Calculating |
|---|---|---|
| For everybody together | 8.7 ms for the weights | - |
| One more user with 2,150 tokens | + 0.088 ms | + 0.044 ms |
| One more user with 200 tokens | + 0.008 ms | + 0.044 ms |

- **With long chats, memory is always the limit.** Each user adds more reading than calculating, no matter how many there are.
- **With very short chats, it changes at about 240 users.** After that the calculation takes longer, and a larger batch brings nothing more.

So the full answer is: "Memory, for normal chats. For short texts in very large batches, such as sorting emails, calculation."

## A situation: the same feature in two languages {extra}
You launch a support assistant for a food delivery app. In English it feels quick. In Hindi, users say it is slow, and the monthly bill for Hindi is higher per chat. The model and the servers are the same.

```text file="What the logs show, for the same reply"
                 Characters    Tokens    Time to write at 40 ms each
English reply       420          105        4.2 s
Hindi reply         430          260       10.4 s
```
The tokenizer learned mostly from English text, so common English words are one token. Many Hindi words are cut into several pieces. The user waits for *tokens*, and you pay for *tokens*. The figures above are an example. The gap depends on the tokenizer, so count it with yours before you plan capacity for a new market.

What can you do about it?

- Count the tokens for each language before you plan the number of GPUs.
- Choose a model that cuts this language into fewer pieces.
- Set a separate output limit for each language. A limit of 300 tokens can cut a Hindi answer in the middle.

## Choosing the token {extra}
The model gives scores, not words. **Sampling** turns scores into a choice.

- **Temperature** makes the choice bolder or safer. At 0 the top token always wins. Higher values give others more chance.
- **Top-p** keeps only the most likely tokens whose chances add up to p, such as 0.9, and drops the rest.

Two results for design. First, the same prompt can give different answers, so you cannot test with exact matches. Second, even at temperature 0 the output can differ slightly between runs, because the order of floating-point sums changes with the batch.

### The same scores, three temperatures
```text file="How temperature changes the chances of the next word"
Prompt: "For the late order, we can offer you a ..."

                 score    temperature 0.5    temperature 1    temperature 2
refund            5.0          87%                66%              47%
voucher           4.0          12%                24%              29%
discount          3.0           2%                 9%              17%
holiday           1.0           0%                 1%               6%
```
At 0.5 the assistant almost always says "refund". At 2, one user in sixteen is offered a holiday. Nothing in the model changed, only this one setting. (The numbers in a column are rounded, so they may not add up to exactly 100.)

| Task | Setting | Why |
|---|---|---|
| Reading data out of a document, SQL, choosing a tool | Temperature 0 | There is one right answer |
| Customer support | 0.2 to 0.5 | Natural sentences, but no surprises |
| Ideas, stories | 0.8 to 1.0 | You want different results each time |

These are starting points. Test them with your own examples.

## Why an answer stops {must}
Your program must know *why* the text ended. There are four reasons, and each needs a different reaction.

```json file="The last event of an answer that was cut off"
{
  "id": "req_7f3a",
  "finish_reason": "length",
  "usage": {"input_tokens": 2041, "output_tokens": 300}
}
```

| Reason | What happened | What your system should do |
|---|---|---|
| `stop` | The model wrote its end token | Show the answer |
| `length` | It reached your output limit | The answer is not complete. Continue it, or raise the limit |
| `tool_call` | It wants to use a tool | Run the tool, then call the model again |
| `error` or `cancelled` | A server failed, or the user pressed stop | Continue on another server, or end cleanly |

The names differ between providers. The mistake is always the same: nobody checks for `length`. Then half a JSON object goes into the next program, and the error appears far away from its cause.

## How much text should you give the model? {must}
A model may accept 128,000 tokens. That does not mean you should send them.

| Way | Good for | What you give up |
|---|---|---|
| Send everything | One document, asked about many times. The [prompt cache](#prompt-caching) then pays most of it | Slow and expensive the first time, and facts in the middle can be missed |
| Search first, send the best parts | Large collections, such as all company documents | If the search misses the right part, the answer is wrong |
| Send a summary of older text | Long chats | Details that were not in the summary are gone |

```text file="One question about a 100,000-token contract, on our replica"
Send everything             100,000 tokens    8.6 s before the first word     33 GB of KV cache
Search, send 5 parts          3,000 tokens    0.13 s for reading               1 GB
Send everything, 2nd time   cached            well under a second               33 GB, if it was kept
```

@live The interviewer pushes on long contexts
I: Our model takes 128,000 tokens. So we do not need search any more, right?
Y: For one contract, maybe. For 40,000 company documents, no, because they do not fit. And for each question we would read thousands of pages for one fact.
I: But for the contract you would send all of it?
Y: If people ask many questions about the same contract, yes. The first question takes about 9 seconds, and the next ones come from the cache. For a single question I would search first.
I: Is the quality at least better with the full text?
Y: Not always. Research shows that models find facts at the start and the end more easily than in the middle. So I would test it with questions whose answers are in the middle.
N: The candidate did not say "search" or "long context". They named the case for each one, with a cost.
@end

### Why not simply a million tokens?
A common question, because some models offer it. Use the same two sums as before:

```text file="One user with 1,000,000 tokens, on our replica"
Memory     1,000,000 x 0.33 MB                     = 328 GB, and we have 208 GB
Reading    simple rule                             = 44 s
           with the work for comparing all tokens  = about 7.6 minutes
```
So with this model and these GPUs, one such user does not fit, and the first word would take minutes. Services that offer it need three things: many more GPUs for one user, a model with a much smaller KV cache, and a strong [prompt cache](#prompt-caching), so that the long text is read only once.

There is also a limit inside the model. A model must know the **order** of the words, because "dog bites man" and "man bites dog" use the same words. So each token also carries its position. If the model never saw position 1,000,000 in training, it does not know how to use it, and the answers become bad. More memory alone does not help. The model must be trained for long texts.

## Models that think before they answer {must}
Reasoning models write hidden tokens first, often many more than the visible answer. Nothing about the machine changes, but your numbers do.

```text file="Example: the same question to two models"
                   Tokens in    Tokens out               Total    First visible word
Ordinary model       2,000      300                      11 s         0.15 s
Reasoning model      2,000      2,000 hidden + 300       85 s        74 s
```
Three things change for the design:

@steps
1. **Writing decides the number of GPUs.** Reading the prompt is only a small part now.
2. **The first token says nothing about the feeling.** The user waits 74 seconds for the first *visible* word.
3. **Each user holds more memory for longer.** The chat grows from 2,000 to 4,300 tokens during one answer.
@end

### What it costs, with numbers
```text file="1,000 requests per second, 2,000 tokens in"
                                        Reading    Writing    GPUs at 70% use
Ordinary model for everybody               53          63          662
Reasoning model for everybody              53         576        3,590
Reasoning only for the hardest 10%         53         114          955
```
For everybody, you need more than five times the GPUs. For only the hardest 10%, you need 44% more. So the most important part of such a system is not the model. It is the decision **which question gets it**.

| Who decides | Good | Bad |
|---|---|---|
| The user, with a button "think longer" | Clear and cheap | Many people press it always |
| A small model that sorts the questions | Works without the user | It is sometimes wrong, so measure how often |
| First the ordinary model, then the other if a check fails | Expensive only when needed | The user waits twice for hard questions |

Also set a limit for the hidden tokens, for example 4,000. Without it, one strange question can think for many minutes and hold its place in the batch.

@live The interviewer adds a reasoning model
I: Marketing wants the reasoning model for all users, from Monday.
Y: Then we need about 3,600 GPUs and we have 662. So it is not possible on Monday. I can offer it for 10% of the questions with about 300 more GPUs.
I: Which 10%?
Y: Questions with several steps: refunds with conditions, calculations, comparing contracts. "Where is my order?" does not get better by thinking. I would test both models on real questions and look for the groups where the answer really improves.
I: And what do users see for 74 seconds?
Y: Short messages about the progress, such as "Checking the refund rules". And a button "answer now", which stops the thinking.
N: The candidate turned a wish into a number, offered a smaller version, and thought about the person who waits.
@end

## What this means for a system {must}
| Fact | Design result |
|---|---|
| Length is unknown at arrival | You cannot plan exact capacity per request. Limit the maximum output |
| A request holds memory the whole time | Admit requests by memory, not only by count |
| Users see tokens as they are written | [Stream](#streaming), and measure the first token separately |
| Requests with the same start repeat the same work | [Cache the shared start](#prompt-caching) |

@say
"An LLM request has two phases. Prefill reads the whole prompt at once and is limited by compute. Decode writes one token per step, and each step reads all the weights, so it is limited by memory speed. That is why we batch many users into each decode step, and why I track time to first token and time per token separately."
@end

@warn Traps
- "The GPU is at 100%, so we are efficient." The usual utilization figure only says that *something* was running. One stream alone can show 100% while using a few percent of the calculation.
- "Long answers cost the same as long prompts." They do not. Writing a token costs far more GPU time than reading one. That is why the prices are different.
@end

## What goes wrong in production {must}
@story An invented incident: the answers that ended too early
A team changes the output limit from 1,000 to 300 tokens to save money. The tests are in English and they pass. A week later, support gets complaints from users who write in Hindi: the answers stop in the middle of a sentence. In the same week, a program that reads the model's JSON fails 4% of the time.
@end

Both problems have the same cause: `finish_reason` was `length`, and nobody looked at it. Here is what usually breaks around text generation:

| What users see | Likely cause | How you notice it | What you do |
|---|---|---|---|
| Answers stop in the middle | Output limit too low for this language or task | Share of `length` per language | Raise the limit there, or ask for a shorter answer |
| The same sentence again and again | The model is stuck in a loop, often at temperature 0 | Output length close to the limit, many repeated word groups | Stop when a group repeats many times, try again with a higher temperature |
| Broken JSON | Cut off, or nothing forces the format | Errors when reading the JSON | Force the format, see [Smaller and faster models](#smaller-faster), and check `finish_reason` |
| Different answers in each test run | Temperature above 0, or other requests in the batch | Compare two runs of the same version | Compare the meaning, and run each test several times |
| First word takes a minute | A reasoning model is thinking | Time to first *visible* word | Show progress, limit the thinking |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Unit for limits and plans | Tokens, not requests or characters | Time and memory follow tokens | Never |
| Output limit | Per task and per language | One limit cuts some languages too early | A new language is added |
| Temperature | 0 for facts and tools, higher for ideas | Fewer surprises | Answers sound too similar |
| Long documents | Search first, full text only if used again and again | Reading cost and missed facts | Models or prices change |
| Reasoning models | Only for hard tasks | More than seven times the output in our example | Quality of the ordinary model is not enough |

### Research and sources
@refs
1. Petrov et al., "Language Model Tokenizers Introduce Unfairness Between Languages", NeurIPS 2023. The authors translated the same text into many languages and counted the tokens with 17 tokenizers. In some cases one language needed up to 15 times more tokens than another, even with tokenizers made for many languages. What it means for you: users of some languages wait longer, pay more, and can put less text into a prompt. So plan the number of GPUs per language. [Paper](https://arxiv.org/abs/2305.15425)
2. Liu et al., "Lost in the Middle", TACL 2024. The authors gave models many documents, of which only one had the answer, and moved that document to different positions. The models did best when it was at the beginning or the end, and clearly worse when it was in the middle. The models are from 2023, and newer ones may do better, so test your own. What it means for you: put the most important text first or last. [Paper](https://arxiv.org/abs/2307.03172)
3. Meta, Llama 3.1 70B model settings, the source of the layer and weight figures above. [Model page](https://huggingface.co/meta-llama/Llama-3.1-70B)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The KV cache stores the answers to earlier questions, so repeated questions are free."
It stores the model's reading of tokens, never answers. A repeated question saves the reading, and the answer is still written token by token.
@end
@q "With temperature 0 I can test my application with exact text comparison."
Most outputs will match, but not all. The order of additions on the GPU depends on the batch, and a tiny difference can change one token and then everything after it. Compare meaning, or check facts and format.
@end
@q "Our prompts are short, so memory is not a topic for us."
The answer uses memory as well. A 50-token prompt with a 4,000-token answer holds 4,050 tokens at the end, 1.3 GB on this model.
@end
@q "Decode is slow because the GPU has to calculate a lot for each token."
It calculates very little for each token. It is slow because all weights must be read from memory in every step. This matters, because the cure is batching and not more calculation.
@end

@q "We doubled the context from 50,000 to 100,000 tokens, so reading takes twice as long."
More than twice. The part for the weights doubles, but the comparisons between tokens become four times as much. On our replica, 50,000 tokens take about 3.2 seconds and 100,000 about 8.6.
@end
@q "The model accepts 128,000 tokens, so I set the output limit to the maximum, to be safe."
One request that gets stuck in a loop then writes for more than an hour and holds its memory all the time. Set a limit that fits the task.
@end

## Check yourself {extra}
@q Why not run the whole prompt through decode, one token at a time?
It would work, but each pass reads all the weights for one token. A 2,000-token prompt would take 2,000 passes of about 9 ms, or 18 seconds. Prefill does it in one pass of about 90 ms, because the weights are read once and used for all 2,000 tokens.
@end
@q A user says the first word takes 3 seconds, but then text flows quickly. Where do you look?
At everything before decode: the queue, then prefill. Check the time spent waiting, the prompt length and whether the prompt cache was missed. Decode is healthy, so a faster decode would not help.
@end

@q The interviewer says: "You told me decode is limited by memory. So if I buy a GPU with twice the calculating speed and the same memory speed, what changes?"
Prefill becomes up to twice as fast, so first-token time falls for long prompts. Decode stays the same at normal batch sizes, because it waits for memory. So this GPU is good for long prompts with short answers, such as sorting documents. It is a bad choice for a chat service with long answers.
@end
@q Two users send the same 2,000-token document with different questions. The questions come before the document. Can the document's work be shared?
No. Each token's keys and values depend on everything before it, and the questions differ. Put the document first and the question last. Then the first 2,000 tokens are identical and the work can be shared.
@end
