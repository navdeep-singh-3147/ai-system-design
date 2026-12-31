group: Concepts: how models learn
title: Training across many GPUs
lead: How 16,000 GPUs work on one model at the same time, why they wait for each other, and what happens when one of them breaks every three hours.
---
## The question behind this page
A company wants to train a model with 70 billion weights from the beginning, on 15 trillion tokens. One GPU would need about 500 years. With 16,384 GPUs, it could be ready in two weeks. But one GPU breaks every few hours, and all of them must work together, step by step. How do you organize this?

@html
<div id="lvUI"></div>
@end

## How long does it take? {must}
Training has three parts for each token: go through the model, compare the result, and go back to change the weights. Together this is about 6 operations for each weight and each token.

```text file="70 billion weights, 15 trillion tokens"
Work          6 x 70 billion x 15 trillion       = 6.3 x 10^24 operations
One H100      989 trillion per second in 16 bits, of which about 40% are really used
Time          4.4 million GPU-hours
On 16,384 GPUs                                   = 11 days
At $2.50 an hour (assumed)                       = $11 million
```
**Is this realistic?** Meta reported about 6.5 million GPU-hours for the 70B model of Llama 3, with about this amount of text. That is 17 days on 16,384 GPUs, and it means that about 27% of the speed was used, not 40. So the method is right, and our 40% is too friendly. Say this in the interview: "My formula gives 4.4 million. Real projects need maybe 1.5 times more, because of waiting, failures and tests."

## Three ways to divide the work {must}
@flow Which split solves which problem. Click a box.
col: q|What is too large?|look first|bx|Usually all three are needed at the same time.
col: a|Too much text|copies|t|Each group of GPUs has the complete model and reads other texts. After each step, all compare what they learned. ;; b|Layers too large|inside a server|b|Each GPU holds a part of each layer. They exchange data in every layer, so it must be in one server. ;; c|Too many layers|between servers|a|Server 1 has layers 1 to 20, server 2 has 21 to 40, and so on.
edge: q>a, q>b, q>c
@end

The second and third are the same as in [Models across many GPUs](#multi-gpu). The first is special for training, and it is the most important one.

### Copies that learn together
```text file="One step with 4 copies"
Copy 1 reads text A     "weight 17 should grow by 0.03"
Copy 2 reads text B     "weight 17 should grow by 0.01"
Copy 3 reads text C     "weight 17 should fall by 0.02"
Copy 4 reads text D     "weight 17 should grow by 0.02"

All exchange their numbers. The average is +0.01
All four change weight 17 by the same amount. So the four copies stay the same
```
The numbers "how much should each weight change" are called **gradients**. There is one for each weight. So for a 70B model, 140 GB must be exchanged in every step. This exchange is the reason why the network is so important in training.

### The memory problem
Each weight needs 16 bytes during training, not 2. For 70 billion weights, that is 1,120 GB, and one GPU has 80. The main idea to solve this is called **ZeRO** or **FSDP**: the copies do not all store the same things.

| What is stored | In every copy | Divided over 64 GPUs |
|---|---|---|
| Weights | 140 GB each | 2.2 GB each |
| Gradients | 140 GB each | 2.2 GB each |
| Memory of the training method and exact weights | 840 GB each | 13 GB each |
| Together | 1,120 GB. Impossible | 17.5 GB. It fits |

The price: when a GPU needs a layer, it must collect the weights from the others, use them, and throw them away again. So you pay with network traffic for memory.

There is a second way to save memory. During the way through the model, all results between the layers must be kept for the way back. You can throw most of them away and calculate them again later. This needs about 30% more calculation and much less memory. It is called **activation checkpointing**.

@live The interviewer pushes on the split
I: You have 512 GPUs, 64 servers with 8 each. How do you divide a 70B model?
Y: I split each layer over the 8 GPUs of one server, because only there the connection is fast enough. The weights with their training memory need 1,120 GB, and one server has 640. So I split the layers over two servers, 40 each. That makes 16 GPUs for one copy, and 32 copies. The memory is tight, so the copies also divide the training memory between them.
I: Why not simply give every GPU a piece of everything, with ZeRO, and no other split?
Y: That also works and is simpler to program. But then each layer is collected over the network again and again. With 512 GPUs it is still possible. With 16,000, the exchange gets too slow, so large projects combine all three.
I: You double the number of GPUs. Is it twice as fast?
Y: No. If I keep the amount of text for each GPU, one step does more, but the model does not learn twice as much from twice the text. If I divide the same text over more GPUs, each one has less to calculate, and the exchange stays the same. At some point, everybody only waits.
N: The candidate knew both limits: the network, and the fact that very large steps teach less.
@end

### What a step looks like in time
```text file="One step of 5 seconds, 16 GPUs for one copy, 1,024 copies (example)"
0.0 s    read the next texts                         prepared before, so 0 s of waiting
0.0 s    forward through the 80 layers               1.5 s      the 8 GPUs of a server talk after each layer
1.5 s    backward                                    2.9 s      gradients are ready layer by layer, last layer first
1.7 s    exchange begins ALREADY for the last layers            it runs beside the backward pass
4.4 s    rest of the exchange                        0.4 s      <- only this part is real waiting
4.8 s    change the weights                          0.2 s
```
The trick is in the fourth line. If the exchange began only after the backward pass, the step would take 7 seconds. Because it runs *beside* the calculation, most of it is hidden. That is why the question "does the exchange fit into the time of the backward pass?" decides if a network is fast enough:

```text file="Is the network fast enough?"
Each GPU holds 1/16 of the model: 140 GB / 16 = 8.8 GB of gradients
All-reduce sends and receives about 2 x 8.8 GB = 17.5 GB
Network of one GPU: 400 Gbit/s = 50 GB/s                             = 0.35 s
Time of the backward pass: 2.9 s                                      -> fits easily
With a network of 25 Gbit/s = 3.1 GB/s                               = 5.6 s      -> the GPUs wait
```

### Why "all-reduce" and not a boss who collects?
If 1,024 copies sent their numbers to one server, this server would receive 9 TB. In a **ring**, each GPU sends only to its neighbor, a small part at a time. After two rounds through the ring, everybody has the sum, and each one has sent only twice the size of the data, no matter if there are 8 or 8,000. The price is the waiting time around the ring, so large clusters combine a ring inside a server with a tree between servers.

## All wait for the slowest {must}
After each step, all GPUs exchange their numbers. So a step is as long as the *slowest* GPU needs.

```text file="16,384 GPUs, one step normally takes 5 seconds"
One GPU is 20% slower, because it is too hot      ->  every step takes 6 seconds
Loss: 16,384 GPUs x 1 second in every step        =  17% of the whole machine, because of one GPU
```
So a large training needs a program that only looks for slow GPUs. It compares the time of each one, *before* the exchange. After the exchange, all have the same time, and you see nothing. A slow GPU is replaced at the next save.

Other reasons for waiting:

| Reason | How you notice it | What you do |
|---|---|---|
| Reading the text is too slow | GPUs are idle at the start of each step | Prepare several steps in advance |
| A network cable is bad | One group is always late | Remove this server |
| Saving takes too long | Every 30 minutes, a long pause | Copy to memory first, write to storage in the background |

## One failure every three hours {must}
With 16,384 GPUs, something breaks every few hours. All GPUs need each other, so the whole training stops.

```text file="What one failure costs"
Notice that something is wrong               1 minute
Find the bad server and take a spare one     3 minutes
Load the last save on all GPUs               3 minutes
Repeat the work since the last save         10 minutes on average, if you save every 20 minutes
Together                                    17 minutes x 16,384 GPUs = 4,600 GPU-hours = $11,600
```
With eight failures a day, this is 2.3 hours, or almost 10% of the time. So there are three things to improve: save more often, notice faster, and start faster.

**How often should you save?** [GPU scheduling](#case-gpu-scheduler) shows the formula. The save itself has about 12 bytes for each weight, 840 GB. If all servers write their part at the same time, it takes less than a minute. If it is copied to the memory of the servers first, the GPUs wait only some seconds.

### Is the save complete?
```text file="A save that looks fine and is broken"
2,048 servers write their part. Server 811 fails in the middle
The folder "step-48000" exists, and 2,047 parts are there
Next day: a failure. The training loads step-48000 ... and stops, because a part is missing
```
The rule is the same as for [model weights](#case-weights): each part has a hash, and a small file "complete" is written at the very end, when all parts are checked. A save without this file does not exist. And keep the last three, because the newest one can also contain a *wrong* model.

### How often to save: the calculation
```text file="16,384 GPUs, a failure every 3 hours, a save costs 20 seconds of waiting"
Save every      Lost by saving        Lost by repeating (half of the time)      Together
  5 min          20 s / 300 = 6.7%      2.5 min / 180 min = 1.4%                  8.1%
 10 min          3.3%                    5 / 180          = 2.8%                  6.1%      <- near the best
 20 min          1.7%                   10 / 180          = 5.6%                  7.3%
 60 min          0.6%                   30 / 180          = 16.7%                17.3%
```
The best time is √(2 × cost of a save × time between failures) = √(2 × 20 s × 10,800 s) = 657 s, about 11 minutes. If the save becomes ten times cheaper (copy to memory first), the best time is 3.5 minutes, and the loss falls to 2%. So **the better investment is a cheaper save** and not a better formula.

## When nothing breaks, but the result is wrong {must}
The most dangerous failures do not stop anything.

| What happens | How you notice it | What you do |
|---|---|---|
| The error suddenly jumps up | A curve that everybody watches | Go back to a save from before, skip these texts, go on with smaller steps |
| A number becomes infinite | A check after each step | Skip this step |
| One GPU calculates wrong, without an error | Two GPUs calculate the same thing from time to time. Compare | Remove the GPU, go back to before |
| The model learns something bad from the data | Tests every few hours, not only at the end | Repair the data |

The third is called **silent data corruption**. It is rare for one GPU. With 16,000 GPUs over two months, you must expect it.

@live The interviewer pushes on a bad night
I: 03:00. The error jumps up. What do you do?
Y: A program should do the first part without me: stop, go back to the save from 30 minutes before the jump, and skip the texts in between. If it runs well, I look at it in the morning.
I: It jumps again, at the same place.
Y: Then it is not the texts, because I skipped them. I look for a GPU that calculates wrong: start again on other servers. If it is gone, one of the old ones was bad.
I: And if it jumps on other servers too?
Y: Then it is the settings: the steps are too large for this phase. I make them smaller and continue from an older save. That costs a day, but not the whole training.
N: Three possible causes: text, machine, settings. The candidate changed only one thing at a time, so each try taught something.
@end

## The text {extra}
15 trillion tokens are about 60 TB of text. What happens before the training decides more about the quality than the GPUs.

@steps
1. **Collect:** web pages, books, code, with the rights to use them.
2. **Remove copies.** The same text a thousand times is learned by heart. Similar texts are found with short fingerprints.
3. **Remove bad text:** advertising, broken pages, private data. A small model gives points for quality.
4. **Remove the test questions.** If they are in the training, all later tests are worthless.
5. **Mix:** how much code, how much Hindi, how much mathematics. This is tested with small models first.
@end

During the training, each GPU reads its own part, in an order that is fixed before. The save also stores the *position in the text*. Without it, after a restart, some texts are read twice and others never.

## The first day of a large run {must}
Most expensive mistakes are made on the first day. A list that experienced teams follow:

@steps
1. **A tiny run, one hour, on 64 GPUs.** Does the loss begin at ln(vocabulary)? Does it fall as in the small models?
2. **Kill it on purpose** and start again from the save. The loss must continue *exactly* where it was. If it jumps up, something was not saved: the position in the text, the memory of the optimizer, the random numbers.
3. **Another number of GPUs.** Can you load the save on 32 fewer GPUs? One day you must.
4. **Read 100 examples** as the model gets them: tokens, marks, borders between texts.
5. **Compare the speed with the plan.** If you planned 40% use and see 22%, find the reason *now*. 1% of a run with $11 million is $110,000.
6. **Who is on duty tonight?** With a phone number and a rule for what may be decided alone.
@end

@live The interviewer pushes on the plan
I: Your real use is 27% and not 40. Where do the 13 points go?
Y: I divide the time. Waiting for the exchange, waiting for the slowest GPU, reading data, saving, failures, and calculation that is slower than the paper says. I measure one step on ten GPUs, and I look at a whole day for failures.
I: You find: 6 points are failures and restarts, 4 points the slowest GPU, 3 points small things.
Y: Then failures first. 6 points are $1.6 million of an $11 million run at 40%. A faster notice and spare servers that wait with the program already loaded bring perhaps half of it. For the slow GPU, a program that compares times before the exchange and replaces the server at the next save.
I: The team wants to optimize the calculation instead.
Y: It is more fun, but it is in the 3 points. I would show them the table.
N: A budget of lost time, in points and in money. The work goes where the money is.
@end

## Do you really need this? {must}
| What you want | What you need | Cost |
|---|---|---|
| Another style, one task | LoRA, 1 GPU | Some dollars |
| A strong small model for one task | Distillation, 8 GPUs | Some hundred dollars |
| A model that knows a field, such as law | Continue the training of an open model with your texts | Thousands to a million |
| A new model from the beginning | Thousands of GPUs, a team of experts | Many millions |

For almost every company, one of the first three rows is right. In an interview at an AI lab, the last row is the question.

## What goes wrong in production {must}
@story An invented incident: the training that was too good
A team continues the training of an open model with legal texts. The test results rise from 61 to 89%. The head of the company announces it. Then a customer tries it, and it is not better than before. The legal test questions came from a public website, and this website was in the training texts.
@end

The model had learned the answers by heart. Since then, all texts are compared with all test questions before each training, and a part of the test is written new and never leaves the team.

| What you see | Likely cause | What you do |
|---|---|---|
| Every step is a little slower than last week | One slow GPU | Compare the times before the exchange |
| After a restart, the error is higher | Position in the text or the training memory was not saved | Save everything, test a restart in the first hour |
| GPUs are 100% busy, but tokens per second are low | They wait for data from others | Measure tokens per second, never "busy" |
| Too good to be true | Test questions in the training text | Compare and remove |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Split | Layers inside a server, groups of layers between servers, many copies | Each split uses the connection that fits | The model fits on one server |
| Memory | Divide training memory over the copies | 16 bytes for each weight | Small models |
| Save | Every 20 to 30 minutes, first to memory, with a "complete" mark | A failure every few hours | Failures become rare |
| Slow GPUs | Look for them all the time | One slows down all | Never |
| Small tests first | Train a 1B model with the same settings | Mistakes are cheap there | Never |

@say
"The work is 6 operations for each weight and token, which gives about 4.4 million GPU-hours here, and in real life more. I split each layer inside a server, groups of layers between servers, and then run many copies on different texts. After each step, all exchange what they learned, so the slowest GPU decides the speed. With 16,000 GPUs, something fails every few hours. So I save every 20 to 30 minutes, keep spare servers, and test a restart before I start."
@end

### Research and sources
@refs
1. Meta, "The Llama 3 Herd of Models", 2024. The authors describe the training of a 405B model on 16,384 H100 GPUs. In 54 days, there were 419 unplanned stops, about one every three hours, and more than half came from GPUs and their memory. Still, more than 90% of the time was used for training, because almost all restarts were automatic. What it means for you: failures are normal, and automatic repair decides how much of your money is used well. [Paper](https://arxiv.org/abs/2407.21783)
2. Rajbhandari et al., "ZeRO", SC 2020. The authors saw that each copy stores the same training memory, and divided it over all copies. With this, they trained models with 100 billion weights on 400 GPUs, about eight times larger than what was possible before. What it means for you: today's tools have this built in. You should know what it exchanges: memory for network traffic. [Paper](https://arxiv.org/abs/1910.02054)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The model has 70 billion weights at 2 bytes, so 140 GB are enough for training."
Training needs about 16 bytes for each weight, 1,120 GB, and more for the results between the layers.
@end
@q "With twice the GPUs, we need half the time."
The exchange between the GPUs stays, more GPUs mean more failures, and very large steps teach less. Expect clearly less than twice the speed.
@end
@q "One GPU of 16,000 is 20% slower. That is not important."
All others wait for it in every step. You lose about 17% of everything.
@end
@q "We save every six hours to save time."
With a failure every three hours, you may never reach the next save. You would repeat the same hours again and again.
@end

## Check yourself {extra}
@q How would you test the restart before a training of two months?
Train for one hour, stop one server on purpose, let the system restart, and compare the curve with a run without a stop. They must be almost the same. Then do it during a save. This test costs a few hundred GPU-hours and can save millions.
@end
@q Why not use cheaper GPUs that the provider can take away at any time?
For one large training, all GPUs must run together. If the provider takes 8 of 1,000, all stop. For many small, independent trainings, such GPUs are good: each one only loses its own last minutes.
@end
@q A failure every 3 hours, a save costs 2 seconds of waiting. How often do you save?
√(2 × 2 × 10,800) = 208 seconds, about every 3.5 minutes. You lose 1% for saving and 1% for repeating.
@end
@q After a restart, the loss is 0.03 higher and needs 500 steps to come back. What was probably not saved?
The two memories of Adam. The weights are right, but the optimizer has forgotten the usual size of each gradient and must learn it again. If the loss stayed *lower* than before, the texts are being read a second time: the position was not saved.
@end
