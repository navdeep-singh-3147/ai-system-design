group: Concepts: inside the model
title: Model families
lead: Encoder or decoder, dense or experts, attention or Mamba. What the names mean, what each design buys, and how to read the settings of a new model in two minutes.
---
## The question behind this page
Every week a new model appears: "a 420B mixture of experts with 24B active, hybrid linear attention and latent KV". An interviewer may ask: "What does this mean for our servers?" You cannot know every model. But there are only a few building blocks, and each one saves something and costs something.

@html
<div id="lvUI"></div>
@end

## Encoder, decoder, or both? {must}
| Family | Who may look at whom | Trained by | Good for | Example |
|---|---|---|---|---|
| **Encoder** | Every token sees all others, before and after | Filling gaps: "The [?] sat on the mat" | Understanding: classify, search, compare | BERT, embedding models, rerankers |
| **Decoder** | Only earlier tokens | Predicting the next token | Writing, and with prompts almost everything | GPT, Llama, Claude, Qwen |
| **Both** | The encoder reads all, the decoder writes and looks into it | Repairing damaged text | Translation, speech to text | T5, Whisper |

**Why did decoders win?** One simple task fits all text on the internet, every position is an exercise, and a new task needs only a new prompt. An encoder needs a new training for each task.

**When is an encoder still the better answer?** When you must *classify* a lot. This is a good way to show practical sense:

```text file="Sort 50 million messages a day into 12 topics"
Small decoder, 8B       200 tokens in, 5 out       some GPUs, all day
Encoder, 300 million    one pass, no writing       one GPU, a part of the day, and a real probability for each topic
```

@live The interviewer asks a "why not" question
I: Why not use BERT to write text?
Y: It learned to use the words on *both* sides. When it writes, the right side does not exist yet. You can force it, but it was never trained for it.
I: And why not use GPT for embeddings?
Y: You can, and many good embedding models today are decoders with extra training. The problem is that the first words of a sentence have not seen the last ones. So one takes the vector of the *last* token, which has seen everything, and trains it with pairs of similar texts. See [Training embedding models](#embedding-training).
N: Both answers come from one fact: who may look at whom.
@end

## Making the KV cache smaller {must}
The [KV cache](#kv-batching) limits how many users fit on a GPU and how long a text can be. So most changes in the last years are about it.

```text file="KV cache for one token of a 70B model, 16-bit numbers"
Every head has its own keys and values (64 sets)        2.6 MB
Groups of heads share them (8 sets), GQA                0.33 MB        8 times smaller. This is Llama 3.1 70B
All heads share one set, MQA                            0.04 MB        64 times smaller, some quality is lost
Latent (MLA), DeepSeek-V3, other model with 671B        0.07 MB        only a short summary is stored
```

| Method | Idea | You pay with |
|---|---|---|
| **GQA** (grouped-query) | Several heads use the same notes | A little quality |
| **MLA** (latent) | Store a short form of the notes, and unfold it when needed | More calculation, more complicated |
| **Sliding window** | Look only at the last 4,000 tokens in most layers | Far text is only seen through some other layers |
| **Sparse attention** | A small, fast part chooses the 2,000 most important earlier tokens, and only these are read | The choice can miss something |

In a list of 110 open models from December 2026, about two thirds used GQA, mostly the smaller ones. Among the largest ones, with 500B and more weights, two thirds used MLA.

### How MLA works
GQA throws away keys and values. **MLA** (multi-head latent attention) stores all of them, but in a short form:

```text file="Two numbers for each token: what is stored, and what is used"
GQA     store the keys and values of 8 groups                     8 x 128 x 2     = 2,048 numbers
MLA     store ONE short vector for keys and values together                  512  + 64 for the position = 576 numbers
        when needed, two tables unfold the 512 numbers into the keys and values of all 128 heads
```
(The MLA numbers are from DeepSeek-V3.) The trick is the same as in [LoRA](#lora): a large table can often be written as two thin ones. The position is stored separately, because the rotation cannot be put into the short form. **You pay with calculation:** the unfolding happens again at each step. On modern GPUs this is a good trade, because writing is limited by reading memory and not by calculation.

@why
**Which one would you choose for your own server?** You do not choose it. It is fixed in the model. But it decides how many users fit, so read it *before* you choose the model. Two models with the same size and the same quality can differ by a factor of five in KV memory.
@end

## Dense, or a mixture of experts? {must}
In a **dense** model, every token uses all weights. In a **mixture of experts (MoE)**, each block has many feed-forward parts, and a small router chooses a few for each token.

```text file="DeepSeek-V3 as an example"
All weights           671 billion          this must fit into memory
Used for each token    37 billion          this decides the speed
Experts               256 in each block, 8 are chosen, and 1 is always used
```

| | Dense 70B | MoE with 671B, 37B active |
|---|---|---|
| Memory for the weights, 8 bits | 70 GB | 671 GB |
| Calculation for each token | 70B | 37B |
| Knowledge | Less | More |
| With few users | Fine | Wasteful: a whole server for one person |
| Fine-tuning | Simple | Difficult, the router can lose its balance |

So the rule: **MoE saves calculation and costs memory.** For a service with thousands of users it is excellent. For a laptop with one user, it is good only if the memory is large. How it is divided over GPUs is on [Models across many GPUs](#multi-gpu).

@live The interviewer pushes on experts
I: Are the experts specialists, one for law, one for medicine?
Y: That is what the name suggests, but it is mostly not true. If you look inside, experts often specialize in kinds of tokens: numbers, punctuation, parts of code. Nobody assigned topics. The router learned what was useful.
I: What stops the router from always sending everything to the same expert?
Y: At the start, one expert is a little better by chance, gets more tokens, learns more and becomes even better. So training needs a balance. Either a penalty if the shares are uneven, or, as in DeepSeek-V3, a small correction that makes overloaded experts less attractive. Without this, you pay for 256 experts and use ten.
I: I run it with one user. Why is it slow?
Y: The time goes into reading weights from memory. With many users, each expert that is read serves many tokens. With one user, I read 8 experts in each block for a single token.
N: The first answer removes a myth. This is a question where a wrong but pretty answer is very common.
@end

### One token through the experts
```text file="A block with 8 experts, 2 are chosen. The token is ' therefore'"
1  The router multiplies the token's vector with a small table and gets 8 scores
   expert       1     2     3     4     5     6     7     8
   score       0.2  -1.1   2.4   0.1  -0.3   1.6  -2.0   0.4
2  The two best: 3 and 6. Softmax over these two: 69% and 31%
3  Both calculate their result. The token gets 0.69 x result(3) + 0.31 x result(6)
4  The other six do nothing for this token
```
Now think of a batch with 1,000 tokens. Each expert gets its own pile: perhaps 180 tokens for expert 3 and 90 for expert 7. The GPU that holds expert 3 works twice as long, and all others wait. **The slowest expert decides the speed.** That is why balance matters not only for learning but also for the bill.

```text file="What the pile looks like for one user and for many (256 experts, 8 chosen for each token)"
1 user       1 token in a step         8 experts are read for 1 token               very wasteful
50 users     50 tokens                 400 places for 256 experts: 1.6 each
2,000 users  2,000 tokens              62 tokens for each expert                     now reading them is worth it
```
This is why the providers with the most users like MoE, and why the same model is disappointing on your own server with 20 users.

| Design question | Older choice | Common in 2026 |
|---|---|---|
| How many experts? | 8 large ones | Hundreds of small ones: finer choice, better balance |
| Is anything shared? | No | One expert that is always used, for general knowledge |
| How is balance reached? | A penalty in the loss | A correction of the scores without a penalty |
| Capacity limit | Tokens over the limit were dropped | Avoided, because dropped tokens hurt quality |

## Without attention: Mamba and hybrids {must}
Attention keeps notes about *every* earlier token. A **state space model**, such as Mamba, keeps one notebook of fixed size and updates it with each token.

| | Attention | State space model (Mamba) |
|---|---|---|
| Memory per user | Grows with each token | Always the same |
| Time for token 100,000 | More than for token 100 | The same |
| Exact words from far back | Very good, all notes are there | Weak, the notebook had to forget something |
| Example for the weakness | - | "What was the order number in the third message?" |

So researchers combine both. In a **hybrid**, most blocks are the cheap kind, and every fourth or tenth block is normal attention, for the exact words. **Linear attention** follows the same idea with another formula: a fixed-size summary of the past. In 2026, many open models are hybrids, some of them very large. So the question "is attention dead?" has the answer: no, but it is used more rarely.

```text file="KV memory for one user with 100,000 tokens (a 70B-like model, 80 blocks)"
Attention in all 80 blocks            33 GB
Attention in 20 blocks, 60 linear      8 GB + a small fixed amount
```

### Why a fixed memory must forget
Attention keeps a note for each token. A state space model has one state with a fixed size, for example 16 numbers for each of 4,096 channels. After each token, the state is updated: *new state = a part of the old state + something from the new token*.

```text file="Follow one fact: 'order 7731', then 2,000 other tokens (keeping 99.9% or 99% at each step)"
Keep 99.9% at each token      after 2,000 tokens: 0.999^2000 = 13.5% of the signal is left
Keep 99% at each token        after 2,000 tokens: 0.99^2000  = 0.0000002%         gone
```
Mamba's idea is that the part which is kept *depends on the token*. For "7731" it can decide: keep this. For "um, well" it can decide: do not store this at all. That is why it is called **selective**. But the size stays fixed. If you ask for all 40 order numbers of a long chat, something must be missing.

So hybrids use a division of work: cheap blocks carry the general meaning, and a few attention blocks can still look up the exact token. A practical test before you use one: take a text with 30 names and numbers, and ask for number 7, 15 and 28.

## Models that write differently {extra}
**Diffusion language models** do not write from left to right. They begin with an answer full of gaps and fill the gaps in several rounds, many at the same time. This can be faster, because one round writes many tokens. The quality for long and exact texts is still being developed. Know the idea, and say that it is not standard.

**Several tokens at once.** Some models have a small extra part that guesses the next two or three tokens (multi-token prediction). In training, this gives more signal. In production, the guesses are used for [speculative decoding](#smaller-faster).

## From the model to your servers: a complete example {must}
The interviewer says: "Model X is out. 420B weights, 24B active, MLA. We have 300 users at the same time with 8,000 tokens each. What do we need?"

```text file="Step by step, 8-bit weights"
1  Memory for weights      420 GB
2  KV cache                0.07 MB x 8,000 tokens x 300 users                    = 168 GB
3  Together                588 GB + 10% for the rest                              = 650 GB
4  GPUs with 80 GB         650 / 72 usable                                        = 10  -> take 16 (two servers)
5  Speed for one user      memory reading: 24 GB active + KV of all users in the step ...
                           with 16 GPUs at 3.3 TB/s this is some milliseconds, so fast enough
6  Compare: dense 70B      70 GB + 0.33 MB x 8,000 x 300 = 792 GB KV              = 862 GB: 12 GPUs, also 16
```
Look at line 6. The *smaller* dense model needs *more* memory in total, because its KV cache is almost five times larger. For many users with long texts, the attention type matters more than the number of weights.

@live The interviewer turns the question around
I: Same model, but only 5 users.
Y: Then the KV cache is 3 GB, and the weights are still 420 GB. I would pay two servers for five people. I would take a dense model of 30 to 70 billion, or use an API.
I: And 300 users, but with 500 tokens each?
Y: The KV cache falls to 10 GB. Now the weights decide, and the dense model needs one or two GPUs. The MoE is only better if its quality is clearly higher and I need it.
I: What do you check that does not stand in the settings file?
Y: Three things. Does my engine support this kind of attention, and is it fast there? How good is it at my own tasks in 8 bits? And the license. A model that I may not use for my product has an infinite price.
N: The same model is right or wrong depending on users and length. The candidate changed the answer when the numbers changed.
@end

## Read a new model in two minutes {must}
Every open model has a settings file. These eight lines tell you almost everything for a design:

```json file="config.json of Llama 3.1 8B (shortened, comments added in the table below)"
{
  "hidden_size": 4096,
  "num_hidden_layers": 32,
  "num_attention_heads": 32,
  "num_key_value_heads": 8,
  "intermediate_size": 14336,
  "vocab_size": 128256,
  "max_position_embeddings": 131072,
  "rope_scaling": {"rope_type": "llama3", "factor": 8.0}
}
```
| Line | What you read from it |
|---|---|
| hidden_size, layers | The size of the model |
| 32 heads, 8 key-value heads | GQA, KV cache 4 times smaller |
| intermediate_size | 3.5 times the hidden size: a normal dense model. MoE models have lines with "experts" |
| rope_scaling, factor 8 | The window was made much longer than in the original training (8,192 tokens). Test long texts |

```text file="KV cache from the same lines"
2 x layers x key-value heads x (hidden_size / heads) x bytes
2 x 32 x 8 x 128 x 2 = 131,072 bytes = 0.13 MB for each token
100 users with 4,000 tokens = 52 GB
```

## What goes wrong in production {must}
@story An invented incident: the cheap model that needed a second server
A team replaces a dense 70B model by an MoE with "only 24B active". They expect a third of the cost. But the weights are 420 GB and do not fit on their server with 8 GPUs of 48 GB. They rent larger machines, and with 15 users the cost for each answer doubles.
@end

They had looked at the active weights, which decide speed, and forgot the total, which decides memory. After they moved all six internal products to the same MoE model, it had 400 users at the same time, and *then* it was cheaper.

| What you see | Likely cause | What you do |
|---|---|---|
| MoE is slow with few users | Each expert is read for one token | Put more products on it, or use a small dense model |
| A hybrid forgets exact names | Too few attention blocks | Test exact quotes, repeat important data at the end |
| The engine does not start | A new kind of block | Check support *before* you choose the model |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Classify millions of texts | An encoder | One pass, a real probability | The classes change every week |
| Many users, high quality | MoE | More knowledge for the same work | Under about 50 users at once |
| One customer server, few users | Dense, small | Less memory | - |
| Very long texts | Hybrid or MLA | Small KV memory | Exact quotes from far back are needed |

@say
"Almost all chat models are decoders: each token sees only earlier ones. The differences are in three places. The KV cache: groups of heads share keys and values, or a short latent form is stored. The feed-forward part: dense, or many experts, where the total weights decide memory and the active ones decide speed. And the attention itself: hybrids replace most of it by blocks with a fixed-size memory, which helps for long texts but is weaker for exact words from far back."
@end

### Research and sources
@refs
1. Devlin et al., "BERT", NAACL 2019. The authors trained an encoder by hiding words and then adapted it to eleven language tasks, with the best results of that time. What it means for you: for classification and search, this family is still used every day. [Paper](https://arxiv.org/abs/1810.04805)
2. DeepSeek-AI, "DeepSeek-V3 Technical Report", 2024. It describes a model with 671B weights of which 37B are active, latent attention, and a way to balance experts without a penalty. What it means for you: the best single document to understand a modern large model. [Paper](https://arxiv.org/abs/2412.19437)
3. Gu and Dao, "Mamba", 2023. The authors built a model with a fixed-size state that chooses what to keep. In tests with up to 2.8B weights, it was as good as transformers of the same size or better, and its cost grows only with the length and not with its square. What it means for you: know the trade, constant memory against exact recall. [Paper](https://arxiv.org/abs/2312.00752)
4. Ainslie et al., "GQA", EMNLP 2023. Sharing keys and values in groups had nearly the quality of the full version and nearly the speed of the smallest one. [Paper](https://arxiv.org/abs/2305.13245)
5. Raschka, "Which Attention Mechanisms Do Open-Weight LLMs Use in 2026?". A count over 110 open models, the source of the shares on this page. [Article](https://sebastianraschka.com/blog/2026/attention-in-open-weight-llms.html)
@end

## Spot the mistake {must}
@q "The model has 671 billion weights, so each token costs ten times more than with 70 billion."
Only 37 billion are used for each token. It is *cheaper* in calculation, and more expensive in memory.
@end
@q "Mamba has no memory limit, so it never forgets."
The opposite. Its notebook has a fixed size, so it must forget. Attention forgets nothing, and pays for it.
@end
@q "BERT is old, nobody uses it."
Its family is in search, reranking, spam filters and routers. You use it whenever you search.
@end

## Check yourself {extra}
@q A model has 48 blocks, 40 heads, 10 key-value heads, hidden size 5,120. KV cache for each token in 16 bits?
Each head has 5,120 / 40 = 128 numbers. 2 x 48 x 10 x 128 x 2 bytes = 245,760 bytes, about 0.25 MB.
@end
@q Your product has 20 users and secret data, and it must run on one server with 96 GB. Dense or MoE?
A dense model of 30B to 70B in 4 or 8 bits. A large MoE does not fit. There are small MoE models too, for example 30B with 3B active. These are worth a test, because they are very fast for few users.
@end
@q An MoE model has 64 experts and uses 4 for each token. One expert gets 12% of all choices. Is this a problem?
The fair share is 1/64 = 1.6%. This expert gets more than seven times as much, so its GPU is the brake for everybody. In serving, you can copy this expert to several GPUs. In training, it is a sign that the balance does not work.
@end
@q Why can you not simply add MLA to a finished GQA model?
The two tables that make the short form are weights that must be learned together with the rest. You could train for some time after the change, but it is a real training and not a setting.
@end
