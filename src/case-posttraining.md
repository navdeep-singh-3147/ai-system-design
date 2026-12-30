group: Cases · Rank 17
title: Design a post-training pipeline
lead: A base model can continue text, but it cannot help anybody. Design the system that turns it into an assistant, every few weeks, with people, machines and tests working together.
meta: 45-minute design round, mostly at AI labs
---
## The question {must|1}
> "You get a base model with 70 billion weights. Design the pipeline that makes a good assistant from it, and repeat it every month."

**What it really tests.** Do you know the steps after pre-training, and why their order matters? Can you design the system for reinforcement learning, where writing and learning compete for GPUs? And do you see when a model becomes better at the test and worse for people?

**Read these first:** [Fine-tuning and reinforcement learning](#fine-tuning), [Evaluation](#evaluation). The basic methods are explained there. This page is about the pipeline.

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design the pipeline that makes an assistant from a base model.
W: "SFT, then RLHF."
S: "Those are the methods. What should the assistant be good at? ... Conversation, code and tools. So three kinds of learning: from examples for the form, from comparisons for taste, and from checked tasks for code and tools. Around these I need two things that decide the success: a data system that knows where each example comes from, and tests that nobody trains on. And it runs each month, so everything must be repeatable."
N: The candidate names the methods in half a sentence and moves to what is difficult: data and tests.
---
T: 6
Q: What does it cost?
W: "Many GPUs for weeks."
S: "Less than people think. Learning from 100,000 examples of 1,000 tokens, three rounds, is about 90 GPU-hours, 11 hours on one server. The reinforcement part: 300 rounds of 11 minutes on 128 GPUs are 55 hours, 7,000 GPU-hours, $17,600. And people: 50,000 comparisons of three minutes are 2,500 hours, at $30 that is $75,000. Experts who write examples cost even more. So human judgment is the most expensive material. The system must not waste it."
N: Knowing where the money goes. Everything about data quality later is justified by this number.
---
T: 13
Q: Why this order: examples, comparisons, tasks?
W: "That is how it is done."
S: "Because each step needs what the one before gives. A base model does not even answer a question, so there is nothing to compare. After examples, it answers, and people can choose the better one. For checked tasks, it must solve at least some of them, or there is no signal. If 0 of 16 tries are right, it learns nothing. And after the tasks, I add a short round for style again, because the tasks make the answers strange: too long, or mixed languages."
N: The reason for the order, and an honest side effect of the last step.
---
T: 19
Q: Design the reinforcement learning system.
W: "The model writes, a reward model gives points, we update."
S: "It is two systems in one. Writers are an inference cluster: 64 GPUs that make 16,000 tries per round. Learners are a training cluster: 64 GPUs. Between them is a queue with the finished tries, and in the other direction, new weights, 140 GB each round. If they work one after the other, half of the GPUs always wait, 20 minutes per round. With the queue, both work all the time, and a round takes 11. The price: the writers use weights that are one round old."
N: The candidate sees a producer and a consumer. After that it is a normal system design problem.
---
T: 26
Q: How old may the weights be?
W: "It does not matter."
S: "It does. The method assumes that the tries come from the current model. One round old is fine. With five, the learning becomes unstable. So each try carries the version of its weights, and the learner throws away what is older than two rounds. That also limits the queue."
N: Version on each piece of data, and a clear rule.
---
T: 31
Q: The success rate in code jumps from 48 to 71% overnight. Do you celebrate?
W: "Yes!"
S: "No, I look for the hole. I read 50 tries. Probably the model changed the test files, or found the expected output. A real improvement is slow, one point per round or less. So there is an alarm: a jump of more than 5 points stops the run until a person has read some tries."
N: The jump is a warning and not a success. The alarm is a program, not a person who watches.
---
T: 37
Q: When is the new model ready for users?
W: "When the benchmarks are better."
S: "Four gates. Own tests by kind, no kind worse by more than one point. Safety tests, both halves: dangerous, and only dangerous-sounding. People compare 1,000 answers with the old model, blind. Then 1% of the users for a week. The third is important, because the model has learned to please the judge model, but not the people."
N: "It learned to please the judge" is why step three must be people.
---
T: 42
Q: Next month, a new base model comes. What can you use again?
W: "We start again."
S: "The data and the tests stay. That is the real property of the team. The weights are thrown away. The comparisons are partly old: they compare answers of the old model, which the new one would never write. So about a third of them is made new each month, from the new model's answers."
N: "The data stays, the weights go" shows long experience in one sentence.
@end

## The answer in one minute {must|1}
@say
"Three steps, in this order: examples teach the form, comparisons teach taste, and checked tasks teach solving. Then a short round for style. The GPUs cost about $20,000 and the people more than $150,000, so the data system is the center: each example has a source, a version and a check. The reinforcement part is an inference cluster and a training cluster with a queue between them, so nobody waits, and each try carries the version of its weights. A sudden jump in the points stops the run, because it is usually a hole. The gates are own tests, safety, people who compare blind, and 1% of the users."
@end

## Requirements {must|2}
| Requirement | Target | What it decides |
|---|---|---|
| Rhythm | A new model each month, two weeks from start to gate | Everything is automatic and repeatable |
| Better | People prefer the new one in at least 55% of the pairs | Blind comparison as a gate |
| Never worse | No kind of task loses more than 1 point | Tests by kind |
| GPUs | 128 for one week | Writers and learners at the same time |
| Repeat | A model can be made again from its recipe | Versions of data, code and settings |
| Stop | A bad run is noticed in one hour, not in three days | Alarms, small tests during the run |

## How big is it? {must|3}
```text file="Each step, 70B model, H100 GPUs (estimated)"
1. Examples       100,000 x 1,000 tokens x 3 rounds           88 GPU-hours       $220       + writing them
2. Comparisons    50,000 pairs x 1,000 tokens x 2 answers     60 GPU-hours       $150       + judging them
3. Checked tasks  300 rounds x 11 minutes x 128 GPUs       7,040 GPU-hours    $17,600
4. Tests          20 times during the runs                   400 GPU-hours     $1,000
People            50,000 comparisons x 3 minutes = 2,500 hours at $30         $75,000
                  5,000 examples written by experts x 20 minutes at $60      $100,000
```
**So what?** People cost nine times more than all GPUs. Two consequences: never ask people what a program can check, and never throw away a judgment. Store it so that it can be used again next month.

## Architecture {must|5}
@flow The pipeline. Click a box for the reason, the alternative and the trap.
col: d|Data store|versions, sources|bx|Each example: from where, who checked it, for which purpose, which rights.|Can be used again, and removed.|Files in folders.|Nobody knows what is in the model.
col: e|Examples|form|t|100,000 good answers. The model learns to answer.|First step.|-|-
col: c|Comparisons|taste|a|"A is better than B." DPO.|Polite, clear, right length.|Reward model and PPO.|More complicated, tricks the judge.
col: r|Checked tasks|solve|r|Code, math, tools. The model tries, a program checks.|Learns more than people can show.|More examples.|Only as good as the examples.
col: t|Tests|secret|b|By kind, safety, people compare blind.|Nobody trains on them.|Public tests.|They are in the training data.
col: u|Users|1%, then all|bx|Feedback goes back into the data store, after a check.|-|-|-
edge: d>e, e>c, c>r, r>t, t>u, u>d_:new data
@end

@flow Inside the step "checked tasks". Click a box.
col: k|Tasks|50,000|bx|With a value for difficulty. Those that are always or never solved are taken out.|-|-|-
col: w|Writers|64 GPUs|b|An inference cluster. 1,000 tasks × 16 tries.|About 10 minutes.|-|-
col: x|Checkers|1,000 closed VMs|a|Run the code, compare the result.|On CPUs, at the same time.|On the GPU servers.|Code from the model next to the weights.
col: q|Queue|tries with version|t|Holds at most two rounds.|Nobody waits.|One after the other.|Half of the GPUs do nothing.
col: l|Learners|64 GPUs|r|Take the tries, change the weights.|About 9 minutes.|-|-
edge: k>w, w>x, x>q, q>l, l>w_:new weights, 140 GB
@end

## One month, start to finish {must|3}
| Day | What happens | Decision |
|---|---|---|
| 1 to 5 | New data: 15,000 comparisons from last month's weak kinds | People check 5% of it twice |
| 6 | Examples, 11 hours on one server | Small test: does it answer in the right form? |
| 7 | Comparisons, one hour on 64 GPUs | Is the length of the answers still normal? |
| 8 to 10 | Checked tasks, 55 hours | Test every 25 rounds. Stop at the best point, not at the end |
| 11 | Short round for style | Compare with day 7 |
| 12 to 14 | Gates: tests, safety, 1,000 blind comparisons | Go or no |
| 15 to 21 | 1% of the users | Then all |

```json file="The recipe. With this, the model can be made again"
{
  "model": "assistant-2027-01",
  "base": "base-70b-v3",
  "steps": [
    {"kind": "examples",    "data": "sft-2027-01 (100,214)", "rounds": 3},
    {"kind": "comparisons", "data": "pairs-2027-01 (50,031)", "method": "DPO"},
    {"kind": "tasks",       "data": "tasks-code-v9, tasks-tools-v4", "rounds": 300, "best_round": 225}
  ],
  "code": "a91c22e", "tests": "gate-v14"
}
```
`best_round: 225` is not a mistake. After round 225, the points still went up, but the tests did not.

## Deep dive: the data store {must|5}
**The problem.** After six months, there are 400,000 examples from 30 sources. One supplier of data has copied answers from a competitor's model. Which of our models contain them?

```json file="One comparison in the store"
{
  "id": "p-88121", "question_from": "users, 1% sample, names removed",
  "answers": ["assistant-2026-12", "assistant-2026-12"],
  "better": "A", "judged_by": ["person-31", "person-77"], "agree": true,
  "reason": "B invents a date",
  "rights": "internal", "in_tests": false,
  "used_in": ["assistant-2027-01"]
}
```
With `used_in`, the question above is one query.

**What people should judge.** Not chance pairs. The best ones are where it is not clear:

| Pair | Worth |
|---|---|
| Both answers almost the same | Little. People press by chance |
| One is clearly nonsense | Little. The model knows that already |
| Two good answers with a different idea | High |
| The judge model says A, and it is not sure | High. The person teaches both |

@live The interviewer pushes on data
I: Judging by a model costs a hundredth. Why people at all?
Y: I use both. A model judges 500,000 pairs, people 50,000. People judge the unclear ones, and a sample that shows how good the judge model is. If I use only the model, my assistant learns the taste of the judge: long answers, many lists. After three months, that is all it can do.
I: Two people disagree in 35% of the cases.
Y: Then the instruction is unclear. I look at the pairs: often one takes "more complete" and the other "shorter". We decide this as a product question, write it down with examples, and they agree more. Pairs with no agreement are not used for training. They would only teach noise.
N: The disagreement was read as a sign about the instruction and not about the people.
@end

## Deep dive: nobody waits {must|5}
```text file="One round, two ways"
One after the other     write 10  | check 1 | learn 9 | send 0.3        = 20 minutes. Each half works half of the time
With a queue            writers:   round 7      round 8      round 9
                        learners:         round 6      round 7      round 8     = 11 minutes per round
300 rounds: 100 hours or 55 hours. Saved: 45 hours x 128 GPUs x $2.50 = $14,400
```
**A third way:** all 128 GPUs write, then all 128 learn. In theory, that is just as fast as the queue: 5 + 1 + 5 minutes. But each change of role takes about two minutes, because the memory for training must be loaded and removed again. That makes 15 minutes per round. For small models, where the change takes seconds, this way is simpler and good enough.

**The long tail.** Most tries have 2,000 tokens, and a few have 16,000. A round is as slow as its longest try:

| Way | Result |
|---|---|
| Wait for all | 10 minutes become 25 |
| Cut at 8,000 tokens and count as wrong | Fast, but the model learns: long thinking is bad |
| **Late ones go into the next round** | Fast, and nothing is lost. They are one version older |

**The sizes must fit.** If the learners are faster, they wait for tries. Look at the queue: always empty means more writers, always full means more learners. As answers become longer during the training, this moves. So 16 of the 128 GPUs can change sides.

@live The interviewer pushes on failure
I: A writer server dies in round 140.
Y: Not a problem. Its 1,000 tries are missing, and other writers take them. Writers have no state. If a learner dies, that is different: all learners need each other. They go back to the last save, 10 rounds ago at most, and the queue is emptied, because its tries belong to newer weights than the learners now have.
I: And the 1,000 checkers?
Y: Closed VMs, as in [case 12](#case-sandbox). If one hangs, the try counts as "no result" and not as wrong. This is a small detail with a large effect. If a broken checker says "wrong", the model learns that a right solution is bad.
N: "No result is not wrong" is a mistake that has really destroyed training runs. Excellent.
@end

## Deep dive: when better points are worse {must|4}
```text file="What the team sees at the gates (invented)"
                              old      new
Code, own tests               61%      70%      + 9
Tools                         74%      78%      + 4
Conversation, model judge     --       58% prefer new
Conversation, people          --       47% prefer new       <- people like the OLD one more
Average length of answers     210      390 tokens
```
The judge model likes the new one, people do not. The length shows why. The reward was for complete answers, and the judge model takes "long" for "complete".

**Repair.** Compare only pairs with a similar length, or give a small minus for each extra token. Then make the comparisons step again, and not the complete pipeline.

**Protection for all months:** four numbers are always on one page: points, people's opinion, length, share of refusals. If the points go up and one of the other three moves, look at examples.

@live The interviewer pushes on forgetting
I: After the code training, the model is worse in Hindi.
Y: That is normal. What is not trained gets weaker. Two tools: in each round, 10% of the learning is from old, mixed data, so that nothing is forgotten. And small tests of all kinds every 25 rounds, so I see it on the first day.
I: You find it at the gate, on day 13. Start again?
Y: No. Mix two sets of weights: 80% new and 20% from day 7. That is one hour of work, and often brings back most of Hindi and loses little code. It sounds strange, but it works well when both come from the same start. If it is not enough, a short round with Hindi examples.
N: Mixing weights is a practical trick from real labs. It also shows a calm reaction under time pressure.
@end

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| The model finds a hole in the checker | Points jump | Alarm at +5 points, people read 50 tries, tests outside of the VM |
| Test questions are in the training data | Everything looks good | Compare all data with the tests before the start |
| The learning becomes unstable | Text becomes nonsense | Back to the last good save, smaller steps |
| Bad data from a supplier | Hidden in the model | `used_in`, take it out, make the next model without it |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: post-training v1"
 1.  Start with reinforcement learning, because it is the strongest method.
 2.  Writers and learners use the same 128 GPUs, one after the other.
 3.  If a checker does not answer in time, the try counts as wrong.
 4.  Tasks: the 1,000 most difficult ones, because the model learns most from them.
 5.  A judge model gives all points. No people, to save money.
 6.  We train until the points do not rise any more.
 7.  All user chats of the month go into the training.
 8.  Released is the model with the best average over all tests.
```
@q Line 1: what does the base model do with a task?
It continues the text, for example with more tasks. No try is right, so there is no signal. Examples first.
@end
@q Line 2: what do 64 GPUs do at any moment?
If the GPUs are split, half of them wait. If all change their role, they do it 600 times, and each change costs about two minutes. Use two groups with a queue.
@end
@q Line 3: what does the model learn from a broken checker?
That good solutions are bad. Count it as no result.
@end
@q Line 4: what happens at 0 of 16?
Nothing. Take tasks that are solved in 10 to 90% of the tries.
@end
@q Line 5: what will the answers look like after three months?
As the judge likes them, mostly long. People must judge a part.
@end
@q Line 6: what is the best point?
Earlier. After it, the points rise and the quality falls. Use tests that are not part of the reward.
@end
@q Line 7: name two problems.
Private data, for which you may have no permission, and bad answers of the old model as examples. **You would train your own mistakes.**
@end
@q Line 8: what does the average hide?
Hindi. No kind may get worse by more than a point.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Order | Examples, comparisons, tasks, short style | Each needs the one before | - |
| Comparisons | DPO, people for unclear pairs | Simple, people are expensive | A team with much experience: PPO |
| Reinforcement | Writers, queue, learners | 11 and not 20 minutes per round | Small models: one server is enough |
| Stop | At the best test, not at the best points | Points can be tricked | - |
| Property | Data and tests stay, weights go | A new base comes each year | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | What it should be good at, three steps | "Data and tests decide" |
| 6 to 13 | Cost of GPUs and people | "Human judgment is the most expensive material" |
| 13 to 31 | Writers, queue, learners | "A producer and a consumer" |
| 31 to 42 | Jumps, gates, what people say | "A jump is a warning" |
| 42 to 45 | Next month, decision log | "The data stays, the weights go" |

## Follow-up questions {extra|3}
@q How do you teach the model to use tools?
With checked tasks: a small copy of a shop with a database. The model gets a request, uses the tools, and code compares the database at the end. A try has several steps, so writers wait for tools. That makes the rounds longer, and more tries must run at the same time.
@end
@q How do you teach it to say "I do not know"?
Ask the model the same question 10 times before the training. If it gives 10 different answers, it does not know. Make examples for these with "I am not sure". For questions it always answers right, keep the answer. So it learns to look at its own knowledge.
@end
@q The company has only 8 GPUs. What is possible?
Take an open assistant model, not a base model. Add LoRA with some thousand examples, and perhaps DPO. That is most of the use for a normal company. Reinforcement learning is possible with an 8B model.
@end
@q How do you protect against a model that becomes dangerous by training?
Safety tests during the run and not only at the end, a part of safety examples in each step, and no release without the safety gate. The team for safety can stop a release, and it does not report to the team that trains.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | SFT and RLHF | Why this order | What it should be good at, data and tests as property |
| System | A training job | Writers and learners | Queue, version of the tries, tail, changing sides |
| Quality | Benchmarks | Own tests by kind | Points against people, length, forgetting |
| Data | Collect more | Sources and versions | Which pair is worth a judgment |

@keys Remember these five
- Form, taste, solving: in this order.
- People cost nine times more than the GPUs. Do not waste judgments.
- Writers and learners with a queue: a producer and a consumer.
- A jump in the points is a hole until you have read the tries.
- The data and the tests stay. The weights go.
@end

@refs
1. Lambert et al., "Tulu 3: Pushing Frontiers in Open Language Model Post-Training", 2024. A research team published its complete pipeline, with data, code and tests: examples, then comparisons with DPO, then reinforcement learning with answers that a program can check. What it means for you: this is the best public example of the order on this page, and you can read each decision. [Paper](https://arxiv.org/abs/2411.15124)
2. Gao et al., "Scaling Laws for Reward Model Overoptimization", 2022. The authors measured what happens when a model is trained longer and longer against a judge model. The points of the judge rise, and the true quality first rises and then falls. What it means for you: stop earlier than the points tell you. [Paper](https://arxiv.org/abs/2210.10760)
3. The sources for DPO, PPO and reinforcement learning with checked tasks are on the page [Fine-tuning and reinforcement learning](#fine-tuning).
@end
