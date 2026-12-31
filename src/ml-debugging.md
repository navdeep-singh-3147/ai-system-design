group: Practice
title: Debugging a training run
lead: Eleven bugs, planted one by one in a small transformer and measured. Learn what each one looks like from outside, so that you can find it in an interview in minutes.
---
## What this round is
AI labs are reported to use this format: you get a notebook with a small transformer that trains badly. It contains several bugs. You have 45 to 60 minutes. Nobody expects that you see all of them by reading. The interviewer watches *how you search*.

The numbers on this page are real. A model with three blocks learned a small text letter by letter, for 300 steps, once without a bug and once with each bug.

## The method {must}
@flow Always in this order. Click a box.
col: a|First loss|before training|b|It must be near ln(number of classes). Here ln(22) = 3.09. Much higher: wrong start values. Much lower: the model sees the answer.
col: b|Learn by heart|a few examples|a|Take 5 examples and train 300 steps. The loss must go to nearly 0. If not, something is broken in the model or in the loss.
col: c|Look into the future|one test|r|Change the last token. No earlier output may change. If one does, the mask is wrong.
col: d|Let it write|read the text|t|The loss can lie. Text cannot.
col: e|Then real data|and settings|bx|Only now speak about learning rate, data and size.
edge: a>b, b>c, c>d, d>e
@end

Say each step aloud before you do it: "I first check the loss at step 0, because it tells me if the output and the targets fit." This sentence is worth more than a quick lucky find.

## What each bug looks like, measured {must}
| Bug | Loss at the start | After 300 steps | Future test | What it writes after "the rider " |
|---|---|---|---|---|
| **None** | 3.20 | 0.069 | clean | picks up the order at the shop. |
| No causal mask | 3.20 | **0.001** | **fails** | r   ge ge ge gey.  gey. |
| Targets not shifted by one | 3.35 | **0.001**, and 0.011 at step 50 | clean | (only spaces) |
| Softmax before the loss function | 3.09 | 2.51 | clean | the e op the she she she |
| Gradients never set to zero | 3.20 | 4.51, rises | clean | rrrrrrrrrrrrr |
| Softmax over the wrong side | 3.19 | 0.026 | **fails** | ririll the riiririrr |
| Heads joined in the wrong order | 3.20 | 0.002 | **fails** | thericksther. the tomopals |
| Mask after softmax | 3.20 | 0.035 | **fails** | customer onder onder ondond |
| No residual connection | 3.11 | 2.66 | clean | (only spaces) |
| Targets in another order than the outputs | 3.28 | 2.66 | clean | (only spaces) |
| Learning rate 100 times too high | 3.20 | 2.35 | clean | tttttttt ttthe |
| No positions | 3.21 | 0.075 | clean | picks up the order at the shop. |

Read the table again and look for groups. There are only four pictures:

@steps
1. **Loss too good, nonsense text.** The model sees the answer. Look for the mask, the shift, or a wrong side in softmax or reshape.
2. **Loss stops early at about 2.7.** Here this is the loss if you only know how often each letter appears. The model does not use the input. Look for broken connections: residual, targets, gradients.
3. **Loss goes down slowly and stops high.** Softmax twice, or the learning rate.
4. **Everything looks fine, and there is still a bug.** The last row.
@end

@live The interviewer shows you a loss of 0.001
I: Look, it learned perfectly in 300 steps. Are you happy?
Y: No, I am worried. The text has choices: after "the" there can come a rider, a shop or a customer. Nobody can predict this perfectly. So a loss of 0.001 is impossible for an honest model. It must see the answer.
I: How do you prove it?
Y: With one test. I run the model, then I change only the last token of the input and run it again. All earlier outputs must be exactly the same. If output 5 changes when I change token 48, information comes from the future.
I: The test is clean, and the loss is still 0.001.
Y: Then the mask is right, and the *targets* are wrong. Probably the target at position 5 is token 5 itself and not token 6. The model only has to copy its input. I print the first five inputs and targets side by side as text.
N: "Impossible for an honest model" shows that the candidate thinks about the data and not only about the code.
@end

## The bug that you cannot see {must}
Without positions, the small model was nearly as good as the right one. Why? The text is short and repeats itself, and the mask gives a little information about the order, because each token sees another number of earlier tokens.

So a test with a simple text did not find it. A better test: a task in which *only the order* matters.

```text file="A task that needs positions"
Input   "a b c d | reverse"      wanted   "d c b a"
Input   "b a d c | reverse"      wanted   "c d a b"          the same letters, another result
```
The general rule: **for each part of the model, invent a task that is impossible without it.** If the model solves it, the part works.

## The four lines that are wrong most often {must}
```python
# 1. The shift: the target of position i is the NEXT token
x, y = tokens[:, :-1], tokens[:, 1:]

# 2. The loss wants raw scores, never softmax before
loss = F.cross_entropy(logits.reshape(-1, vocab), y.reshape(-1))

# 3. The order of the three calls
opt.zero_grad(); loss.backward(); opt.step()

# 4. Joining the heads: first swap the sides back, then reshape
out = out.transpose(1, 2).reshape(B, T, D)
```
`reshape` never complains, as long as the number of elements fits. That is why it hides so many bugs. In the table, the wrong order of the heads gave a *better* loss than the right model, because it mixed the positions, and the future came in.

## When it is not a small model {must}
In a large training, you cannot simply start again. The questions are the same, but the order changes:

| You see | First question | Then |
|---|---|---|
| Sudden jump of the loss | Can I repeat it from the last save, with the same data? | Yes: data or code. No: a machine |
| Slow rise for hours | Did the size of the gradients grow before? | Lower the learning rate, go back to an earlier save |
| NaN | In which block does it appear first? | Numbers too large for 16 bits, empty batch |
| Good loss, bad tests | Are the test texts prepared in the same way as the training texts? | Marks, tokenizer, spaces |
| Slower each hour | Memory, data loading, one slow GPU | Measure the parts of one step |
| Different result after a restart | Was everything saved: optimizer, position in the data, random numbers? | Compare the loss of the first 10 steps |

[Training across many GPUs](#training-scale) and [design 18](#case-training) have the complete stories.

@live The interviewer describes a problem of a large run
I: A 100B model, loss was 1.9 and jumped to 2.6 after two weeks. What now?
Y: First I protect what we have: I keep the last three good saves. Then I start the save from before the jump on a few other servers with the same data. If it jumps again at the same step, a machine is not the reason.
I: It jumps again.
Y: I look at the batches of these steps. Are they from a new source, or very long repeated texts? And I look at the size of the gradients in the hours before. If I find a bad source, I skip these files and continue. If the gradients were growing, I go back a little further and lower the learning rate.
I: The team wants to simply continue. "It will come down again."
Y: Sometimes it does, and I would let it run for one or two hours *beside* my tests, because that costs less than an empty cluster. But I set a limit: if it is not under 2.0 by 14:00, we go back.
N: Protect, repeat, separate the causes, and a time limit for hope.
@end

## Exercise: find them by reading {must}
Eight lines, five bugs. Cover the answers.

```python
def attention(x, W_q, W_k, W_v, n_head):
    B, T, D = x.shape
    q, k, v = x @ W_q, x @ W_k, x @ W_v
    q = q.view(B, n_head, T, D // n_head)
    k = k.view(B, n_head, T, D // n_head)
    v = v.view(B, n_head, T, D // n_head)
    att = q @ k.transpose(-2, -1) / math.sqrt(D)
    mask = torch.triu(torch.ones(T, T))
    att = att.masked_fill(mask == 0, -1e9)
    att = F.softmax(att, dim=1)
    return (att @ v).reshape(B, T, D)
```
@q Bug 1: the three view lines
`view(B, n_head, T, ...)` mixes tokens and heads. It must be `view(B, T, n_head, D // n_head).transpose(1, 2)`.
@end
@q Bug 2: the square root
Each head has D / n_head numbers. So it must be `math.sqrt(D // n_head)`. With 32 heads, the scores are 5.7 times too small, and the shares are too equal. It trains, but worse. This is the most difficult one to notice.
@end
@q Bug 3: the mask
`triu` keeps the part *above* the diagonal. So each token sees only itself and the future. It must be `tril`.
@end
@q Bug 4: softmax
`dim=1` is the side of the heads. It must be `dim=-1`: for each token, the shares over all tokens that it looks at.
@end
@q Bug 5: the last line
Before `reshape`, the sides must be swapped back: `(att @ v).transpose(1, 2).reshape(B, T, D)`. Also, the output table `W_o` is missing. It is not a crash, but the heads are never mixed.
@end

## Say it in the interview {must}
@say
"Before I read the code line by line, I run three quick tests. Loss at step 0: is it near the logarithm of the number of classes? Learning a few examples by heart: does the loss go to zero? And the future test: if I change the last token, do earlier outputs stay the same? These three separate most bugs into groups. If the loss is too good, information leaks. If it stops at the level of guessing by frequency, the model does not see its input. Then I know where to read."
@end

## Check yourself {extra}
@q The loss at step 0 is 0.4, with 50,000 classes. What is wrong?
Guessing gives 10.8. So the model already knows the answers: it is a trained model that was loaded, or the average is calculated over many masked positions that count as 0.
@end
@q Training loss 0.8, test loss 0.3. Can that be?
Yes. In training, dropout is active, and the average is taken while the model is still learning. Or the test texts are easier, or are copies. Look at the texts first.
@end
