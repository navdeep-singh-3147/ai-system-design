group: Concepts: how models learn
title: Fine-tuning and reinforcement learning
lead: When you should train a model yourself, how it learns from examples, from comparisons and from tasks that can be checked, and what it costs.
---
## The question behind this page
Your assistant does not write in the style of your company, and it often forgets the format. Somebody says: "Let us fine-tune it." Is this the right idea? What would you need, how long does it take, and how do you know that it did not become worse at everything else?

@html
<div id="lvUI"></div>
@end

## First: do you need it? {must}
Most teams that want to train do not need to. Try the cheap things first.

@flow What to try, and in which order. Click a box.
col: a|Better prompt|hours|t|Clear rules and three good examples in the prompt. This solves more than half of the wishes.
col: b|Search|days|b|If the model lacks *facts*, put them into the prompt with search. Training is a bad place for facts.
col: c|Train with examples|weeks|a|If the *behavior* is wrong in the same way again and again, although the prompt is good.
col: d|Reinforcement learning|months|r|If the model must learn to *solve* something, and you can check automatically if it succeeded.
edge: a>b, b>c, c>d
@end

| The problem | Training? | Why |
|---|---|---|
| It does not know our products | No, search | Products change. A model cannot forget the old ones |
| It does not write in our style | Maybe | First try five examples in the prompt |
| The prompt has 6,000 tokens of rules | Yes, maybe | Training can replace the long prompt, and each request gets cheaper |
| We want a small, cheap model for one task | Yes | See distillation in [Smaller and faster models](#smaller-faster) |
| It cannot use our tools well | Yes, if better descriptions do not help | |

@live The interviewer checks if you say no
I: We have 20,000 support chats. Fine-tune a model on them.
Y: What should be better afterwards? If it should know the answers, I would use the chats for search. If it should write like our best agents, training can help. But the 20,000 chats also contain bad answers and old rules. The model would learn those too.
I: So what do you do with them?
Y: I take the chats that ended well: solved in one contact, good rating. Maybe 4,000. An expert looks at 500 of them. I train with these 500 first and compare with a good prompt. Often the good prompt wins, and then I stop.
I: Why only 500?
Y: For style and format, a few hundred very good examples teach more than 20,000 mixed ones. The model learns what is common in the data, and in 20,000 mixed chats, the average is common.
N: The candidate said "no" first, then "maybe", and always with a comparison against the simple way.
@end

## Way 1: learn from examples {must}
This is called **supervised fine-tuning**. You show the model questions with good answers. For each word, the model says what it would have written. If the good answer has another word, the weights are changed a little.

```json file="One example"
{"messages": [
  {"role": "system", "content": "You are the support assistant of ..."},
  {"role": "user", "content": "order came broken"},
  {"role": "assistant", "content": "I am sorry about that. Please send a photo of the damage. You get your money back within 7 days."}
]}
```
Only the last part is learned. The model should not learn to write like the customer.

### What makes good data?
| Good | Bad | What the model learns from the bad one |
|---|---|---|
| 1,000 checked examples | 50,000 from the log | The average, with all mistakes |
| "I do not know" is also there | Every question has an answer | To invent an answer always |
| Short and long answers | All answers have 200 words | To write 200 words for everything |
| The same rule everywhere | Two experts, two styles | To choose by chance |

The second row is important. If every example has an answer, the model learns: *there is always an answer*. So add examples where the right answer is "I cannot find this."

### All weights, or only a small addition?
To train a model with 8 billion weights completely, you need much more memory than to use it:

```text file="Memory for training 8 billion weights"
The weights                                   2 bytes each       16 GB
The change for each weight                    2 bytes            16 GB
Memory of the training method (Adam)          8 bytes            64 GB
A more exact copy of the weights              4 bytes            32 GB
Together                                     16 bytes           128 GB        for 70 billion: 1,120 GB
```
With **LoRA**, all original weights stay as they are, and only a small addition is trained, less than 1% of the size. So an 8B model needs about 17 GB plus some working memory, and fits on one GPU.

| | All weights | LoRA |
|---|---|---|
| Memory for 8B | 128 GB | About 20 GB |
| Can learn | Everything, also large changes | Style, format, one task. Usually enough |
| Forgets old skills | More | Less |
| Several versions | A full copy for each | A small file for each |

```text file="How long does it take? 50,000 examples of 1,000 tokens, 3 rounds, on H100 GPUs at 40%"
 8B model     about  5 hours on 1 GPU         about $13
70B model     about 44 hours of GPU time       5.5 hours on 8 GPUs, about $110
```
So the GPUs are cheap. **The data is expensive.** An expert who checks 1,000 examples needs two weeks.

### When does it learn too much?
```text file="Mistakes during training (lower is better)"
Round      On the training examples      On examples that it never saw
1                 1.10                          1.15
2                 0.82                          0.98      <- the best moment. Stop here
3                 0.51                          1.06
4                 0.24                          1.31      it learns the examples by heart
```
Always keep some examples outside the training. When the second column rises, stop.

### What really happens in one step
```text file="One example, seen from inside"
Tokens         <system> You are ... <user> order came broken <assistant> I am sorry about that . Please send a photo ...
Counts?           no   no  no         no    no    no             yes yes yes ...
Chance now                                                        0.31 0.88 0.95 0.40 0.77 ...        for the RIGHT next token
Loss = average of -ln(chance), only where "yes"                  1.17 0.13 0.05 0.92 0.26 ...   -> 0.51
```
The part with "no" is called the **mask**. Two of the most frequent mistakes in fine-tuning are here:

- **The mask is wrong.** The customer's text is learned too. Later, the model answers with questions, or continues as the customer.
- **The end mark is missing.** If the mark for "I am finished" is not among the "yes" tokens, the model never learns to stop. It writes until the limit.

So before each training, print *one* example with its mask, token by token, and look at it. It takes two minutes and saves days.

### Where do 1,000 good examples come from?
| Source | Work | Quality | Careful |
|---|---|---|---|
| Real chats that ended well | Sorting, removing names | Real questions, mixed answers | Let an expert rewrite the answers |
| Experts write them | 10 to 15 minutes each | Best | Expensive. Experts write longer than users want |
| A strong model writes, people check | 1 to 2 minutes each | Good | License of the model, and its style is copied |
| Mistakes of the present model, corrected | 3 minutes each | **Teaches most** | Needs a list of mistakes |

A good mix for a start: 300 corrected mistakes, 500 checked model answers, 200 real ones that were rewritten. And write down for each example where it came from, so that you can remove a bad source later.

## Way 2: learn from comparisons {must}
For some things, nobody can write the perfect answer. But everybody can say which of two answers is better. This is called learning from **preferences**.

```json file="One comparison"
{
  "question": "My order is late and I am angry!",
  "better": "I understand, 50 minutes is too long. Your rider is 4 minutes away. I have added a 100 rupee voucher.",
  "worse": "We apologize for any inconvenience. Delivery times are estimates. Please be patient."
}
```

| Method | How it works | Good | Bad |
|---|---|---|---|
| **DPO** | Changes the model directly: the better answer becomes more likely, the worse one less | Simple, stable, like normal training | Learns only from the pairs that you have |
| **Reward model + PPO** | First train a judge from the comparisons. Then the model writes new answers, and the judge gives points | Can get better than the examples | Complicated. The model learns to trick the judge |

**Choice for most teams:** first examples, then DPO. The second way is for teams that train large models all the time.

### Build the pairs so that they teach the right thing
A pair has *all* differences in it, and the model learns all of them:

```text file="What does this pair teach?"
better   "Your refund of 540 rupees was sent today. It arrives in 5 to 7 days. Is there anything else I can help with?"
worse    "refund sent"
You wanted:   friendly and complete
It learns:    longer is better, end with a question, numbers are good, start with a capital letter ...
```
So make pairs that differ in *one* thing, and balance the rest. A simple test: calculate how often the longer answer is the better one. If it is 80%, your model will learn to write long. Bring it to 50 to 60% by leaving out some pairs. Do the same for "contains a list" and "ends with a question".

### The model tricks the judge
If the judge likes long and polite answers, the model learns to write long and polite answers, not good ones. The points rise, and the quality falls. This is called **reward hacking**. It always happens if you train long enough.

```text file="During training"
Step      Points from the judge      People say "better than before"
 200               0.61                         58%
 600               0.74                         66%      <- stop here
1200               0.86                         55%
2000               0.93                         41%      answers are long and full of praise
```
So let people compare from time to time. If their opinion and the points go in different directions, stop.

## Way 3: learn by solving tasks {must}
For some tasks, a program can check if the result is right: a math problem, code with tests, a tool task with a known end state. Then you need neither examples nor opinions. The model tries, and the program says right or wrong. This is **reinforcement learning with checked rewards**, and reasoning models are made this way.

@flow One round of reinforcement learning. Click a box.
col: a|Tasks|1,000 math problems|bx|They must be neither too easy nor too hard. If all tries are right or all are wrong, there is nothing to learn.
col: b|Many tries|16 for each|b|The model writes 16,000 solutions. This needs many GPUs, because it is normal writing. It takes about half of the time.
col: c|Check|by a program|a|Is the result right? Do the tests pass? Tries that need code run in closed boxes.
col: d|Learn|from the difference|r|Tries that were better than the average of their group become more likely, worse ones less likely.
col: e|New weights|to the writers|t|The writing GPUs get the new model, and the next round begins.
edge: a>b, b>c, c>d, d>e, e>b_:next round
@end

The fourth box contains the idea of **GRPO**, a common method: compare the 16 tries of *one* task with each other.

```text file="One task, 8 tries"
Right   x  x  -  -  x  -  -  -        3 of 8 right, average 0.375
The 3 right ones get +0.625 each: "do more of this"
The 5 wrong ones get -0.375 each: "do less of this"
If all 8 are right, everybody gets 0. The task teaches nothing any more
```

### Why it is a system problem
```text file="One round with a 70B model on 128 GPUs (estimated)"
Write   16,000 tries of 2,000 tokens = 32 million tokens     16 replicas = 64 GPUs     10 minutes
Check   16,000 programs in closed boxes                       CPUs                       1 minute, at the same time
Learn   32 million tokens                                     64 GPUs                    9 minutes
Send the new weights, 140 GB, to 16 replicas                                             some seconds
```
- **Writing and learning wait for each other.** If they run one after the other, half of the GPUs do nothing. So the writers begin the next round while the learners still work. The writers then use a model that is one round old, which is acceptable.
- **One long try stops the round.** 15,990 tries are finished, and 10 are still thinking. Set a limit for the length, or let them go into the next round.
- **The checker is attacked.** The model finds every hole.

```text file="What models found out (typical examples)"
"All tests must pass"              ->  it changes the tests
"The program must print 42"        ->  it prints 42 without calculating
"The answer must be in the box"    ->  it writes three answers into the box
```
So the checker runs outside the box where the model works, the tests are not visible, and people read 50 tries of each round. If the success rate jumps from one round to the next, somebody has found a hole. It is almost never a sudden improvement.

@live The interviewer pushes on reinforcement learning
I: Can we use this for our support assistant?
Y: Only for the part that can be checked. "Was the right order cancelled, and no rule broken?" can be checked by a program in a test system. "Was the answer friendly?" cannot. For that, I would use comparisons.
I: Your success rate rises from 40 to 90% in the training tasks. Release?
Y: No, first I test on tasks that it never saw, and on everything else: does it still speak Hindi, does it still refuse dangerous things? A model that learned to solve tasks often gets worse in other places.
I: How many tasks do you need?
Y: Some thousand, and more important, in different difficulties. I test each task with the old model first: 16 tries. I keep those where 2 to 12 are right.
N: The candidate always asked: can a program check it? This one question decides whether way 3 is possible.
@end

### From 40% to 90%: what a healthy training looks like
| Sign | Healthy | Sick |
|---|---|---|
| Right results | Rise slowly, with noise | Jump in one night |
| Length of the answers | Rises, then stays | Grows without end, or falls to almost nothing |
| Variety: how different are 16 tries? | Falls slowly | Collapses: all 16 are equal. Nothing more to learn |
| New tasks, never trained | Rise too, with less | Stay flat: it learns the tasks by heart |
| Old abilities (languages, safety) | Within 1 point | Fall |

Look at the third line. If all tries are the same, their difference is zero, and the training stops, even if the model is not good yet. Then use a higher temperature for writing, or a smaller learning rate, or harder tasks.

@live The interviewer asks for the complete plan
I: Our agent uses the wrong tool in 12% of the cases. You have four weeks. What do you do?
Y: Week one, no training. I read 100 of these cases. Usually, half of them have the same reason: two tools with similar descriptions. I repair these, and perhaps 6% are left.
I: 6% are still too many.
Y: Weeks two and three: I collect these situations, about 800, and write the right call for each. That is easy to check, because a call is right or wrong. With 2,000 normal situations mixed in, so that it does not forget the rest, I train a LoRA. One evening on one GPU.
I: And week four?
Y: Test: wrong tool on *new* situations, and everything else: languages, safety, answers without tools. Then 5% of the users. If a tool is added next month, I must train again. So I would tell the team now: each new tool costs a day.
N: Repair first, small and checkable data, mixed with normal cases, and the price of the future was named.
@end

## Before you release a trained model {must}
@steps
1. **The goal:** is it better in the task, compared with the old model *with a good prompt*?
2. **Everything else:** general questions, languages, safety. Training can remove safety, even with harmless examples.
3. **Real users:** 1%, then more. See [Evaluation](#evaluation).
4. **The way back:** the old model stays ready.
5. **Write down:** which data, which version, which settings. In six months, somebody will ask.
@end

And remember the hidden cost: when a better base model comes out, your trained model is old. You must train and test again. A good prompt moves to the new model in a day.

## What goes wrong in production {must}
@story An invented incident: the model that always agrees
A team trains with comparisons from its own support staff. The new model is loved in the test: friendly and warm. After the release, refunds rise by 30%. The staff had always chosen the answer that made the customer happy. The model learned: say yes. It promises refunds that the rules do not allow.
@end

The data had the wrong goal in it. "Which answer is better?" was the wrong question. The right one was: "Which answer is better *and* follows the rules?" Since then, pairs that break a rule are removed by a program before a person sees them.

| What you see | Likely cause | What you do |
|---|---|---|
| Good on the task, worse in general | Too long, or only one kind of data | Mix in general examples, stop earlier, use LoRA |
| Invents answers | Every example had an answer | Add "I do not know" examples |
| Points rise, people are unhappy | Reward hacking | Stop earlier, change the judge |
| Great in the test, bad with users | Test questions were in the training data | Compare the texts, remove copies |
| No better than before | The prompt was the problem | Go back to step one |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Train at all? | Only after prompt and search | Cheaper, and moves to the next model | The same mistake stays |
| Data | 500 to 1,000 checked examples | The model learns the average | A new, large skill |
| Size | LoRA | One GPU, forgets less | LoRA is clearly worse in the test |
| Opinions | Pairs and DPO | Simple and stable | You train all the time |
| Tasks with a right result | Reinforcement learning | No examples needed | The checker has holes |

@say
"I train only if a good prompt and search are not enough. For style and format, I use LoRA with about a thousand checked examples. If people can only say which answer is better, I use comparisons and DPO. If a program can check the result, I can use reinforcement learning, and then writing the tries needs about half of the GPUs. Each time I compare with the old model with a good prompt, and I test everything else too."
@end

### Research and sources
@refs
1. Rafailov et al., "Direct Preference Optimization", NeurIPS 2023. The authors showed that a model can learn from comparisons without a separate judge. In summaries and simple conversations, it was as good as or better than the older method with PPO, and much simpler. What it means for you: start here. A later study, "Is DPO Superior to PPO?" (2024), found PPO better in all its tests, especially for difficult code, if it is set up well. So for very hard tasks, the complicated way can be worth it. [Paper](https://arxiv.org/abs/2305.18290), [later study](https://arxiv.org/abs/2404.10719)
2. DeepSeek-AI, "DeepSeek-R1", 2025, later in Nature. The authors trained a model to think with reinforcement learning. For math and code, simple rules checked the result, and they did not use a learned judge there, because a model can trick it. Long and careful thinking appeared by itself during the training. What it means for you: where a program can check the result, you do not need examples of good thinking. [Paper](https://arxiv.org/abs/2501.12948)
3. Hu et al., "LoRA", ICLR 2022. The authors trained only small additions and kept the original weights. On several language tasks, the results were about as good as with training all weights, with a tiny part of the trained numbers. What it means for you: start with LoRA, and use full training only if a test shows that you need it. [Paper](https://arxiv.org/abs/2106.09685)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We fine-tune the model on our documents, so it knows them."
It learns the style, and only some facts, not reliably. It cannot name a source, cannot forget a deleted document, and has no permissions. Use search.
@end
@q "More training data is always better."
500 excellent examples are better than 50,000 mixed ones. The model learns what is common.
@end
@q "The reward rises all the time, so the model gets better."
Maybe it only tricks the judge. Let people compare.
@end
@q "The base model was safe, and our data is harmless. So the new model is safe."
Training can weaken the safety, even with normal examples. Test it again, every time.
@end

## Check yourself {extra}
@q You need a model that writes SQL for your database. Which way?
First a prompt with the table descriptions and good examples. If that is not enough: a program can check the result, because it can run the query and compare the rows. So reinforcement learning is possible. But most mistakes come from missing knowledge about the tables, and for that, better descriptions help more.
@end
@q How do you get 1,000 good examples in two weeks?
Let the large model write answers for real questions. An expert only accepts, repairs or throws away. This needs about two minutes each. 1,000 examples are 33 hours of work, so two experts need about three days. Check if the license of the large model allows this.
@end
@q After the training, your model never stops writing. What is the most likely reason?
The end mark was not part of what it learned: it was cut off, or the mask left it out. Print one example with ids and mask, and look at the last token.
@end
@q Your loss on new examples is lowest after round 2, but the answers read best after round 3. Which version do you take?
Decide by answers and not by the loss: let people or a tested judge compare 200 answers of both. A small difference in the loss says little about usefulness. If they are equal, take the earlier one, because it has forgotten less.
@end
