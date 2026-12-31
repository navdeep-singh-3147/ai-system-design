group: Concepts: serving
title: Smaller and faster models
lead: Four ways to get more out of the same GPUs: fewer bits, a smaller KV cache, guessing ahead, and forcing the format. What each one gives, and what you pay for it.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [1](#case-inference), [10](#case-search).

<!--/use-->

## The question behind this page
Your service needs 662 GPUs. The interviewer asks: "Can you do it with fewer, without a worse answer?" There are four well-known tricks. Each one helps with a different limit. If you use the wrong one, nothing gets faster, and sometimes it gets slower.

@html
<div id="lvUI"></div>
@end

@flow First find the limit, then choose the trick. Click a box.
col: q|What is the limit?|look first|bx|Measure where the time goes and how full the memory is. Never start with a trick.
col: a|Memory speed|slow writing|b|Every step reads all weights and all notes. ;; b|Memory size|too few users fit|a|The notes of all users do not fit. ;; c|One user, half-empty GPU|low traffic|t|The GPU has free calculating time. ;; d|Output cannot be used|broken JSON|r|The answer is fine for a person, but a program cannot read it.
col: a2|Fewer bits|quantization|b|Store each weight in 8 bits and not 16. Half as much to read. ;; b2|Smaller KV cache|other attention|a|A model whose notes are smaller, or notes in 8 bits. ;; c2|Guess ahead|speculative decoding|t|A small model guesses, the large one checks several words at once. ;; d2|Force the format|constrained decoding|r|Only words that fit the format can be chosen.
edge: q>a, q>b, q>c, q>d, a>a2, b>b2, c>c2, d>d2
@end

## Trick 1: fewer bits {must}
A weight is a number, such as 0.8134. With 16 bits you can store it quite exactly. With 8 bits there are only 256 different values, so you store the closest one. This is called **quantization**.

```text file="Four weights in 8 bits. The largest is 1.27, so one step = 1.27 / 127 = 0.01"
Weight                     0.8134    -0.2711     0.0042    -1.2700
Stored as a whole number       81        -27          0       -127
Read back                  0.81      -0.27       0.00      -1.27
Error                      0.0034     0.0011     0.0042     0.0000
```
Each number is a little wrong, but never by more than half a step. The errors are small, some go up and some go down, and the model hardly notices.

**One large number is the problem.** If one weight in the group is 12.7, one step becomes 0.1. Then 0.8134 is stored as 0.8, and 0.0042 and 0.04 both become 0. That is why each small group of weights gets its own step size, and why good tools look for these large numbers first.

### Three ways to make the small numbers
| Way | How it works | Time | Use it for |
|---|---|---|---|
| Simple rounding | Each number becomes the closest small one | Minutes | 8 bits. It is usually enough |
| Rounding with examples | Some hundred real texts go through the model. The tool sees which weights matter most, and rounds these more carefully. GPTQ and AWQ work like this | Hours | 4 bits |
| Training with small numbers | The model is trained a little more, while it already uses the small numbers | Days, many GPUs | When the other two lose too much |

For the second way, the examples decide a lot. If they are all English chats, the tool protects what English chats need. Code and Hindi then lose more. So use texts from your own service, from every group.

### What it changes for our service
| Format | Weights | Reading, replicas | Writing, replicas | GPUs in total |
|---|---|---|---|---|
| 16-bit | 140 GB | 106 | 90 | 1,122 |
| **8-bit, weights and calculation** | 70 GB | 53 | 63 | **662** |
| 4-bit weights, 16-bit calculation | 35 GB | 106 | 49 | 888 |

The last row surprises many people. **4 bits are smaller, but here they need more GPUs than 8 bits.** Why?

@steps
1. Writing gets faster, because there is less to read from memory: 49 replicas and not 63.
2. But the GPU cannot calculate with 4-bit weights here. It turns them back into 16-bit numbers first. So it calculates at 16-bit speed, which is half of the 8-bit speed.
3. Reading prompts is limited by calculation. So reading needs 106 replicas again.
4. Our traffic has long prompts and short answers. We lose more than we win.
@end

For one user on one small machine, 4 bits are often the best choice, because then only memory speed and memory size count. For a busy service with long prompts, take 8 bits. A large study found the same pattern, see reference 1.

@live The interviewer pushes on the bits
I: If 8 bits are good, why not 4 for everything?
Y: It depends on what limits us. 4 bits help with memory. Our reading is limited by calculation, and that does not get faster with 4-bit weights. For our traffic I get 888 GPUs and not 662.
I: And for a laptop?
Y: There I would take 4 bits. One user, little memory, short prompts. The model fits, and each word needs less time.
I: How do you know that the answers are still good?
Y: I do not know it from the number of bits. I test it with our own questions, and I look at the difficult groups separately: code, long calculations, small languages. They get worse first.
N: The answer changed with the situation, and each time for the same reason: which limit do we have? Then the candidate raised the question of quality without being asked for a number they do not know.
@end

## How to test that the small model is still good {must}
"We tried it, and it looked fine" is not a test. Here is one that you can defend.

@steps
1. **Take real questions**, from every group of users that matters: languages, code, long documents, tool calls.
2. **Ask both versions the same questions**, with temperature 0.
3. **Look only at the questions where the results are different.** If both are right, or both are wrong, you learn nothing about the change.
4. **Compare the losses with the wins.** 30 lost and 28 won is chance. 60 lost and 20 won is real.
5. **Decide per group, not in total.** One group can break while the total looks fine.
6. **Release to 1% of the users first**, and watch how often they ask again or call a person.
@end

```text file="Example result, invented: 2,000 questions"
Group                 Questions    16-bit right    8-bit right    Lost / won
English support          1,000         91.0%          90.8%          21 / 19
Hindi support              400         86.0%          85.5%          14 / 12
Code                       300         74.0%          73.7%          11 / 10
Long calculations          300         68.0%          62.0%          27 /  9      <- a real loss
Total                    2,000         84.0%          82.9%          73 / 50
```
In total you see one point, and somebody will say "that is nothing". But long calculations lose six points. The solution can be small: keep the 16-bit model for this group, and send everything else to the 8-bit model.

**How many questions do you need?** With 1,000 separate questions for each version, you can only trust differences of more than about 2.6 points. To see a difference of one point, you need about 7,000. That is why step 3 is so useful: comparing the *same* questions needs far fewer.

## Trick 2: a smaller KV cache {must}
The notes of all users fill the memory. How large the notes are is decided when the model is **built**. You cannot change it later. But you can choose the model.

In attention, each layer has many "heads". Each head looks for something different in the text. The question is: how many heads have their own notes?

| Design | How it works | Notes per token, 70B model | Users in 208 GB |
|---|---|---|---|
| Each head has its own notes | 64 heads, 64 sets of notes | 2.62 MB | 37 |
| **Groups share notes** (grouped-query attention) | 64 heads, 8 sets | 0.33 MB | 295 |
| All heads share one set | 64 heads, 1 set | 0.04 MB | 2,360, but quality can suffer |
| Store a short summary of the notes (latent attention) | The full notes are calculated from it when needed | Small, depends on the model | Many, and more calculation per step |

Llama 3.1 uses the second one. If it used the first, our 166 replicas would not have enough memory for their users, and we would plan with completely different numbers. So in an interview, always ask: "How many KV heads does the model have?" It changes the answer by a factor of eight.

### Ways that work with a finished model
| What you do | You get | You pay |
|---|---|---|
| Store the notes in 8 bits | Half the size | A quality test. Long texts are the difficult case |
| Keep only the last part of the text (sliding window) | A fixed limit per user | The model forgets the beginning |
| Move the notes of waiting users to CPU memory | Room for active users | Time to bring them back, see [Prompt caching](#prompt-caching) |
| Shorten old messages into a summary | Less to store and to read | Details are gone |

@live The interviewer gives you two models
I: Two models are equally good. Model A has 70 billion weights and 8 KV heads. Model B has 40 billion weights and 40 KV heads. Which one is cheaper for us?
Y: I cannot say from the size. I need the layers and the size of each head. Let me assume 60 layers and 128 numbers per head for B.
I: Fine.
Y: Then B needs 2 x 60 x 40 x 128 x 2 bytes, about 1.2 MB per token. That is almost four times more than A. With 96 users of 2,150 tokens, B holds about 250 GB of notes, and each step must read them. A holds 68.
I: So?
Y: Per step, A reads 138 GB and B reads 294. B is the smaller model, but it writes about half as fast, and it does not fit into our 4 GPUs with 96 users. For long chats I take A. For very short prompts, B can win.
N: "Smaller model" was the trap. The candidate asked for the missing numbers, calculated both parts, and said when the answer would change.
@end

## Trick 3: guess ahead {must}
Writing is slow because each token reads all the weights once. **Speculative decoding** checks several tokens in one reading.

@steps
1. A small, fast model, the **draft model**, guesses the next 4 tokens.
2. The large model reads all 4 guesses in **one** step. For each place, it says what it would have written.
3. We accept the guesses from the left, until the first wrong one. There we take the word of the large model.
@end

```text file="Three rounds of one sentence"
            Guess of the small model     Large model          New tokens
Round 1     Your  order  is  on          all right, + "its"        5
Round 2     way  and  will  be           3 right,   + "arrive"     4
Round 3     in  ten  minutes  .          1 right,   + "25"         2

11 tokens with 3 readings of the weights. Without guessing: 11 readings.
```
Is the text worse? No. The large model has the last word at every place. With temperature above 0 there is a special rule for accepting, and it gives exactly the same chances as the large model alone.

Look at round 3. "In ten minutes" is easy to guess, but the *real* number comes from the order system. Easy words are guessed, and hard words come from the large model. This is why it works.

### When it helps, and when it hurts
If each guess is right with 70%, four guesses give 2.8 tokens per round on average. Now compare a quiet night with a full evening:

| | One user at night | 96 users at dinner |
|---|---|---|
| Normal: time per token | 11.8 ms | 20 ms |
| The draft model guesses 4 tokens | 8 ms | 22 ms |
| The large model checks them | 12 ms | 41 ms |
| Tokens per round and user | 2.8 | 2.8 |
| **With guessing: time per token** | **7 ms, much faster** | **23 ms, slower** |

At night, the GPU mostly waits for its memory, so checking four more tokens costs almost nothing. At dinner, checking 96 x 5 tokens is real work, and the same calculating time is needed to read new prompts. So the trick that saves time at night costs time in the evening.

| Right guesses | Tokens per round | One user | 96 users |
|---|---|---|---|
| 50% | 1.9 | 10 ms | 32 ms, much slower |
| 70% | 2.8 | 7 ms | 23 ms, a little slower |
| 90% | 4.1 | 5 ms | 15 ms, faster |

All times come from the simple formulas of this site, with an 8B draft model on the same four GPUs. Measure your own. **What we do:** switch it on when fewer than about 20 users are in the batch, and measure how many guesses are right for each kind of task. Code and copied text are easy to guess. Poems are not.

@alt
- **Guess without a second model.** Look in the prompt: if the last three words also appear there, guess what came after them. It costs nothing, and it is very good when the answer repeats parts of a document, such as editing code.
- **Extra outputs on the large model.** The model is trained to guess several places at once. No second model to run, but it needs training for each model.
- **Just use the small model.** If the draft model is right 90% of the time, maybe it is good enough for these questions alone.
@end

@live The interviewer pushes on guessing
I: The blog says it is three times faster. So we need a third of the GPUs?
Y: No. That result is for text written for one user or a few users. Our number of GPUs is decided at dinner time, with full batches. There it helps little, or it hurts.
I: Then why build it at all?
Y: For customers who pay for speed, for example live coding. I give them small batches on their own replicas, and there it works well.
I: How would you notice that it hurts?
Y: Two numbers: right guesses per round, and tokens per second for the whole replica with it on and off. If the replica writes less in total, the engine switches it off by itself.
N: "Faster for one user" and "cheaper for everybody" are two different things. This question tests only that.
@end

## Trick 4: force the format {must}
Programs need exact formats. You can ask the model nicely: "Answer only in JSON." It works most of the time. With 100,000 answers a day, "most of the time" means many broken ones.

**Constrained decoding** makes it certain. Before each token, the engine checks which tokens fit the format at this place. All others get the chance zero.

```text file="Two fields: status is late or on_time, and minutes is a whole number"
Written so far                 Allowed next         The model wanted    Written
(nothing)                      {                    Sure                {
{                              "status"             "status"            "status"
{"status":                     "late", "on_time"    "delayed"           "late"
{"status":"late","minutes":    a digit              25                  25
{"status":"late","minutes":25  a digit or }         }                   }
```

```json file="Before: only a friendly request in the prompt"
Sure! Here is the status of your order:
{"status": "delayed", "minutes": "about 25"}
```
```json file="After: the format is forced"
{"status": "late", "minutes": 25}
```

It is certain about the **form**. It is not certain about the **content**:

| It guarantees | It does not guarantee |
|---|---|
| The JSON can be read | That 25 minutes is true |
| All fields are there | That the model knew the answer |
| Only allowed values appear | That "late" is the right one of the two |
| - | A complete answer, if the output limit cuts it off |

**The trap: no way to say "I do not know".** If only "late" and "on_time" are allowed, the model must choose one, even without any information. So always add a value such as "unknown". This one word prevents many wrong answers.

**Let it think first.** For difficult tasks, a strict format can make the answer worse, because the model must write the result before it has thought about it. Two solutions: put a free text field *before* the result, or let the model answer freely first and turn that into JSON in a second, cheap call.

```json file="The order of the fields matters"
{
  "reason": "The rider left at 19:40 and the normal time is 20 minutes. It is now 20:25.",
  "status": "late",
  "minutes": 25
}
```

**What does it cost?** The check needs a little time for each token and user. Good engines prepare most of it before, while the GPU is working, so you do not feel it. But a new, very large format can take noticeable time to prepare for its first request. So keep prepared formats, and limit how large a customer's format may be.

@live The interviewer pushes on formats
I: With forced JSON, we can remove all our checks behind the model.
Y: The check "can I read it?", yes, except when the answer was cut off. The check "is it true?", no. If the model writes order number 4711 and that order does not exist, the format is perfect and the content is wrong.
I: So what do you still check?
Y: Three things: that the answer is complete, that ids really exist, and that values make sense. A delay of 9,000 minutes is valid JSON.
I: And if a check fails?
Y: I ask the model once more and tell it what was wrong. If it fails again, a person or a safe default takes over. Never more than one repeat, because each one costs time and money.
N: Form and content are different promises. Candidates who mix them build systems that fail with perfect JSON.
@end

## Another way: train a small model for your task {must}
All four tricks keep the same model. You can also teach a small model to do *one* job as well as the large one. This is called **distillation**.

@steps
1. Take 50,000 real questions of one task, for example "which department gets this email?".
2. Let the large model answer them. Check a part by hand, and remove wrong answers.
3. Train an 8B model on these questions and answers.
4. Compare both models on new questions, per group, with the test from above.
5. Send the task to the small model. When it is not sure, the large model gets the question.
@end

```text file="Before and after, one task with 200 requests per second, 1,000 new tokens in, 20 out"
70B model    reading 8.8 replicas + writing 0.8    /0.7  = 14 replicas x 4 GPUs = 55 GPUs
 8B model    about 9 times less work                     =  6 GPUs or a few more for failures
```
That is a much larger saving than 8 bits. But it works only for a **narrow** task that stays the same. If the task changes, you must train again, and somebody must own this. Also check the license of the large model: some do not allow it.

## One model, many special versions {extra}
200 customers each want their own style or knowledge. 200 full copies would need 14,000 GB. With **LoRA**, each customer gets only a small addition to the same model.

```text file="Size of one addition for the 70B model"
A small table beside each of the four attention tables, in all 80 layers    65 million numbers = 131 MB
200 customers                                                               26 GB, and not 14,000 GB
```

| Step | What happens |
|---|---|
| Request arrives | It names the customer, so the router knows which addition is needed |
| Router | Prefers a replica that already has this addition in GPU memory |
| Not there | It is loaded from CPU memory in a few milliseconds, or from disk in less than a second |
| In the batch | Users of different customers are in one batch. The large model is read once for all, and each user adds their own small part |

**What you give up.** Each step becomes a little slower. The prompt cache cannot be shared between customers, because the notes are different with each addition. And you must test 200 versions when the base model changes. So first ask whether a good system prompt is enough. Often it is.

@live The interviewer pushes on special models
I: A customer wants a model that knows their products. Do you train an addition?
Y: Not for facts. Prices and products change every week, and I would have to train every week. I would search in their catalogue and put the result into the prompt.
I: Then when do you train?
Y: For behavior that does not change: their tone, their report format, their special words. If a system prompt with a few examples does it, I do not train at all.
I: And if they want full speed, in a narrow task with millions of requests a day?
Y: Then I train a small model only for this task. That is the case where it saves the most money.
N: Facts go into the prompt, behavior into training, and high volume into a small model. Three cases, three tools.
@end

## Which trick first? {must}
| Order | Trick | Work for you | Typical gain in our service | Risk |
|---|---|---|---|---|
| 1 | 8-bit weights | Small, tools exist | 1,122 GPUs become 662 | Test the quality |
| 2 | A model with few KV heads | A new choice of model | More users in the same memory | Everything must be tested again |
| 3 | Forced format | Small | No broken JSON, fewer repeats | Add "unknown", let it think first |
| 4 | Guess ahead | Medium | Faster text at low load | Slower at full load |
| 5 | A small model for one narrow task | Large, needs training | 55 GPUs become about 6 for that task | Train again when the task changes |
| 6 | 4-bit weights | Small | Good for single users and small machines | More quality loss, slower reading |

@say
"I first look at what limits us. For a busy service with long prompts, 8-bit weights help both reading and writing, so I start there and test the quality per group of users. I choose a model with few KV heads, because that decides how many users fit. Speculative decoding I only switch on when the batch is small. And for programs I force the format, but I still check the content."
@end

## What goes wrong in production {must}
@story An invented incident: cheaper, and nobody noticed
A team changes from 16 to 4 bits. The total quality falls by only half a point, and the bill gets smaller. Everybody is happy. Six weeks later the finance team finds wrong totals in 3% of the invoices that the model reads.
@end

What had happened? Reading invoices was 2% of the traffic. It had its own line in no report. The numbers in long tables were a little more often wrong, and the format was forced, so every wrong invoice looked perfect.

Three things would have shown it on the first day: a test group for each important task, a simple check that the lines add up to the total, and 1% of the traffic running on the old model to compare.

| What you see | Likely cause | What you do |
|---|---|---|
| Total quality fine, one task worse | The small model lost something rare | Test per task, and keep the large format for this one |
| Faster at night, slower in the evening | Speculative decoding with full batches | Switch it off above a limit |
| Perfect JSON, wrong values | The format has no "unknown" | Add it, and check the values |
| First answer of a new customer is slow | Their format is prepared for the first time | Prepare it when it is saved, not when it is used |
| Quality falls after an engine update | New rounding, or another way to store the notes | Run the quality test for every engine version too |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Number format | 8 bits for weights and calculation | Helps reading *and* writing | One group fails the test |
| Model | Few KV heads | Decides the number of users | Chats are always short |
| Guessing | Only for small batches | At full load it costs calculating time | More than about 80% of guesses are right |
| Format | Forced, with "unknown" and a reason first | Programs need certainty | The task is free text |
| Quality test | Same questions, per group | A total hides broken groups | Never |

### Research and sources
@refs
1. Kurtic et al., "Give Me BF16 or Give Me Death?", ACL 2025. The authors tested 8-bit and 4-bit versions of all Llama 3.1 sizes, with more than 500,000 single tests. 8-bit floating point showed practically no loss. 8-bit whole numbers lost about 1 to 3% when set up well, and 4-bit weights were better than expected. For speed, 4 bits were the cheapest when requests came one by one, and 8 bits were best for busy servers with continuous batching. What it means for you: the traffic decides the format, not only the quality. [Paper](https://arxiv.org/abs/2411.02355)
2. Ainslie et al., "GQA", EMNLP 2023. The authors took finished models with separate notes for each head and trained them a little more, so that groups of heads share their notes. This needed about 5% of the original training. Quality stayed close to the original, and speed came close to the version with one shared set. What it means for you: this is why many models today have few KV heads. [Paper](https://arxiv.org/abs/2305.13245)
3. DeepSeek-AI, "DeepSeek-V2", 2024. The authors store a short summary and calculate the notes from it. Compared with their earlier 67B model, the KV cache became 93.3% smaller. Other parts of the model changed too, so not everything comes from this idea. What it means for you: the size of the notes can differ a lot between models of similar quality. [Paper](https://arxiv.org/abs/2405.04434)
4. Leviathan, Kalman and Matias, "Fast Inference from Transformers via Speculative Decoding", ICML 2023. The authors tested T5-XXL with much smaller draft models. Writing was 2 to 3 times faster, with the same output. What it means for you: free calculating time is real, and you can use it without new training. The gain at full batches is a different question. [Paper](https://arxiv.org/abs/2211.17192)
5. Dong et al., "XGrammar", 2024. The authors prepare most of the format check before writing starts, and do the rest while the GPU is working. Their check was up to 100 times faster than earlier tools, and the whole system had almost no extra delay. What it means for you: speed is no longer a reason against forced formats. [Paper](https://arxiv.org/abs/2411.15100)
6. Tam et al., "Let Me Speak Freely?", EMNLP 2024. The authors gave models the same tasks with free text and with strict formats. In tasks that need several steps of thinking, strict formats made the results clearly worse. The models are from 2024. What it means for you: let the model think in free text first. [Paper](https://arxiv.org/abs/2408.02442)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "4 bits are half of 8 bits, so we need half the GPUs."
Only reading the weights from memory gets faster. The KV cache stays the same, and prompts are read at the slower 16-bit speed. In our service, the number of GPUs goes up from 662 to 888.
@end
@q "Speculative decoding makes the text faster, so we switch it on for everybody."
With full batches, checking the guesses takes calculating time away from other users. In our example the text becomes slower. Switch it on only for small batches.
@end
@q "The output is valid JSON, so the data is correct."
The form is correct. The content can still be invented. Check ids, sums and ranges.
@end
@q "The new version loses only half a point in total, so we can release it."
Look at each group. A task with 2% of the traffic can lose 20 points, and the total moves by less than half a point.
@end
@q "The model with 40 billion weights is cheaper than the one with 70 billion."
Not always. With many users and long chats, the KV cache is read in every step too. Count both parts.
@end

## Check yourself {extra}
@q You have one GPU with 24 GB and one user. Which tricks do you use for a model with 30 billion weights?
In 8 bits it needs 30 GB and does not fit. In 4 bits it needs about 15 GB, and there is room for the notes. With one user there is a lot of free calculating time, so guessing ahead helps too. This is the opposite of the busy service.
@end
@q Your draft model is right in 60% of the cases. How many tokens do you get per round with 4 guesses?
1 + 0.6 + 0.36 + 0.22 + 0.13 = 2.3 tokens. The 1 is the token of the large model, which you always get. For each guess to count, all guesses before it must be right.
@end
@q A customer sends a JSON format with 5,000 lines for each request. What do you do?
Set a limit for the size, and prepare each format once and keep it. If the format is different in every request, the preparation is repeated each time, and one customer can slow down the others. So count the preparation time in their limits as well.
@end
