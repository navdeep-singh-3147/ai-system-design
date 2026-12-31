group: Cases · Rank 18
title: Design large-scale LLM training
lead: 16,384 GPUs work on one model for weeks. Something breaks every three hours, and each percent of lost time costs $160,000. Design the system that keeps it going.
meta: 45-minute design round, mostly at AI labs
---
## The question {must|1}
> "We want to train a 70B model from the beginning on 15 trillion tokens. You have 16,384 GPUs. Design the training system."

**What it really tests.** Can you divide the work so that each part of the network does what it is good at? And do you design for failure as the normal state? The mathematics of learning is only a small part. This is a question about a large machine that must not stand still.

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Training across many GPUs](#training-scale) | Many copies of a model read different text and exchange what they learned after each step. All wait for the slowest. Something breaks every few hours, so the state is saved all the time. | Copies, exchange, saves: used for one design |

**Helpful for deeper questions, not required:** [How a network learns](#how-learn), [Pretraining, data and scaling laws](#pretraining), [Models across many GPUs](#multi-gpu), [Debugging a training run](#ml-debugging).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a training system for a 70B model on 16,384 GPUs.
W: "We use PyTorch with FSDP and start the job."
S: "Two numbers first. The work: 6 times 70 billion times 15 trillion operations. With 40% real use, that is 4.4 million GPU-hours, 11 days. Real projects reported about 6.5 million, so I plan 17 days and $16 million. So each percent of lost time is $160,000. My design has one goal: tokens per second, all day, for 17 days. Not the peak of the first hour."
N: The candidate has a formula, corrects it with a known real value, and turns it into the goal of the design.
---
T: 7
Q: How do you divide the model?
W: "Data parallel, tensor parallel, pipeline parallel."
S: "I follow the network. Inside a server, GPUs are connected with 900 GB per second, between servers with 50. Cutting a layer needs data in every layer, so only inside a server: 8 ways. The memory of one server is not enough for training, so two servers share the layers: 40 and 40. That is one copy on 16 GPUs. And then 1,024 copies, each with other text."
N: The names are the same in both answers. The strong one gives the reason, a number, and the result.
---
T: 14
Q: How long do the copies need to exchange what they learned?
W: "The network is fast."
S: "140 GB of changes, divided over 16 GPUs, are 8.75 GB for each. In an exchange over all copies, each GPU sends and receives about twice that, 17.5 GB. With 50 GB per second, that is 0.35 seconds. A step takes 5 seconds, so 7%. And most of it can run while the GPU still calculates the other layers. So the network is not the limit, as long as *every* cable is good."
N: Six numbers, one conclusion. And then the important condition.
---
T: 20
Q: One cable is bad, and transfers at half speed.
W: "We do not notice it, it is one of thousands."
S: "All wait for it. The exchange takes 0.7 seconds for *everybody*. So before the start, each server passes a test: calculate, memory, and speed to its neighbors. The slowest 2% do not take part. And during the training, a small program compares for each GPU how long it takes *before* the exchange. Afterwards, all look the same."
N: "Before the exchange" is the detail that separates people who did this from people who read about it.
---
T: 26
Q: Something breaks every three hours. What happens then?
W: "We load the last checkpoint."
S: "Let me count what it costs. Notice: 1 minute. Take a spare server: 3. Load: 3. Repeat what was lost: on average half of the time between two saves, so 10 minutes. Together 17 minutes, eight times a day, 9% of everything, $1.5 million. So I improve each part. Spare servers that already have the program loaded. The save from the memory of the neighbors and not from the storage. And a save every 10 minutes. Then it is 8 minutes and 4%."
N: A failure is divided into four parts, and each has its own improvement.
---
T: 33
Q: How often do you save? More often is better?
W: "Every hour, because it takes time."
S: "There is a best point: the square root of 2 times the cost of a save times the time between failures. If a save costs one minute and failures come every three hours, that is 19 minutes. If I first copy to the memory of the server, the pause is 10 seconds, and the best point is 8 minutes. So a faster save helps twice."
N: The formula, two results, and what follows from it.
---
T: 38
Q: On day 9, the error stops falling. No machine is broken.
W: "We wait."
S: "I have three suspects: text, machine, settings. First I test the same save on other servers with other text. If it falls again, it was one of the two, and I change one back. If not, it is the settings: the steps are too large, so I make them smaller. Meanwhile, I let the main training continue for two hours, because the result may be needed, and I have the save."
N: One change at a time, and a decision about what the expensive machine does in the meantime.
---
T: 43
Q: What do you do in the week before the start?
W: "We test the code."
S: "Four things. A model with 1 billion weights with the same settings, to the end. The large model for one day on all GPUs, with failures that I cause myself: pull a server, delete a save. A restart that must continue with exactly the same error value. And one page with who decides at night. $1 million for this week is cheap, when 16 follow."
N: The rehearsal with caused failures is what serious teams do. A great end.
@end

## The answer in one minute {must|1}
@say
"The work is 4.4 million GPU-hours by the formula and about 6.5 in reality, so 17 days and $16 million. Each layer is cut inside a server, two servers share the layers, and 1,024 copies read different text. The exchange takes 0.35 of 5 seconds. Something breaks every three hours, so the design is about recovery: spare servers that are ready, saves in memory every 8 to 10 minutes and in the storage every 30, and a program that finds slow GPUs before the exchange. I measure tokens per second over the whole day. And before the start, I cause every failure once myself."
@end

## Requirements {must|2}
### What to ask
1. Which size, how much text, which GPUs, which network?
2. Is the text ready, or part of the question?
3. Is there a date? Or a budget?
4. Do we have the machines alone, or with others?
5. Dense model, or mixture of experts?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Ready | 17 days | 6.5 million GPU-hours on 16,384 GPUs | 10.5 million tokens per second on average |
| Useful time | Over 95% | 1% is $160,000 | Fast recovery, spare servers |
| Lost work at a failure | Under 10 minutes | Failures come every 3 hours. 10 minutes are 5% | Saves in memory |
| Same result | A restart continues exactly | Otherwise you can never tell a failure from bad learning | Position in the text, random numbers, all are saved |
| Bad learning | Noticed in 30 minutes | After 30 minutes, a bad run has cost $20,000 | Alarms on the error, tests every 3 hours |
| At night | No person needed for 90% of the failures | Eight failures a day, three of them at night | Automatic repair |

## How big is it? {must|3}
```text file="Time and money"
6.5 million GPU-hours / 16,384           = 397 hours = 17 days
15 trillion tokens / 17 days             = 10.5 million tokens per second
A step of 5 seconds                      = 52 million tokens, 51,000 for each copy. About 290,000 steps
Money: 6.5 million x $2.50               = $16 million.  1% = $160,000
```
```text file="Data that moves"
Exchange in each step                    17.5 GB for each GPU, 0.35 seconds
One save (weights + training memory)     840 GB
Saves to storage every 30 minutes        40 TB a day. Keep the last 3 and one for each day: 17 TB
Text to read                             10.5 million tokens per second = 42 MB per second. Almost nothing
```
**So what?** The text is no problem at all. The saves and the exchange are. Beginners often design a large system for reading data, because it is familiar. Here, one normal server could read it.

## Architecture {must|5}
@flow The training machine and what is around it. Click a box.
col: t|Text|cleaned, fixed order|bx|60 TB, divided before the start. Each copy knows its part and its position.|A restart continues exactly.|Random reading.|Texts twice or never.
col: g|Training|1,024 copies x 16 GPUs|r|2,048 servers in one program.|-|-|- ;; p|Spare servers|40, warm|t|2%. Tested, program loaded.|A change in one minute.|Repair first, then continue.|Hours for 16,384 GPUs.
col: m|Save in memory|every 8 minutes|b|Each server keeps its part, and a copy of a neighbor's part.|10 seconds of pause.|Only storage.|Longer pause, so fewer saves. ;; w|Watcher|slow, silent, broken|a|Compares all servers every step. Takes one out by itself.|Nobody can watch 2,048 servers.|Alarms to people.|20 minutes at night.
col: s|Storage|every 30 minutes|bx|In the background from memory. With "complete" at the end.|For large failures.|-|- ;; e|Tests|every 3 hours|t|On 64 other GPUs, from the save.|Shows if it really learns.|At the end.|17 days for nothing.
edge: t>g, p>g, g>m, w>g_:replace, m>s, s>e
@end

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Training program | Megatron-LM, or PyTorch with its own parallel parts | All three cuts are ready and tested | Special model |
| Exchange between GPUs | NCCL over InfiniBand or fast Ethernet | Made for this | - |
| Starting on 2,048 servers | Slurm or Kubernetes with "all or nothing" | See [case 4](#case-gpu-scheduler) | - |
| Text | Tokens in large files, with an index | Position = one number | - |
| Save in memory | An own small part, or an open library | The difference between 17 and 6 minutes | Under 500 GPUs: storage is enough |
| Storage | A parallel file system such as Lustre or WEKA | 840 GB in under a minute | - |
| Watcher | Own program, time of each server for each step | Nobody sells this for your cluster | - |

## One failure, second by second {must|4}
Day 6, 02:14. A GPU in server 811 has a memory fault.

```text file="With this design"
02:14:07   Server 811 does not finish its step. All others wait at the exchange
02:14:37   Watcher: no sign from 811 for 30 seconds, all others are fine -> 811 is out
02:14:40   Stop the step on all servers. The programs keep running, only the step is thrown away
02:14:45   Spare server 2,051 takes the place of 811
02:15:20   It loads the part of 811 from the neighbor, who had a copy: 280 GB, a few seconds
02:15:40   All others go back to their own save in memory from 02:09
02:15:45   Training continues. Lost: 98 seconds of standing and 5 minutes of work
02:20      811 is tested by itself. Memory fault confirmed, ticket for the technician
```
Nobody was woken up. In the morning, the report says: "2 failures, 13 minutes lost, both servers replaced."

```text file="The same failure without it"
02:14   All GPUs wait. After 10 minutes, a time limit ends the program with an error
02:25   An alarm wakes an engineer. 02:50   She has found server 811
03:05   New start: load the program on 2,048 servers, read 840 GB from storage
03:20   Training continues from the save at 01:30.  Lost: 110 minutes x 16,384 GPUs = 30,000 GPU-hours = $75,000
```

### Edge cases on this path
| Case | What happens |
|---|---|
| The spare server is broken too | It was tested an hour ago, but it happens. The next one is taken. 40 are there |
| The neighbor with the copy fails at the same time | All go back to the save in storage, up to 30 minutes old |
| The failure comes during a save | This save has no "complete" mark. The one before is used |
| A network switch fails: 64 servers at once | The 40 spare servers are not enough. The training continues with fewer copies: 1,012 and not 1,024. A little slower, but it continues |
| A server fails three times in a week | It does not come back, although each test says "fine" |
| The time limit is too short | A slow save looks like a failure. All stop for nothing. Limit = 5 times the slowest normal step |

The fourth row needs a program that can work with another number of copies. If it can only run with exactly 1,024, one broken switch stops 16,000 GPUs for hours.

## Deep dive: dividing the model {must|5}
**The problem.** 70 billion weights need 1,120 GB during training. A server has 640 GB. And three connections have very different speeds.

| Connection | Speed | What may use it |
|---|---|---|
| Inside the GPU | 3,350 GB/s | Calculating |
| Between the 8 GPUs of a server | 900 GB/s | Cutting a layer: data in every layer |
| Between servers | 50 GB/s for each GPU | Handing over between groups of layers, exchange once per step |

@steps
1. **Cut each layer into 8**, inside one server.
2. **Share the 80 layers between 2 servers.** At the border, one small piece goes over the network for each part of the text.
3. **Repeat 1,024 times** with different text.
4. **Memory:** 1,120 GB on 16 GPUs are 70 GB for each. That leaves only 10 GB for the work in between. Too tight. So the largest part, the training memory of 560 GB, is divided over 4 copies: 9 GB and not 35 for each GPU. Now each GPU holds 44 GB, and 36 are free.
@end

```text file="Why two servers do not simply wait for each other"
Server 1 works on layers 1-40, then server 2 on 41-80. Alone, each would wait half of the time
So the text of a step is cut into 16 small parts:
Server 1:  part1  part2  part3  part4 ...
Server 2:         part1  part2  part3 ...        waiting only at the beginning and the end: 1 of 17, about 6%
```

@live The interviewer pushes on choices
I: Why not one server per copy, with a trick to save memory?
Y: Possible: divide everything over many copies with ZeRO, and calculate results again to save memory. Then each server must collect weights from others for every layer, over the slow network. At this size, that costs more than the 6% waiting of my way. For 256 GPUs, I would choose the simple way, because it is much easier to operate.
I: The model is a mixture of experts. What changes?
Y: The experts are divided over GPUs, and each token must travel to its expert, in every layer. So the traffic goes from "once per step" to "every layer", between many GPUs. The network becomes the limit, and I must place the experts of one layer as near as possible. The rest stays the same.
N: The second answer follows the data. That works for each new architecture, also for one that the candidate has never seen.
@end

### One step, second by second
```text file="5 seconds on GPU 5 of server 811"
0.0 s    takes its next 51,000 tokens (already in memory, 10 steps in advance)
0.0      way through layers 1-40, in 16 parts. Each layer: calculate, exchange with 7 neighbors
1.6      its last results go to server 812 (layers 41-80)
1.7      waits for the first results that come back from 812                         0.1 s waiting
1.8      way back through layers 40-1. Changes for each weight are collected
         and: for layer 40, the exchange with the 1,023 other copies already begins
4.5      way back is ready. The exchange still needs 0.1 s                           0.1 s waiting
4.6      the weights are changed
4.8      a short check: no infinite number? size of the changes normal?
4.9      its time is sent to the watcher: "calculated 4.6 s, waited 0.2 s"
5.0      next step
```
Two details carry the design. The exchange runs *while* the GPU still calculates, so most of the 0.35 seconds are hidden. And each GPU reports its own time without the waiting. Only from this number can the watcher see who is slow.

## Deep dive: failures are normal {must|5}
```text file="Where the time goes on one day, 8 failures"
                           Simple design        This design
Notice                       1 min                0.5
Replace                      3                    1
Load                         3                    0.5
Repeat lost work            10  (save every 20)   4   (every 8)
Together                    17 min                6 min
Pause for saving             72 x 20 s = 24 min   180 x 10 s = 30 min
Lost per day                160 min = 11%         78 min = 5.4%
```
Look at the last lines. With so many saves, the *saves* cost more than the failures. So the next improvement is not faster repair. It is a shorter pause: copy while the next step already calculates. Then 10 seconds become about 2, and the loss is under 4%.

**Different failures need different answers.** One recipe for all is slow.

| Failure | How often | Answer |
|---|---|---|
| One GPU or server | 6 a day | Spare server, save from the neighbor's memory |
| Network for a moment | 1 or 2 a day | Wait 20 seconds, continue the same step |
| A complete rack with 4 servers | Once a week | The neighbor's copy must be in *another* rack |
| Power for a part of the building | Once a month | Save from the storage |
| A mistake in our program | More than you think | Go back one version, save from the storage |

@live The interviewer pushes on silent mistakes
I: A GPU calculates wrong and gives no error. How do you find it?
Y: One wrong number spreads into all copies in the next exchange, so afterwards everything is a little wrong. So I check before. Every few minutes, two GPUs in different servers calculate the same small part, and the results must be equal. If not, a third one decides. This costs about 0.1%.
I: And if you find it after a day?
Y: Then the saves of this day are suspicious. I go back to the last save from before the first wrong check. That is why one save of each day is kept, and not only the last three. It costs a day, $1 million. The check costs $16,000. That is an easy comparison.
N: Price of the protection against price of the damage. This is how decisions at this scale are made.
@end

## Deep dive: find the slow one {must|4}
**The problem.** The training runs with 9.9 and not 10.5 million tokens per second. 16,384 GPUs, and all show 100% use.

```text file="The report of the watcher for one step"
                      calculated      waited for others
Server 1              4.60 s          0.31
Server 2              4.61            0.30
...
Server 1,377          4.90            0.01      <- never waits. Everybody waits for this one
...
Server 2,048          4.59            0.32
```
The slow one is the server that does *not* wait. In a normal list of "use", it looks the best of all.

**Why is it slow? The watcher asks in this order:**

| Question | Found | What we do |
|---|---|---|
| Is one GPU of the server hot? | 88 degrees, others 65. It reduces its speed | Take the server out, clean the fan |
| Is a network cable bad? | Errors on port 3, half the speed | Replace |
| Is another program running there? | A backup job of the company, every night at 02:00 | Forbid it |
| Is it the text? | This copy got only very long documents | Mix better |
| Nothing found | - | Take it out anyway. The search costs more than the server |

```text file="What does it cost to leave it?"
0.3 of 5 seconds = 6% of 16,384 GPUs = 980 GPUs doing nothing = $59,000 a day
```

@live The interviewer pushes on slow servers
I: You take a server out for 6%. A change costs a minute for all.
Y: A minute costs $680. The slow server costs $2,460 an hour. So after 17 minutes, the change has paid. But I do it at the next save, not at once, and I look at 20 steps first: one slow step can be chance.
I: There is always a slowest one. If you always take it out, you never stop.
Y: Right. So the rule is not "the slowest", it is "more than 3% slower than the middle". Below that, it is normal difference.
N: Calculated when it pays, and a limit so that the rule does not run forever.
@end

## Deep dive: two kinds of saves {must|4}
**The problem.** Saves must be frequent, because failures are. And they must not stop the training.

@flow One save, from the GPU to the storage. Click a box.
col: g|GPU|35 GB|r|Weights, training memory, position in the text, random numbers.|All that is needed to continue exactly.|Only the weights.|The error jumps after a restart.
col: m|Own server|memory|b|The improved version: copied in 2 to 3 seconds, while the next step already calculates.|280 GB for each server, it has 1 to 2 TB.|-|-
col: n|Neighbor|in another rack|t|In the background, over the network: 280 GB at 400 GB per second, about 1 second. In practice slowly, so that it does not disturb.|If the server dies, its part is not lost.|Same rack.|A power cut takes both.
col: s|Storage|every 30 minutes|a|Each fourth save. 840 GB from all together. At the end, "complete".|Fire, power, two failures.|-|-
edge: g>m, m>n, m>s
@end

```text file="Which save is used?"
One GPU or server is gone          all others: own memory.  The new one: from the neighbor       20 seconds
Two servers, one is the neighbor  storage                                                        3 minutes, up to 30 lost
Our program has a mistake          an older one from storage, before the mistake                  hours lost
```
**Which old saves do we keep?** The last three, one from each day, and one for each trillion tokens. The last ones are for research: "How did the model get better at mathematics?" Together about 35 files of 840 GB, 30 TB. That costs almost nothing against the $16 million that made them.

**Test the way back.** On the first day, and then every week: load a save on *other* servers, do 10 steps, and compare the error with the original run. It must be the same to the last digits. If not, something is missing in the save. The most frequent missing thing is the position in the text.

@live The interviewer pushes on saves
I: Why the neighbor? You could simply save to storage every 8 minutes.
Y: 840 GB every 8 minutes are possible for the storage. But all 2,048 servers write at the same moment, and one slow disk makes everybody wait. With the neighbor, each server talks to one other, so there is no common point that can be slow. And after a failure, reading from the neighbor takes a second, and reading for all from the storage takes minutes.
I: The save is taken while the GPUs already calculate the next step. Is it correct?
Y: Only if the copy in the server's memory is finished *before* the weights change. The way through the model does not change them, only the last 0.2 seconds of a step do. So I have 4.6 seconds for a copy that needs 3. If it is late, the step waits.
N: The exact moment inside a step when a copy is safe. That shows real understanding and not only knowledge of a tool.
@end

## Deep dive: is it still learning well? {must|4}
| Signal | Normal | Alarm | First action |
|---|---|---|---|
| Error on the training text | Falls slowly, with small noise | Jump of more than 10% that stays for 50 steps | Back 30 minutes, skip this text |
| Size of the changes | Stable | More than 3 times the average of the last week | Cut them, look for bad text |
| Tests every 3 hours | Rise slowly | Fall two times in a row | People look |
| Tokens per second | 10.5 million | Under 10 | Watcher looks for a slow server |

**The text has an order, and the order can hurt.** If all legal texts come on day 9, the model becomes a lawyer on day 9. So the text is mixed well before the start, and each hour has the same mix.

**Small first.** A model with 1 billion weights on the same text shows 90% of the problems for 1% of the price. With models of 1, 3 and 8 billion, you can draw a line and predict the error of the large one. If the large one is far above this line on day 2, stop. Do not wait for day 17.

### Is the model better than predicted? The line
```text file="Three small models, and what they say about the large one (invented values)"
Model size      Error after 1.8 trillion tokens (12% of the text)
1 billion       2.69
3 billion       2.51
8 billion       2.36
Each time the size grows 3 times, the error falls by about 0.17
70 billion      8 -> 70 is almost 9 times = two such steps      predicted: about 2.02
```
On day 2, the large model has read the same 12%. Measured: 2.03. Continue.

If it were 2.15, something would be wrong: a mistake in the program, bad text, wrong speed of learning. And you would know it after $2 million and not after 16. **This line is the best insurance of the project.** The three small models read only 12% of the text, so together they cost about 2% of the large one.

@live The interviewer pushes on learning
I: The error is on the line, but the tests for mathematics are bad.
Y: The error is an average over all text. Mathematics is maybe 3% of it. So I look at the error for each *kind* of text: web, code, mathematics, Hindi. If mathematics is above its own line, there is too little of it, or it is broken. A typical reason: the cleaning removed the formulas.
I: Can you repair this on day 9?
Y: For the rest of the text, yes: I can change the mix, for example 5% mathematics and not 3%. The first nine days are not lost. But each change in the middle makes it harder to compare with the line. So I change one thing, and write it down with the step number.
N: From one average to the parts, as in every other case. And changes are written down with a number.
@end

## Deep dive: how large should a step be? {extra|4}
**The problem.** With 1,024 copies, one step reads 52 million tokens. With more copies, even more. Is that good for learning?

Think of a person who asks for the way. If you ask 10 people, you get a better direction than from one. If you ask 10,000, the direction is hardly better than from 1,000. But it took ten times longer.

```text file="The same total text, different step sizes (idea, not measured values)"
Tokens in a step         Steps          What one step teaches         Result
4 million                3.75 million   noisy, but many corrections   good, too slow with 16,384 GPUs
16 million                 940,000      almost as good                good
52 million                 290,000      a little wasted               fine
200 million                 75,000      much wasted                   worse with the same text
```
So more GPUs do not simply mean faster. When the step becomes too large, the extra GPUs read text that teaches almost nothing. The largest useful step grows during the training: small at the beginning, larger later.

**The speed of learning** also changes. In the first thousand steps, it rises slowly from zero, because the model knows nothing and large changes would destroy it. Then it falls slowly until the end. If the error jumps in the middle, this speed is often the reason.

@live The interviewer pushes on the model type
I: Today most new models are mixtures of experts. Does your design still work?
Y: The copies, the saves, the watcher: yes. Two things change. Each token goes to a few experts out of maybe 128, and they are on different GPUs. So in every layer, all GPUs of a group send tokens to all others. With 128 experts on 64 GPUs in 8 servers, this traffic goes over the slow network. I would keep the group as small as the memory allows.
I: And the second?
Y: Balance. If all tokens want expert 7, its GPU works and 63 wait. So there is a small extra goal in the training: spread the tokens evenly. I would watch the share of the busiest expert on a chart. If it rises above twice the average, something is wrong.
N: Each answer starts with where the data goes. This is the red thread of the design.
@end

## Failures around the training {must|2}
| What fails | How you notice | What happens | What we do |
|---|---|---|---|
| Storage is full | Age of the last save with "complete" | Saves fail, nobody notices | An alarm if the last complete save is older than 45 minutes |
| A save cannot be loaded | The test GPUs load each save | You learn it at the next failure | Every save is loaded once by the test GPUs. So the test is also a check |
| Two failures at the same time | Both servers are silent | The neighbor's copy is gone too | Save from the storage, up to 30 minutes lost |
| Tests are in the text | Same word groups in text and tests | Wonderful results | Compare the text with all tests before the start |

## One bad night: the error jumps {must|4}
@story Day 9, 03:12
The error has fallen slowly to 1.92. At step 154,300 it jumps to 2.60 and stays there. No machine is broken. Invented for practice.
@end

| Time | What the program does | Result |
|---|---|---|
| 03:12 | Sees: more than 10% higher for 50 steps | Stops |
| 03:14 | Goes back to the save of 02:40, before the jump | Error 1.92 |
| 03:15 | Skips the text between 02:40 and 03:12, continues | Good until 03:55 |
| 03:55 | Jumps again, at another text | So it was not the text. Calls a person |
| 04:20 | Lena looks at the size of the changes: it grew slowly for two days | A sign for "learning too fast" |
| 04:30 | Back to the save of 02:40, speed of learning 20% lower | Good |
| 09:00 | Four hours without a jump | The team decides: stay with it |

```text file="What did it cost?"
Everything from 02:40 to 04:30 is lost     = 110 minutes x 16,384 GPUs = $75,000
Without the program: the jump would have been seen at 08:00 = 5 hours = $205,000
```
**The better question came later:** the size of the changes had been growing for two days. Why did nobody see it? Because the chart existed, and nobody had said which value is bad. Now there is a line at "3 times the average of the last week", and a message.

### The week before the start
| Day | Test | It is good when |
|---|---|---|
| 1 | Every server: calculate, memory, network to all neighbors | The slowest 2% are out |
| 2 | 1B model on 64 GPUs, to the end | The error follows the line of older models |
| 3 | 70B on 16 GPUs: does it learn 100 pages by heart? | Error near zero. If not, the program has a mistake |
| 4 | All GPUs, one day | 10.5 million tokens per second |
| 5 | Pull servers, cut cables, fill the storage, delete a save | Continues alone, each time |
| 6 | Start again from a save, on other servers | Same error to the last digit |
| 7 | Rest, and one page: who decides what at night | Everybody has read it |

Day 3 is a wonderful small test. A model that cannot even learn 100 pages by heart has a mistake in the program. It takes an hour and has saved many projects.

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: training system v1"
 1.  Each layer is cut over 64 GPUs in 8 servers, to save memory.
 2.  Save every 3 hours, directly to storage, all GPUs wait.
 3.  All 16,384 GPUs train. No spare ones, they would be a waste.
 4.  To find slow GPUs, we look at the time of each step per server.
 5.  A save contains the weights.
 6.  A person decides about each restart.
 7.  First start: the full model on all GPUs. Small tests cost time.
 8.  Success is measured by GPU use: 98%.
```
@q Line 1: which connection is used in every layer?
The slow one between servers. Cut layers only inside a server.
@end
@q Line 2: how much is lost at each failure?
1.5 hours on average, with a failure every 3 hours. Half of all the work would be done twice. **This training may never finish.**
@end
@q Line 3: what do 16,376 GPUs do when one server breaks?
Wait for a technician. 2% spare servers cost less than one hour a day.
@end
@q Line 4: why do all servers show the same time?
They wait for each other at the exchange. Measure the time before it.
@end
@q Line 5: what is missing?
The training memory, the position in the text, the random numbers. Without them, the error jumps after a restart.
@end
@q Line 6: what happens at 02:14?
20 to 60 minutes until somebody is awake. Known failures need an automatic answer.
@end
@q Line 7: what is the price of the first mistake?
A day on all GPUs, $1 million. The small model finds most of them for a hundredth.
@end
@q Line 8: a GPU that waits in a loop shows 100%. What do you measure?
Tokens per second, over the whole day, with all stops.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Division | 8 in a server, 2 servers, 1,024 copies | Each cut uses the connection that fits | GPUs with more memory, or 72 GPUs with a fast connection |
| Saves | Memory every 8 minutes, storage every 30 | The formula, a failure every 3 hours | Fewer failures |
| Spare | 2%, warm | A minute and not an hour | - |
| Decisions at night | A program for known failures | 90% are the same six kinds | - |
| Before the start | One week of tests with caused failures | $1 million protects 16 | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 7 | 4.4 and 6.5 million hours | "1% is $160,000" |
| 7 to 20 | Three connections, three cuts, 0.35 s | "I follow the network" |
| 20 to 38 | One failure in four parts, formula for saves | "Failure is the normal state" |
| 38 to 43 | The error does not fall | "Text, machine or settings. One change at a time" |
| 43 to 45 | The week before | "I cause every failure once myself" |

## Follow-up questions {extra|3}
@q You get 32,768 GPUs. Are you ready in half the time?
Not quite. Failures come twice as often, every 1.5 hours, and each stops twice as many GPUs. And the steps read twice as much text, from which the model learns less than twice as much. I would expect 10 days and not 8.5, and first ask if 16,384 GPUs for a second model are not worth more.
@end
@q The GPUs are in two buildings, 50 km apart.
The exchange in each step would need a very strong line. Two ways: a real connection of several terabits, or let each building train alone for 50 steps and then take the average. The second needs 50 times less traffic, and the result is a little worse. This is an active field of research.
@end
@q Can you use 8 bits for training, to save memory?
New GPUs calculate in 8 bits with special formats, and there are public models trained in this way. It gives up to twice the speed, but it needs care: small changes get lost in rounding, so the exact weights stay in 32 bits. I would test it with the 1B model first.
@end
@q How do you decide between a 70B model and a 140B model with half the text?
With the small models and the line. For a fixed amount of work, there is a best balance between size and text. But a smaller model with more text is cheaper to *use* for years. If it has many users, I choose smaller and longer.
@end

@q How do you compare the cost of renting and buying for this?
One training is 17 days. 16,384 GPUs cost about $400 to 500 million to buy. Rented, the run costs $16 million. So buying needs about 25 such runs or steady other work over the years. Most companies should rent. AI labs train all the time, so they own or have long contracts.
@end
@q The training is finished. What is the first thing you do?
Not celebrate. Load the final file on other machines, run all tests, and compare with the last test run during the training. Then make three copies in two places. $16 million are now in one file of 140 GB.
@end
@q How do you handle text that must be removed later, for example by a court?
You cannot remove it from the weights. So keep an exact list: which text was read at which step. Then you can at least say if it was used. For the next model, it is left out. For the current one, checks at the output can stop long exact copies.
@end
@q What would you do differently for a 7B model?
Almost everything is simpler. One server holds a copy, no layers are shared between servers. 512 GPUs for some days. One failure in four days, so saves to storage every hour are enough. No watcher, no save in memory. Say this: a good design fits its size.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Names a tool | Calculates the work | Corrects it with real projects, sets the price of 1% |
| Division | Three names | Follows the network | Calculates the exchange, and what changes with experts |
| Failures | Load the last save | Four parts, spare servers | Formula, sees when saving costs more than failing |
| Learning | Looks at the error | Tests every 3 hours | Predicts with small models, stops early |

@keys Remember these five
- Work = 6 × weights × tokens. Then add about half for real life.
- Cut layers inside a server, and nowhere else.
- Everybody waits for the slowest. Measure before the exchange.
- Best time between saves: square root of (2 × cost of a save × time between failures).
- Cause every failure yourself before the start.
@end

@refs
1. Jiang et al., "MegaScale: Scaling Large Language Model Training to More Than 10,000 GPUs", NSDI 2024. Engineers at ByteDance describe the operation of a training on 12,288 GPUs: tools for finding slow servers, fast saves and automatic restarts. What it means for you: their list of real problems is the best preparation for the second half of this interview. [Paper](https://arxiv.org/abs/2402.15627)
2. Hoffmann et al., "Training Compute-Optimal Large Language Models", 2022 (Chinchilla). The authors trained more than 400 models and found that size and amount of text should grow together, about 20 tokens for each weight. Today's models use much more text, because small models are cheaper to run. 70B with 15 trillion tokens is more than 200 for each weight. [Paper](https://arxiv.org/abs/2203.15556)
3. The reported numbers of Llama 3 (failures, GPU-hours) and ZeRO are on the page [Training across many GPUs](#training-scale).
@end
