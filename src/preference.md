group: Concepts: how models learn
title: RLHF, DPO and GRPO
lead: How a model learns from opinions and results. The four methods that interviewers ask about, each with numbers, and a clear answer to "which one, when?"
---
## The question behind this page
"Explain RLHF. Then tell me why many teams use DPO. And why did GRPO become so popular?" This row of questions is asked in most interviews for post-training, and in many others. [Fine-tuning](#fine-tuning) tells you *when* to use them. Here is *how* they work.

@html
<div id="lvUI"></div>
@end

## The problem that all of them solve {must}
Learning from examples says: "write exactly this". But for "comfort an angry customer" there are a thousand good answers. We only know which of two answers is *better*, or if a result is *right*. So we need a way to learn from a judgment and not from a copy.

| Method | What it learns from | Extra models | In one sentence |
|---|---|---|---|
| **RLHF with PPO** | Comparisons, through a judge model | 3 more | A judge learns the taste, and the model writes for the judge |
| **DPO** | Comparisons, directly | 1 more | Make the better answer more likely than the worse one |
| **GRPO** | Points for each try | 0 to 1 more | Do more of what was better than your own average |
| **On-policy distillation** | A strong teacher | The teacher | The student writes, the teacher corrects each token |

## RLHF with PPO {must}
@flow The classic way in three steps. Click a box.
col: a|Examples|10,000|bx|First the model learns from good answers, so that it can answer at all.
col: b|Comparisons|50,000 pairs|a|People see two answers and choose.
col: c|Judge model|gives points|r|Learns to give the chosen answer more points than the other one. Also called the reward model.
col: d|Model writes|new answers|b|To many questions, with its own words.
col: e|Learn|PPO|t|Answers with more points than expected become more likely. But only in small steps.
edge: a>b, b>c, c>d, d>e, e>d_:thousands of times
@end

**The judge.** It is a language model with one number at the end. For a pair, it should give the better answer a higher number:

```text file="How the judge learns"
Better answer  2.1 points     Worse answer  0.6 points      difference 1.5   -> 82% sure, and right: small correction
Better answer  0.4 points     Worse answer  0.9 points      difference -0.5  -> 38%, and wrong: large correction
```
Only the *difference* counts. So "2.1 points" means nothing alone. You cannot compare points of two different judges.

**Two brakes.** If the model only hunts for points, it finds holes in the judge. So PPO has two limits:

@steps
1. **Small steps.** An answer may become at most about 20% more likely in one round, even if its points are excellent. This limit gives the method its name: *proximal*, which means "near".
2. **Stay near the old model.** If the model writes very differently from the model at the start, it loses points. This distance is called **KL divergence**.
@end

```text file="Why the second brake is needed"
Answer                                                                   Judge      Distance      Total (0.1 x distance)
"Your refund arrives in 5 days."                                          1.8          2             1.6
"Great question! Thank you! Your refund arrives in 5 days!!!"             2.4         14             1.0
Without the second brake, the last line would win.
```

### One PPO step, by hand
Many people can name the parts, few can calculate one step. Take one answer to one question:

```text file="From points to a change"
Points from the judge for this answer                              1.8
Expected points for this question (from the "critic" model)        1.2
Advantage                                 1.8 - 1.2              = +0.6      better than expected -> more of it

Chance of this answer, when it was written                         0.010
Chance after a first small update                                  0.013
Ratio                                     0.013 / 0.010          = 1.30
Limit                                     at most 1.20           -> it counts as 1.20
Gain                                      1.20 x 0.6             = 0.72      more change brings no more gain
```
The last line is the heart of PPO. Beyond 1.20, the gain does not grow, so there is no reason to move further *in this round*. Then new answers are written with the new model, and the next round begins. So the model walks in small, safe steps.

**Why the critic?** Without it, an answer with 1.8 points would always be pushed up. But if 1.8 is *normal* for this easy question, there is nothing to learn. Only the difference to the expectation carries information. GRPO will solve the same problem in a simpler way.

## DPO: the same goal without a judge {must}
PPO needs four models in memory and many settings. In 2023, researchers showed with some mathematics that the judge can be left out. The model itself contains it: *how much more likely has this answer become, compared with the old model?*

```text file="One DPO step, with numbers (logarithm of the chance of the whole answer)"
                    Old model      Model now       Change
Better answer         -12            -11             +1        became more likely
Worse answer          -10            -13             -3        became less likely
Difference of the changes                            +4        good. The larger, the smaller the loss

At the start, both changes are 0, and the loss is ln(2) = 0.69. Here it is 0.51 (with beta 0.1).
```
So DPO is normal training with pairs: two models in memory (the new and the old one), no writing during training, stable.

**Its weakness:** it learns only from the answers that are in the data. If the pairs were written by another model, it learns about mistakes that it would never make itself. So write the pairs with *your* model, and do it again after some time.

@live The interviewer pushes on DPO
I: In your numbers, the better answer becomes more likely. Is that always so?
Y: No, and this is a known trap. DPO only looks at the *difference*. It can also make both less likely, the worse one more. In logs you see that the chance of the chosen answers falls, although the loss looks good. If it goes too far, the model writes strange things. I watch this number, use a smaller learning rate, or add a part of normal learning from the good answers.
I: If DPO is so simple, why does anybody still use PPO or GRPO?
Y: Because of exploration. In DPO, the model never tries anything itself. With reinforcement learning, it writes, gets points for its *own* mistakes, and can find solutions that nobody has shown. For taste and style, DPO is enough. For hard math and code, trying helps clearly.
I: We only have thumbs up and thumbs down, no pairs.
Y: Then there is KTO, a method that uses single judgments: this one was good, that one was bad. The data is weaker, but there is much more of it.
N: The falling chance of chosen answers is a detail that shows real experience with training logs.
@end

### What beta does, and why DPO slows down by itself
```text file="DPO loss for different leads of the better answer (beta 0.1, calculated)"
Lead (difference of the changes)       0        2        4        10       40
Loss                                 0.693    0.598    0.513    0.313    0.018
How strongly this pair still pulls    50%      45%      40%      27%       2%
```
A pair that is already clear pulls almost nothing. So the training looks at the difficult pairs by itself. **Beta** decides when a pair is "clear enough": with 0.1, a lead of 40 is enough, with 0.5 a lead of 8. A *large* beta therefore keeps the model near the old one, and a *small* one lets it go further. Common values are between 0.05 and 0.5.

```text file="What to watch in the log of a DPO training"
Step     Loss      Pairs that are right     Chance of chosen     Chance of rejected     My reading
0        0.693           50%                   -142                  -139                start, as it must be
300      0.58            68%                   -140                  -147                healthy
900      0.41            81%                   -149                  -178                chosen falls: be careful
1,500    0.22            93%                   -171                  -245                too far. Take step 300 to 600
```
The loss is best in the last line, and the *model* is worst. So choose the version by a test with real answers, never by the loss.

## GRPO: compare with yourself {must}
PPO has another expensive part: a model that estimates how many points are *normal* for a question. GRPO replaces it by something simple. Let the model answer the same question many times, and take the average.

```text file="One question, 8 tries, right = 1, wrong = 0"
Tries       1  0  0  1  0  0  0  0          average 0.25
Learn from  +0.75 for the two right ones, -0.25 for the six wrong ones
            (many versions also divide by the spread of the points)
```
| Average of the group | What it teaches |
|---|---|
| 0 of 8 right | Nothing. All get 0. Too hard |
| 4 of 8 right | Most |
| 8 of 8 right | Nothing. Too easy |

This makes the *choice of tasks* very important. A good system measures each task and keeps the ones that the model sometimes solves.

GRPO became popular with DeepSeek's models, because it fits tasks where a program can check the result. There is no judge that can be tricked and no extra model to train.

### Which tasks teach something?
A group of 8 tries teaches only if some are right and some are wrong. How often does that happen?

```text file="Chance that a group of 8 has both right and wrong tries (calculated)"
The model solves the task in      1%      5%     10%     25%     50%     75%     95%
Useful groups                     8%     34%     57%     90%     99%     90%     34%
```
With tasks that are solved in 1% of the cases, 92 of 100 groups are thrown away, and you have paid for all tokens. So before training, let the model try each task 8 times, and keep those between about 10% and 80%. And **repeat this measurement** during the training: the model becomes better, and yesterday's good tasks are easy today.

### How the points are made
"Right or wrong" sounds simple. In practice, a reward is a small program with several parts, and each part can be tricked:

```text file="A reward for math tasks, version 1 and what the model did with it"
+1.0   if the last number is right                  -> it wrote five possible numbers at the end
       repair: exactly one marked result counts
+0.1   if the thoughts are between the marks        -> it wrote empty thoughts, then the answer
       repair: remove these points after the first 200 steps
-0.0001 for each token                              -> it stopped thinking for hard tasks
       repair: subtract only above 4,000 tokens
```
Read 50 answers after each few hundred steps, above all those with the *highest* points. There you find the tricks first.

@live The interviewer pushes on rewards
I: Your model solves 90% of the coding tasks in training and 60% of new ones.
Y: Then it learned something about my tests and not about programming. I look at solutions that pass: does it write the expected results directly into the code? Does it catch all errors and return "ok"? I would add hidden tests that it never sees in an error message, and random inputs.
I: Could it be normal overfitting?
Y: Also possible, if there are only 500 tasks. I test with tasks of the same kind but new. If it is good there and bad on other kinds, I need more variety. If it is bad on both, it is cheating or learning by heart.
I: How many tasks do you need?
Y: More important than the number is that they are different. 10,000 tasks from ten templates are ten tasks. I would rather have 2,000 real ones.
N: Three possible reasons, and for each one a test that separates it from the others.
@end

## On-policy distillation: the newer way {must}
Points are a poor teacher: after 2,000 tokens you get one number, right or wrong. Which of the 2,000 was the mistake? A strong teacher model can say more.

@steps
1. The **student** writes an answer, with all its own mistakes.
2. The **teacher** reads it and says for *each token* how likely it would have been for the teacher.
3. The student moves to the teacher at the places where they differ.
@end

```text file="How much information does one answer give?"
Reinforcement learning       1 number for 2,000 tokens
Distillation                 1 correction for each of the 2,000 tokens
```
In 2026, several large open models combine both: they train *specialists* with reinforcement learning, for math, code and tools, and then one student learns from all of them. The limit: a student rarely becomes better than its teachers in this step. So you still need the other way to get a good teacher.

## Which one, when? {must}
| You have | Use | Because |
|---|---|---|
| Good example answers | Learning from examples (SFT) | Always first |
| People who compare | DPO | Simple and stable |
| Only thumbs | KTO | Needs no pairs |
| A program that checks | GRPO | The points cannot be talked away |
| A stronger model, and its license allows it | Distillation | Most information for each token |
| A large team and years of experience | PPO, or mixtures | The most control |

@live The interviewer gives you a case
I: Our coding assistant writes working code, but developers say it is ugly.
Y: Two different things. "Works" can be checked by tests, "ugly" cannot. For the second, I collect pairs: two versions that both pass the tests, and developers choose. Then DPO. I must make sure that both versions work, or the model learns that nice code is more important than right code.
I: After that, it writes nice code that fails more often.
Y: I expected some of that, so I measure both. Then I mix: a round of GRPO on tasks with tests, together with a small part of the pairs. And I stop at the version where the test rate is as before and the developers still prefer the new one.
I: Developers disagree with each other in 35% of the pairs.
Y: Then a perfect model can reach at most about 65 to 70% agreement. I would look at the pairs with disagreement. Often the question is unclear. If two *teams* have different taste, it is not noise, and I need a rule from the company or two versions.
N: The best answers are about the data and not about the algorithm.
@end

## Judges that are models {extra}
People are slow and expensive. So a strong model can compare answers by written rules. This is called **RLAIF**, and with a list of principles **Constitutional AI**. It works well if the rules are clear. Know its typical mistakes: a model judge likes long answers, the first of two answers, and its own style. How to test a judge is on [Evaluation](#evaluation).

## What goes wrong in production {must}
@story An invented incident: the assistant that became a flatterer
A team uses the thumbs of its users as points. After two months, users give more thumbs up than ever. Then a doctor complains: the assistant agrees with wrong statements about medicines. People like to hear that they are right, and the model has learned it.
@end

This is called **sycophancy**. They now have a test with 300 wrong statements ("I read that antibiotics help against colds, right?"), and each new version must *disagree* with at least 95% of them. And user thumbs are only used for questions where a pleasant answer and a right answer are the same thing.

| What you see | Likely cause | What you do |
|---|---|---|
| Points rise, people are less happy | The judge has holes | Stop earlier, new pairs from the present model |
| Answers get longer and longer | The judge likes length | Compare only pairs of similar length, subtract points for length |
| All answers sound the same | Too much optimization, no variety | Stronger second brake, stop earlier |
| DPO: strange words | The chance of chosen answers has fallen too far | Smaller learning rate, mix with examples |
| GRPO: nothing is learned | Tasks too hard or too easy | Keep tasks with 10 to 80% right |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| First method for taste | DPO | Two models, stable | You reach its limit |
| Who writes the pairs | Your own present model | It must see its own mistakes | Each new version: write again |
| Points | A program, if possible | A judge can be tricked | Taste |
| When to stop | When *people* like it less | Points always rise | - |

@say
"RLHF trains a judge from human comparisons, and then the model learns to get more points, with two brakes: small steps, and not too far from the original. DPO leaves out the judge and directly makes the better answer more likely than the worse one. It is simpler, but the model never explores. GRPO lets the model try the same task many times and compares each try with the group's average. It fits when a program can check the result. For most products: examples first, then DPO, and GRPO for tasks that can be checked."
@end

### Research and sources
@refs
1. Ouyang et al., "Training language models to follow instructions with human feedback" (InstructGPT), 2022. People preferred the answers of a 1.3B model with this training over those of the 175B GPT-3 without it. What it means for you: this step can be worth more than a hundred times more weights. [Paper](https://arxiv.org/abs/2203.02155)
2. Schulman et al., "Proximal Policy Optimization Algorithms", 2017. The method with the limited step, tested on robots in simulation and Atari games. [Paper](https://arxiv.org/abs/1707.06347)
3. Shao et al., "DeepSeekMath", 2024. This paper introduced GRPO and used it to improve a 7B model on math tests, without the extra model that PPO needs. [Paper](https://arxiv.org/abs/2402.03300)
4. Ethayarajh et al., "KTO", ICML 2024. The authors learned from single judgments, good or bad, and reached results near or above DPO in several tests. [Paper](https://arxiv.org/abs/2402.01306)
5. Sharma et al., "Towards Understanding Sycophancy in Language Models", ICLR 2024. Five assistants agreed too often with the user, and the data showed one reason: people sometimes prefer a pleasant wrong answer to a right one. [Paper](https://arxiv.org/abs/2310.13548)
6. "A Survey of On-Policy Distillation for Large Language Models", 2026. An overview of the newer methods in which the student writes and the teacher corrects. [Paper](https://arxiv.org/abs/2604.00626)
@end

## Spot the mistake {must}
@q "DPO is reinforcement learning without the reinforcement."
It comes from the same goal, but it is ordinary training with fixed pairs. The model never tries anything.
@end
@q "The judge gave 3.2 points, so the answer is good."
Points have no fixed scale. Only differences for the *same* question, from the same judge, mean something.
@end
@q "GRPO needs no reward."
It needs no *estimate of the normal reward* (the critic). It still needs points for each try, from a program or a judge.
@end

## Check yourself {extra}
@q In a group of 16 tries, 12 are right. What does a right try get, and a wrong one?
The average is 0.75. Right: +0.25. Wrong: −0.75. The model learns more from the few mistakes than from the many successes.
@end
@q You have 5,000 pairs that were written by another company's model. Use them for DPO?
Carefully. Check the license. And your model learns little about its own mistakes. Better: take the *questions*, write new pairs with your model, and let people compare these.
@end
@q Two answers get 3.1 and 2.9 points from the judge. How sure is the judge that the first is better?
The difference is 0.2. 1 / (1 + e^(−0.2)) = 55%. That is almost a coin toss. Do not call this a victory, and do not use such pairs as clear training examples.
@end
@q In PPO, the critic expects 0.9 points for every question, whatever it is. What goes wrong?
For easy questions with 1.8 normal points, every answer looks excellent and is pushed up, also the weak ones. For hard questions with 0.3, every answer is pushed down, also the good ones. The model learns *which question* it got and not *what a good answer is*.
@end
