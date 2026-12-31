group: Concepts: how models learn
title: How a network learns
lead: Loss, gradients, optimizers, learning rates and number formats. The basics that every ML interview checks, explained with one weight that you can follow by hand.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in case [18](#case-training).

<!--/use-->

## The question behind this page
"The loss is not going down. What do you check?" This is a real interview question, and nobody can answer it with buzzwords. You need a clear picture of what happens in one training step, and what can break in it.

@html
<div id="lvUI"></div>
@end

## One training step {must}
@flow Training is this circle, some hundred thousand times. Click a box.
col: a|Batch|some texts|bx|Many examples at once, because one example alone gives a very noisy direction.
col: b|Forward|predict|b|The model gives chances for the next token at each position.
col: c|Loss|one number|a|How surprised was the model by the right answer? Low is good.
col: d|Backward|whose fault?|r|For each weight: if I make it a little larger, does the loss rise or fall, and how much? This is the gradient.
col: e|Update|a small step|t|Each weight moves a little against its gradient. The optimizer decides how far.
edge: a>b, b>c, c>d, d>e, e>b_:next batch
@end

```text file="One weight, followed by hand.  Model: answer = w x 3.  Right answer: 12"
Start        w = 2.0       answer 6        error = 6 - 12 = -6         loss = 36
Gradient     2 x error x input = 2 x (-6) x 3 = -36                    "make w larger"
Update       w = 2.0 - 0.02 x (-36) = 2.72                             0.02 is the learning rate
Now          answer 8.16                                               loss = 14.7
Next steps   w = 3.18, 3.48, 3.67 ...                                  it moves to 4, where 4 x 3 = 12
```
A large model does exactly this, with billions of weights at once. **Backpropagation** is only the clever order of the calculation: it goes from the end to the start and uses each intermediate result again. So the gradients for all weights cost only about two to three times as much as one prediction.

## The loss of a language model {must}
At each position, the model gives a chance to every token. The loss looks only at the chance of the *right* one: loss = −ln(chance). This is called **cross-entropy**.

```text file="'The cat sat down' - how surprised was the model?"
Right token      Chance from the model     Loss = -ln(chance)
cat                    50%                     0.69
sat                    25%                     1.39
down                   80%                     0.22
.                      10%                     2.30         very surprised
Average                                        1.15
```
**Perplexity** is the same number in a form that people understand: e^loss. Here e^1.15 = 3.2. It means: the model was as unsure as if it had to choose between about 3 equally good words.

| Loss | Perplexity | What it means |
|---|---|---|
| 11.8 | 128,256 | Pure guessing. A new model must start here |
| 4 | 55 | It knows common words |
| 2 | 7.4 | Good language |
| 0.01 | 1.01 | Suspicious: it sees the answer, or it has learned the text by heart |

@live The interviewer checks the basics
I: Why the logarithm? Why not simply "how many were right"?
Y: Two reasons. "Right or wrong" gives no direction: a small change of a weight changes nothing until the answer flips. The logarithm changes smoothly. And it punishes confident mistakes: 1% for the right word costs 4.6, and 50% costs only 0.7. So the model learns to be honest about what it does not know.
I: Two models with different tokenizers. One has perplexity 6, the other 7. Which one is better?
Y: I cannot compare them. The one with longer tokens has fewer but more difficult guesses. I would calculate the loss for each *byte* of the text. Then both have the same unit.
N: The second question is a trap that catches many people with good theory. The unit was the answer.
@end

## The learning rate {must}
It decides how far each step goes. It is the most important setting of all.

```text file="The same example with three learning rates"
0.001     after 100 steps: w = 3.68      much too slow
0.02      after 10 steps:  w = 3.98      good
0.12      2.0 -> 6.3 -> 1.3 -> 7.1       jumps over the goal, further each time. The loss explodes
```
In practice it changes during training:

@steps
1. **Warm-up.** Start near zero and rise for some hundred to thousand steps. At the start, the gradients are wild and the optimizer knows nothing about them yet.
2. **Long middle part** at the highest value, or slowly falling.
3. **Fall** along a cosine curve to nearly zero. Large steps find the valley, small steps find its lowest point.
@end

**Batch and learning rate belong together.** With more examples in a batch, the direction is less noisy, so larger steps are safe. If the batch is doubled, people often raise the learning rate by 1.4 (Adam) to 2 (simple method). Above a certain size, more examples in a batch bring nothing.

## Optimizers: why nearly everybody uses AdamW {must}
| Method | Idea | Problem |
|---|---|---|
| **SGD** | Step = learning rate × gradient | One learning rate for all weights. Some have gradients of 100, others of 0.0001 |
| **+ Momentum** | Remember the direction of the last steps, like a rolling ball | Still one size for all |
| **Adam** | Also remember the usual *size* of each weight's gradient, and divide by it | Needs two extra numbers for each weight |
| **AdamW** | Adam, and each step also pulls all weights a little to zero | The same memory |

```text file="What the division does: two weights"
                    Gradient      Usual size      SGD step (rate 0.01)     Adam step (rate 0.01)
Weight A              100            100               1.0                      0.01
Weight B              0.001          0.001             0.00001                  0.01         both move
```
So each weight gets a step of about the same size. The price is memory: for each weight, Adam keeps two more numbers in 32 bits. This is why training needs so much more memory than using a model, see [Fine-tuning](#fine-tuning).

**Weight decay** pulls weights to zero, so that no single one becomes huge. Newer optimizers such as Muon treat a whole table of weights together and need fewer steps in several published trainings. AdamW is still the safe answer.

## Numbers with 16 bits {must}
| Format | Largest number | Exactness | Use |
|---|---|---|---|
| 32 bits | 10^38 | 7 digits | The master copy of the weights |
| **bf16** | 10^38 | 2 to 3 digits | Normal for training today |
| fp16 | 65,504 | 3 to 4 digits | Older. A value over 65,504 becomes "infinite" |
| 8 bits (FP8) | depends on the kind | 1 to 2 digits | New GPUs, needs care |

**Why bf16 and not fp16?** Both have 16 bits. bf16 uses more of them for the *range* and fewer for exactness. In training, a too large number destroys everything, and a slightly inexact one does nothing. So range is worth more.

**Why keep a copy in 32 bits?** A weight is 1.0, and the update is 0.0001. In bf16, the next number after 1.0 is about 1.0078. So 1.0 + 0.0001 is again 1.0, and the model never learns. In 32 bits, the small steps add up.

@live The interviewer has a broken training
I: At step 12,000, the loss is suddenly NaN. What do you do?
Y: NaN means "not a number": somewhere a number became infinite, or somebody divided by zero. First I load the last good save and run the same batches again. If it happens at the same step, it is the data or a rule in my code. If not, it is a machine.
I: Same step. Now?
Y: I look at the batch. Often it is an empty example: all positions are masked, and the average divides by zero. Then I look at the size of the gradients in the steps before. If they grew for a while, the learning rate is too high there. I cut large gradients, for example at 1.0, and I skip steps in which something is not a number, but I count them. If it is more than one in ten thousand, I must find the reason.
I: Why not simply skip them always?
Y: Because the count is my alarm. A silent skip hides a broken data source.
N: First "can I repeat it?", then data, then settings. The order is the answer. More of this is on [Debugging a training run](#ml-debugging).
@end

## Learning, or learning by heart? {must}
| What you see | Name | What you do |
|---|---|---|
| Bad on the training texts and on new ones | Underfitting | Larger model, longer training, higher learning rate |
| Good on both | Fine | - |
| Good on the training texts, bad on new ones | Overfitting | More data, stop earlier, weight decay, dropout |

**The surprise with very large models.** The old rule says: a model with more weights than examples learns by heart and is bad on new data. For large networks this is only half true. When models grow, the error on new data first falls, then rises near the point where the model can just remember everything, and then *falls again*. This is called **double descent**. So "too many weights" is not automatically a problem.

**Dropout** switches off random parts during training, so that no part relies on another one. It is useful for small data. Large language models usually do not use it: they see most texts only once and have no chance to learn them by heart.

## When the batch does not fit {extra}
| Trick | How | You pay with |
|---|---|---|
| **Gradient accumulation** | Calculate 4 small batches, add the gradients, then do one update | Time. The result is almost the same as one large batch |
| **Checkpointing of activations** | Throw intermediate results away and calculate them again when needed | About 30% more time for much less memory |
| **More GPUs** | See [Training across many GPUs](#training-scale) | Money |

## What goes wrong in production {must}
@story An invented incident: the training that was too good
A team trains a model that predicts if a customer will leave. The result on new data: 99% right. In production: 61%. One column was "number of calls to the cancellation team". It is filled *after* the customer has decided to leave.
@end

This is called **leakage**: the training data contains something that you will not have at the moment of the decision. The rule: for each column, ask "do I know this at the time when I must answer?" A result that is too good is a warning and not a success.

| What you see | Likely cause | What you do |
|---|---|---|
| Loss does not move at all | Learning rate far too low, weights frozen, wrong targets | Learn 5 examples by heart. If this fails, the code is wrong |
| Loss jumps up and down | Learning rate too high, batch too small | Divide the rate by 3 |
| Loss explodes after a good start | A bad batch, or no gradient limit | Limit at 1.0, look at the batch |
| Training good, test bad | Overfitting, or test data of another kind | Compare the two data sets first |
| Everything too good | Leakage, or test texts in the training data | Remove copies, check each column |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Optimizer | AdamW | Works almost everywhere | Very large trainings |
| Learning rate for fine-tuning | 1e-5 to 5e-5 for all weights, 1e-4 to 3e-4 for LoRA | Small changes to a good model | The loss jumps |
| Gradient limit | 1.0 | One bad batch cannot destroy the run | - |
| Number format | bf16, master copy in 32 bits | Range is more important than exactness | Old GPUs without bf16 |

@say
"In each step, the model predicts, the loss measures how surprised it was by the right token, backpropagation finds the share of each weight, and the optimizer moves each weight a little. AdamW is the standard because it gives each weight a step of its own size. The learning rate is the most important setting: warm up, then slowly down. If training breaks, I first check if the model can learn five examples by heart. That separates a bug from a hard problem."
@end

### Research and sources
@refs
1. Loshchilov and Hutter, "Decoupled Weight Decay Regularization", ICLR 2019. The authors showed that Adam handled the pull to zero in a wrong way, and separated it. The results on image tests became better, and the settings easier to choose. What it means for you: this is the "W" in AdamW. [Paper](https://arxiv.org/abs/1711.05101)
2. Micikevicius et al., "Mixed Precision Training", ICLR 2018. The authors trained many kinds of networks with 16-bit numbers, a master copy in 32 bits, and a trick against too small gradients. The quality was the same with about half of the memory. [Paper](https://arxiv.org/abs/1710.03740)
3. Nakkiran et al., "Deep Double Descent", ICLR 2020. For several network types, the error on new data fell, rose and fell again when the model became larger, and also when it was trained longer. What it means for you: "more weights than data" is not a proof of overfitting. [Paper](https://arxiv.org/abs/1912.02292)
@end

## Spot the mistake {must}
@q "The loss went from 2.1 to 1.9. That is a small improvement of 10%."
The scale is logarithmic. e^2.1 = 8.2 and e^1.9 = 6.7. For a large model, 0.2 is a big step and can cost several times more calculation.
@end
@q "Backpropagation is how the network learns."
It only calculates the gradients. The optimizer does the learning. An exact interviewer will correct you.
@end
@q "Gradient accumulation makes training faster."
It makes a large batch *possible*. The time is the same or longer.
@end

## Check yourself {extra}
@q In the first example, the learning rate is 0.02. For which rate would one step reach w = 4 exactly?
The step must be 2, and the gradient is −36. 2 / 36 = 0.056. With more than 0.11, each step ends further away than before.
@end
@q A new model with a vocabulary of 32,000 starts with loss 25. Good or bad?
Bad. Guessing gives ln(32,000) = 10.4. A loss of 25 means it is very sure about wrong tokens. The start values of the weights are too large.
@end
