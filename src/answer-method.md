group: Start here
title: How to answer in 45 minutes
lead: A fixed order for any GenAI design question, how long to spend on each part, and what to say when you do not know something.
---
## The order
@flow Seven steps and the minutes to spend on each. Click a box.
col: a|Scope|5 min|b|Users, the main use case, quality bar, scale and latency. Write the numbers where the interviewer can see them.
col: b|Math|5 min|a|Turn users into tokens, tokens into GPUs. Find what limits the system: compute, memory, network or money.
col: c|Simple design|8 min|t|The smallest set of boxes that works. Walk one request through it.
col: d|Deep dives|17 min|r|Two or three hard parts. Options, choice, reason, cost of the choice.
col: e|Failures|4 min|a|What breaks, how you notice, what the user sees.
col: f|Quality|3 min|t|How you know the answers are good, before and after launch.
col: g|Close|3 min|bx|Repeat the main trade-off and say what you would do with more time.
edge: a>b, b>c, c>d, d>e, e>f, f>g
@end

The deep dives get the most time because they separate levels. Many candidates spend 25 minutes drawing boxes and never reach them.

## Step 1. Scope
Ask only questions whose answer changes the design. State an assumption for the rest.

```text file="Weak and strong questions for: design an LLM inference API"
Weak     "How many users do we have?"
         The answer changes nothing until you turn it into tokens.

Strong   "How long are the prompts and the answers? I will assume 2,000 tokens in and 300 out."
         This decides whether reading prompts or writing answers dominates the GPUs.

Strong   "Do users wait for the answer, or can some of it finish overnight?"
         This decides whether you need two priority classes.
```

Then say what you leave out: "I will leave out model training and billing, unless you want them."

## Step 2. Math
Do it aloud and round hard. The purpose is to find the limit, not to be exact.

```text file="Example: the four lines that matter"
Requests     1,000 per second at peak
Tokens in    1,000 x 2,000 = 2 million per second to read
Tokens out   1,000 x 300   = 300,000 per second to write
So what      Reading is 7 times more tokens, but reading is also much faster per token.
             I need both speeds before I know which one costs more GPUs.
```

The "so what" line is the part people forget. [GPU and capacity math](#capacity) shows the full method.

## Step 3. A simple design first
Draw the version that works for one customer. Walk a request through it. Only then add what the numbers demand, one part at a time, and say which number asks for it.

## Step 4. Deep dives
Use the same four sentences each time.

@say A deep dive in four sentences
"The problem is that long prompts block everyone else's answers. We could split prompts into chunks, or move prompt reading to separate GPUs. I would start with chunks, because it needs no extra network and no second group of servers. If long prompts grow past a third of our traffic, I would revisit separate GPUs."
@end

The last sentence, *when you would change your mind*, is what senior interviewers wait for.

Before you finish, collect these choices in a small table: decision, choice, because, look again when. It takes two minutes and shows the whole design as reasoning.

## The first five minutes, word for word
The start decides the tone of the whole round. This is one good version for a question you have not seen before.

@live "Design a system that answers questions about our company documents."
I: Design a system that answers questions about our company documents.
Y: Let me first make sure I build the right thing. Who asks the questions: employees, or customers outside?
I: Employees. About 20,000.
Y: Then not everybody may see every document. I will treat permissions as a hard requirement. How fresh must it be? If somebody edits a page, should the answer change in minutes or by the next day?
I: What do you think?
Y: Minutes for edits. And for a removed permission even less, because showing a page to someone who just lost access is worse than an old answer. I will write 5 minutes and 1 minute. For load, I assume that 40% use it on a day, with 8 questions each. That is 64,000, spread over 10 hours about 2 per second, so perhaps 7 at peak. That is small. So this is not a traffic problem. The hard parts are finding the right text and respecting permissions. Is it fine if I spend most of our time there?
I: Yes, please.
N: Three questions, each with a result. One calculation that *removes* a topic. And a proposal for the rest of the time, which the interviewer accepted.
@end

## Reading the interviewer
| What you hear or see | What it usually means | What to do |
|---|---|---|
| "And what if that fails?" | They want the failure story now | Leave the happy path at once |
| "Is there another way?" | Your option has a problem they can see | Name its weak point yourself, then compare |
| "Okay." and a new question | Enough. They have what they need | Do not go back to it |
| "Let us assume that works" | You are too deep in a detail | Return to the main design |
| "Why not simply ...?" | A test of whether you keep your choice for a reason | Agree where it is true, then name the one number that decides |
| Silence and typing | Nothing. They are taking notes | Continue |

## When you get stuck
It happens to everybody. The rescue is to make your thinking visible.

@steps
1. **Say where you are.** "I have a queue that grows, and I am not sure what should limit it."
2. **Go back to a number.** "How much can one replica do? About 8 per second. So everything above that has to go somewhere."
3. **List the places.** "It can wait, be rejected, or go to a cheaper model."
4. **Choose one and go on.** "I reject, because waiting only hides the problem."
@end
Thirty seconds of silence feel long to both sides. Thirty seconds of visible thinking look like work.

## When you notice your own mistake
Say it. "Wait. I promised a first word within one second. But reading 8,000 tokens already takes 0.7 seconds. And I allow half a second in the queue. That does not fit. I will change the promise to prompts up to 4,000 tokens." Finding your own error is one of the strongest signals there is. Hiding it is one of the weakest.

## What each level sounds like
| Level | What the interviewer hears |
|---|---|
| Mid-level | A correct design with the right parts. Problems are solved when the interviewer points at them. |
| Senior | Finds the hard part alone, supports it with numbers, and chooses between real options. |
| Staff | Also covers rollout, cost, who runs it, and what will change in a year. Says what not to build. |

## Do you write code?
In a design round, normally no. You draw boxes, write numbers and explain decisions. What you do write is short:

| On the board | Example |
|---|---|
| Targets and capacity | "1,000/s x 2,000 tokens = 2 million tokens/s" |
| One API request, if it helps | The fields that matter, not all of them |
| Main tables | Names and keys |
| One algorithm in 5 to 10 plain lines | "Take what is waiting, up to 100, and run it" |

AI labs often have a separate coding round with related problems. [Systems coding practice](#coding-practice) has the two that are most worth writing yourself.

## When you do not know
Say what you know, say what you would measure, and move on.

```text file="Example"
"I have not run this on H100s, so I do not know the real prefill speed.
 The datasheet gives a ceiling. I will assume 40% of it and measure before buying anything."
```

Inventing a number and defending it is much worse than labelling a guess.

## Mistakes that cost the most
- **Starting with tools.** "I would use Kafka and Kubernetes" before saying what the system must do.
- **Treating the model as an ordinary service.** An LLM request takes seconds, holds gigabytes, and its length is unknown until it ends.
- **Average numbers only.** Users feel the slowest 1%. Give p95 or p99: the time that 95% or 99% of requests beat.
- **No failure story.** If the interviewer has to ask "what if a GPU dies?", you waited too long.
