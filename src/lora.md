group: Concepts: how models learn
title: LoRA and other small additions
lead: How you can teach a 70-billion-weight model something new by training less than 1% of it, with the calculation, the settings and the limits.
---
## The question behind this page
You want to adapt an 8B model to your task. Training all weights needs 128 GB and changes everything the model knows. **LoRA** needs a fifth of the memory and leaves the original untouched. It is the method most teams use, so interviewers ask how it works, not only what it is called.

When you should train at all is on [Fine-tuning](#fine-tuning).

@html
<div id="lvUI"></div>
@end

## The idea {must}
A layer of a model is a large table of numbers, for example 4,096 × 4,096. Training changes this table a little. The surprise from research: the *change* is simple. It can be written as two thin tables multiplied with each other.

```text file="Instead of changing the large table W, we learn an addition"
W         4,096 x 4,096      = 16,777,216 numbers      frozen, never changes
B         4,096 x 16         =     65,536
A            16 x 4,096      =     65,536
B x A     4,096 x 4,096                                 the addition, made from only 131,072 numbers = 0.8%

Output = W x input  +  scale x B x (A x input)
```
The 16 is called the **rank**. Think of a mixing desk with 16 sliders. You cannot change each of the 16 million numbers alone, but you can move them together in 16 directions. For "write in our style" that is enough.

@steps
1. **Freeze** all original weights.
2. **Add** the pair A and B to some layers, usually to the attention, better to all large tables.
3. **Start B with zeros.** Then the addition is zero, and the training starts exactly with the original model.
4. **Train** only A and B.
5. **Use it** in one of two ways: add B × A into W once (no extra cost), or keep it separate and change it for each request.
@end

@live The interviewer checks if you understand it
I: Why does B start with zeros, and why not both?
Y: With B at zero, the model is unchanged at the start, so no damage in the first step. If both were zero, nothing could learn: the learning signal for A goes through B, and the signal for B through A. Zero times anything is zero. So A gets random numbers.
I: What does the rank do?
Y: It is the number of independent directions in which the table can change. For a style, 8 to 16 is enough. For a new and broad skill, 64 or more. Above a certain value, more brings only memory.
I: Your loss does not fall. What do you look at in the settings?
Y: The learning rate. LoRA needs about ten times more than full training, near 2e-4. Many people copy 2e-5 from a full training and think that LoRA does not work. Then I look if the additions are on all large layers and not only on two.
N: Each answer has a mechanism. "Rank is a hyperparameter" would have been correct and useless.
@end

## Test the idea: how much rank does a change need? {must}
"The change is simple" is a claim. I tested it with a small network. First it learned task A (92% right). Then the task changed a little, in a way that needs exactly **two** independent directions. Without new training, it had 43%.

```text file="Adapting to the new task (measured, small network with 35,600 numbers)"
Method                 Numbers that are trained        Right on new data
No training                        0                         43%
LoRA, rank 1                     650                         75%        too little
LoRA, rank 2                   1,300                         93%        enough
LoRA, rank 4                   2,600                         94%
LoRA, rank 32                 20,800                         93%        nothing gained
All weights                   35,594                         93%
```
At rank 2, it is as good as the full training, with 4% of the numbers. More rank brings nothing. This is the reason behind the advice "start with 16": you do not know how many directions your task needs, and 16 is usually more than enough.

I also looked at the change that the *full* training made. Its two largest directions carried 71% of it. The other 29% were spread over all other directions. They did not help the task: this is noise that the full training adds, and a part of the reason why full training forgets more.

@why
**What does this mean for your settings?** If quality is bad at rank 16, a higher rank is rarely the solution. Try rank 64 *once*. If it brings nothing, the problem is the data or the learning rate.
@end

## QLoRA: a large model on one GPU {must}
In LoRA, the frozen weights are only read. So they can be stored roughly, in 4 bits, while the small additions stay in 16 bits.

```text file="Memory for training a 70B model"
All weights                      70B x 16 bytes                    1,120 GB        two servers with 8 GPUs
LoRA, frozen part in 16 bits     140 GB + about 25 GB                165 GB        three GPUs with 80 GB
QLoRA, frozen part in 4 bits      35 GB + about 25 GB                 60 GB        one GPU with 80 GB
```
**What you give up:** the 4-bit weights must be unfolded for each calculation, so a step is slower. And the additions learn to work with the *rough* weights. If you add them to the exact weights later, test again.

### What 4 bits really store
"4 bits" means that each weight is one of only 16 values. How can a model survive that? The weights are cut into small blocks, for example 64 numbers, and each block gets its own scale:

```text file="A block of weights in 4 bits (shortened to 4 numbers)"
Original            0.021     -0.107      0.064      0.003
Scale of the block  0.107                                              the largest value, stored exactly
Divided             0.20      -1.00       0.60       0.03
Nearest of the 16   0.20      -1.00       0.54       0.00
Back again          0.021     -0.107      0.058      0.000             small errors
```
The 16 values are not at equal distances. Weights are often near zero, so more values lie there. This format is called **NF4**. With the scales, it needs about 4.5 bits for each weight and not 4.

```text file="Memory for QLoRA with Llama 3.1 8B on one GPU with 16 GB"
Frozen weights          8B x 0.56 bytes                             4.5 GB
Additions, rank 16      about 42 million numbers, 2 bytes           0.1 GB
Their gradients + Adam  42 million x (2 + 8) bytes                  0.4 GB
Intermediate results    batch 2, 2,048 tokens, with checkpointing   about 5 GB       <- the part that you can change
Together                                                            about 10 GB. It fits
```
If it does not fit, make the *texts* shorter or the batch smaller. A smaller rank saves almost nothing.

## How good is it, compared with training everything? {must}
| Task | LoRA | All weights |
|---|---|---|
| Style, format, one narrow task | Same quality | Same |
| Classify, extract | Same | Same |
| A new programming language, or billions of new tokens | Clearly weaker | Better |
| Keep what the model could before | **Better** | Forgets more |

The last two rows belong together. One study says it in its title: LoRA learns less and forgets less. For a company, forgetting less is often worth more.

## One model, a thousand customers {must}
This is where LoRA changes the design of a system.

```text file="200 customers, each with an own version of a 70B model"
200 full models      200 x 70 GB     = 14,000 GB       22 servers, only to hold the weights
1 model + 200 LoRA   70 GB + 200 x 0.3 GB = 130 GB      one group of GPUs
```
The engine reads the large table once for everybody and calculates the small addition for each request in the batch. So requests of different customers can run *together*.

| Question | Answer |
|---|---|
| Where are the 200 additions? | The active ones in GPU memory, the rest in normal memory. Loading takes some milliseconds to a second |
| Can customers share a prompt cache? | Only with the same addition. It changes the keys and values |
| What does it cost? | Some percent of speed, more if each request in the batch has another one |
| A new base model comes out | All 200 must be trained again. Keep the data and the script |

@live The interviewer pushes on many additions
I: Why not merge each addition into the model? Then there is no extra cost.
Y: For one customer, I do that. For 200, I would have 200 different models again, and each needs its own GPUs. The small cost for each request is the price for sharing.
I: One customer sends 80% of the traffic.
Y: Then this one gets a merged copy on its own replicas, and the other 199 share. It is the same thinking as with reserved capacity.
I: Can I use two additions at the same time, one for the style and one for the task?
Y: Technically you can add both. But they were trained alone and can disturb each other, so I would test it, or train one with both kinds of data.
N: The first two answers use the traffic to decide. The third one is honest about something that only sometimes works.
@end

## 200 additions on one server: what the engine does {must}
```text file="One step with four requests, two customers, and one without an addition"
Request   Customer      Work in one layer
1         A             W x input  +  B_A x (A_A x input)
2         A             W x input  +  B_A x (A_A x input)
3         B             W x input  +  B_B x (A_B x input)
4         -             W x input

The large part (W x input) is done once for all four together: one large, fast multiplication
The small parts are done by group: customer A with 2 requests, B with 1
```
The small part is less than 1% of the work, but it is many small pieces, and GPUs like large ones. So the real loss is often 5 to 20%, and it grows with the number of *different* additions in the same step.

| Situation | What happens | What you do |
|---|---|---|
| The addition of customer C is not in the GPU | It is loaded from normal memory: some milliseconds. From disk or network: up to seconds | Keep the 50 most used in the GPU, load at the *arrival* of the request and not when its turn comes |
| 60 different additions in one batch | Many small calculations | A limit for different additions in one step, for example 32 |
| Customers with rank 8 and rank 64 | Space is reserved for the largest | One rank for all, for example 16 |
| Customer D sends one request a day | Its addition is never in the GPU | Fine. The first answer is a little slower |

@live The interviewer builds a product with it
I: Every customer can upload examples and gets an own model by pressing a button. Design it.
Y: The button starts a job in a queue: check the examples, train an addition with fixed settings, test it, and offer it. The training needs one GPU for less than an hour. The customer never sees settings.
I: How do you know that it is better than before?
Y: I keep 10% of the examples back. The new version must beat the base model *with a good prompt* on them. If it does not, I say so: "Your examples did not improve the model." That happens often with fewer than 100 examples.
I: Customer A uploads harmful examples.
Y: The addition can weaken the safety of the model, also by accident. So the same safety test as for the base model runs on each addition, and the examples are checked before the training. And the addition belongs to one customer only, so nobody else can load it.
N: The candidate treats the training as the small part, and the check before and after as the product.
@end

## Other small ways {extra}
| Method | Idea | When |
|---|---|---|
| **Adapters** | Small extra layers between the old ones | The older way. Adds a little time to each answer |
| **Prefix or prompt tuning** | Learn a few invisible tokens at the start of the prompt | Very small, but weaker |
| **DoRA** | Like LoRA, but size and direction of the change are learned separately | Sometimes a little better |
| **Only some layers** | Train the last blocks, freeze the rest | Simple, for classifiers |

## Settings that work {must}
```yaml file="A good start for an 8B model with 1,000 to 10,000 examples"
rank: 16
scale: 2             # often written as alpha = 32, because scale = alpha / rank
layers: all large tables, attention and feed-forward
dropout: 0.05
learning_rate: 2e-4
rounds: 2            # stop when the loss on new examples rises
batch: 16            # with accumulation if the memory is small
```
Change one thing at a time, in this order: the data, the learning rate, the rounds, the rank. In most teams, the first one brings more than all others together.

## A project from start to end, with numbers {must}
The goal: the assistant of an insurance company writes answers in a fixed form, and today it needs 5,200 tokens of rules in each prompt.

| Step | What was done | Result |
|---|---|---|
| 1. Baseline | The long prompt on 300 test cases | 91% in the right form, $0.0031 per answer |
| 2. Data | 1,200 real questions. The model with the *long* prompt writes answers, code checks the form, an expert corrects 180 | 1,140 good examples. 6 days, most of it the expert |
| 3. First training | Rank 16, 2 rounds, prompt with only 300 tokens. 40 minutes on one GPU | 94%, $0.0009 per answer |
| 4. Read mistakes | 11 of 18 mistakes: claims with *two* damages. Only 9 examples had this | 60 more examples of this kind |
| 5. Second training | The same settings | 97% |
| 6. Other abilities | 200 general questions, 100 in Hindi, 80 safety cases | General −0.5, Hindi **−6 points** |
| 7. Repair | 150 Hindi examples mixed in | Form 97%, Hindi −1 |
| 8. Release | 5% of the users, a week | Fine |

Look at three things. The training was the cheapest part: under three GPU-hours in total. The largest gain (94 → 97%) came from *reading 18 mistakes* and not from a setting. And step 6 found a damage that no form test would have shown.

The trick in step 2 has a name: **prompt distillation**. The model with a long, good prompt is the teacher of the same model with a short one. You pay for the long prompt once and not in each request.

@live The interviewer looks for weak points
I: The rules change next month. A new form.
Y: Then this addition is old. With the long prompt, it would have been one line. So I ask before I start: how often do the rules change? Once a year: train. Every week: prompt, with a cache. With a cache, the long prompt costs only a tenth, so the saving is smaller than it looks.
I: Calculate it.
Y: 5,200 tokens with 90% off are like 520. So the price falls from $0.0031 to perhaps $0.0012 without any training. The addition saves $0.0003 more. With 100,000 answers a day, that is $30 a day. That alone does not pay for the expert.
I: So why did you train?
Y: For the 97% against 91%. The money was a nice addition. If quality were equal, I would stay with the prompt.
N: The candidate calculated their own project down, and said openly what remains. Few people do this, and interviewers remember it.
@end

## What goes wrong in production {must}
@story An invented incident: the addition on the wrong base
A team trains an addition for "model-3.1". Six weeks later, the platform team updates the base to "model-3.2". Both have the same shape, so everything loads without an error. The answers become slowly worse: strange words, wrong format. Nobody connects it with the update for ten days.
@end

The addition is a *correction for one exact table of numbers*. On another table it corrects things that are not there. Since then, each addition carries the fingerprint of its base model, and the engine refuses if it does not fit.

| What you see | Likely cause | What you do |
|---|---|---|
| Good in training, no effect in production | The addition is not loaded, or the scale is wrong | Compare one answer with and without |
| Loss does not fall | Learning rate of a full training | Ten times higher |
| Worse after merging a QLoRA addition | It learned on rough weights | Test the merged model again |
| The model repeats the examples | Too many rounds | Stop earlier, more variety |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Method | LoRA. QLoRA if the memory is too small | Cheap, reversible | Billions of new tokens |
| Rank | 16 | Enough for most tasks | A broad new skill: 64 |
| Merge? | For one customer yes, for many no | Sharing saves GPUs | One customer dominates |
| Version | Addition, base and data together | It fits only to one base | Never |

@say
"LoRA freezes the model and learns a small addition: two thin tables whose product has the size of the original one. With rank 16, that is less than 1% of the numbers. One table starts at zero, so the training begins with the unchanged model. It needs little memory, forgets less and is reversible. QLoRA also stores the frozen part in 4 bits, so a 70B model can be trained on one 80 GB GPU. And in production, hundreds of additions can share one base model in the same batch."
@end

### Research and sources
@refs
1. Hu et al., "LoRA", ICLR 2022. The authors adapted models up to GPT-3 size with ranks from 1 to 64. In their language tasks, the results were as good as training all weights, sometimes better, with a tiny part of the trained numbers. [Paper](https://arxiv.org/abs/2106.09685)
2. Dettmers et al., "QLoRA", NeurIPS 2023. The authors trained a 65B model on one 48 GB GPU in 24 hours, with the frozen weights in 4 bits, and lost no measurable quality compared with 16 bits. What it means for you: memory is not a reason to give up. [Paper](https://arxiv.org/abs/2305.14314)
3. Biderman et al., "LoRA Learns Less and Forgets Less", 2024. The authors compared both ways for code and math, with up to billions of tokens. Training all weights learned more, and LoRA kept the old skills better. What it means for you: choose by what is more important to you. [Paper](https://arxiv.org/abs/2405.09673)
4. Aghajanyan et al., "Intrinsic Dimensionality Explains the Effectiveness of Language Model Fine-Tuning", ACL 2021. For some tasks, a few hundred free numbers were enough to reach 90% of the full result. This is the idea behind LoRA. [Paper](https://arxiv.org/abs/2012.13255)
@end

## Spot the mistake {must}
@q "LoRA makes the model smaller."
No. The full model is still there, plus a small addition. Only the *trained* part is small.
@end
@q "QLoRA trains a 4-bit model."
The 4-bit part is frozen. The training happens in the additions, with 16 bits.
@end
@q "A higher rank is always better."
It learns more, forgets more, needs more memory and learns small data sets by heart.
@end

## Check yourself {extra}
@q A table has 8,192 x 28,672 numbers. How large is a LoRA with rank 32?
32 x (8,192 + 28,672) = 1.18 million numbers. The table has 235 million, so 0.5%.
@end
@q You can train with 500 examples. All weights or LoRA?
LoRA, with a small rank such as 8. With 500 examples, full training would learn them by heart and forget other things.
@end
@q You merge an addition into the model and then store it in 4 bits. Quality falls more than expected. Why?
The addition changes each weight only a little. If the rounding to 16 values is larger than this change, a part of the addition disappears. Compare the merged model in 16 bits and in 4 bits. If only the second is bad, keep the addition separate in 16 bits.
@end
@q Why does LoRA forget less than full training?
It can move the weights only in a few directions, so most of what the model knew stays untouched. Full training moves everything a little, also in directions that have nothing to do with the task. In my small test, 29% of the full change was in such directions.
@end
