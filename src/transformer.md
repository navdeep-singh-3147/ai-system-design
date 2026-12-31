group: Concepts: inside the model
title: The transformer, step by step
lead: The most common first question in AI interviews is "explain the transformer". Here is every part, with small numbers that you can calculate by hand, and the reason why each part exists.
---
<!--use-->

**No case requires this page.** It is for rounds with questions about models and training.

<!--/use-->

## The question behind this page
"Explain how a transformer works" sounds easy. Most answers list words: attention, multi-head, feed-forward, normalization. Then the interviewer asks "why do you divide by the square root of d?" or "what happens if I remove the residual connection?", and the list does not help. This page gives you the reason for each part.

[How LLMs generate text](#llm-basics) shows the model from outside. Here we open it.

@html
<div id="lvUI"></div>
@end

## The whole machine {must}
@flow One block of a transformer. A large model has 30 to 100 of them. Click a box.
col: a|Token ids|numbers|bx|A table gives each id a list of numbers, called a vector. In an 8B model it has 4,096 numbers.
col: n1|Normalize|same size|t|Brings the numbers to a similar size, so that training stays stable.
col: b|Attention|tokens exchange|b|The only place where one token can learn something from another.
col: n2|Normalize|same size|t|The same again before the next part.
col: c|Feed-forward|each token alone|a|Each token is processed by itself. Most weights, and much of the knowledge, are here.
col: d|Scores|one per token|r|After the last block: one score for each entry of the vocabulary.
edge: a>n1, n1>b, b>n2, n2>c, c>n1_:next block, c>d
@end

The vector of a token goes through all blocks like a **shared notebook**. Each part reads it, calculates something and *adds* the result. Nothing is overwritten. This is called the **residual stream**, and it is the best picture to keep in your head.

## Attention, by hand {must}
Attention answers one question for each token: *which earlier tokens matter to me now, and what do I take from them?* Take three earlier tokens and the word "it". To keep it small, each vector has four numbers.

@steps
1. **Three vectors for each token.** The model multiplies the token's vector with three learned tables. The results are the **query** (what am I looking for?), the **key** (what do I offer?) and the **value** (what do I give if I am chosen?).
2. **Compare.** The query of "it" is multiplied with each key, number by number, and the results are added. A large result means "this fits".
3. **Divide** by the square root of the vector length. Here √4 = 2.
4. **Turn into shares** with softmax. All shares are positive and add up to 1.
5. **Mix the values** with these shares.
@end

```text file="The numbers"
                    trophy     suitcase     because
query · key           4           2            0
divided by 2          2           1            0
shares (softmax)     67%         24%           9%
values            [10, 0]     [0, 10]       [1, 1]          (only two numbers shown)

result = 0.67 x [10,0] + 0.24 x [0,10] + 0.09 x [1,1] = [6.7, 2.5]        "mostly trophy"
```
The formula in papers says the same thing: *softmax(Q·Kᵀ / √d)·V*. Read it from the inside to the outside: compare, make smaller, turn into shares, mix.

### Why divide by the square root?
Multiply two lists of random numbers and add up the results. The longer the lists, the larger the sum becomes, up or down.

```text file="How large the comparison gets, measured with random vectors"
Length of the vectors      Typical size of query · key
   4                              2.0
  64                              8.0
 512                             22.5         it grows with the square root of the length
```
Softmax reacts strongly to large numbers. With scores 4, 2, 0 the shares are 87%, 12% and 2%. With 16, 8, 0 the first one gets 99.97%. Then all other tokens get nothing, and almost no learning signal goes back to them. Dividing by √d keeps the scores at a normal size, whatever the length is.

### Why only look back?
When a model writes, the later words do not exist yet. In training they do exist, because the whole text is given. So they must be hidden, or the model would simply copy the next word. The **causal mask** sets the score for all later tokens to minus infinity, and softmax makes it 0%.

```text file="Who may look at whom? (x = yes)"
            The   cat   sat   down
The          x
cat          x     x
sat          x     x     x
down         x     x     x     x
```
This has a great advantage: one text with 1,000 tokens gives 1,000 exercises at once, because every position predicts its next token at the same time.

### Why several heads?
One head can look for one kind of thing. In "The keys that Priya left on the table **are** lost", the word "are" needs the subject ("keys", so plural) *and* the topic ("lost"). So the vector is cut into parts, and each part does its own attention.

```text file="An 8B model: 4,096 numbers, 32 heads"
Each head works with 4,096 / 32 = 128 numbers.
32 heads x 128 = 4,096. So 32 heads cost about the same as one large head, but they can look at 32 different things.
```

@live The interviewer keeps asking "why"
I: If I train a model without the causal mask, what do I see?
Y: The training error falls to almost zero very quickly, because the model copies the next word from the input. Then I let it write, and it produces nonsense, because now there is nothing to copy. An error that falls too fast is the typical sign.
I: What does it cost to make the text twice as long?
Y: Each token looks at all earlier ones. So twice the length means four times the comparisons. The feed-forward part only doubles. For short texts, the feed-forward part is the larger one. At some ten thousand tokens, attention takes over.
I: Is the attention table an explanation of what the model thinks?
Y: Only partly. It shows from where information *can* flow. But it does not show what was done with it later. Tests have found cases where other attention shares lead to the same answer. So I use it as a hint and not as a proof.
N: Three "why" questions, and each answer names something that you could observe. That is how you show that you have understood it and not only read it.
@end

## The feed-forward part {must}
After the tokens have exchanged information, each one is processed alone:

@steps
1. The vector is made **wider**: from 4,096 to 14,336 numbers.
2. A simple curve decides which of these numbers stay active. Without this bend, all layers together would be only *one* large multiplication.
3. The vector is made **narrow** again, and the result is added to the notebook.
@end

You can imagine it as a very large set of "if this pattern, then add that" rules. Researchers could change a fact, such as the city of the Eiffel Tower, by editing one of these parts. So a good short answer is: *attention moves information, feed-forward looks things up*.

```text file="Where the weights of an 8B model are"
Attention         42 million for each block
Feed-forward     176 million for each block         81% of the block
32 blocks                                           6.98 billion
Two token tables    2 x 128,256 x 4,096             1.05 billion
Total                                               8.03 billion
```

## Two small things that make deep models possible {must}
| Part | What it does | Without it |
|---|---|---|
| **Residual connection** ("add the result") | The signal can go directly through 80 blocks, and the learning signal can come back | The early blocks learn almost nothing. Deep models become *worse* than flat ones |
| **Normalization** | Keeps the numbers at a similar size in each block | The numbers grow or shrink from block to block, and training breaks |

**Before or after?** The first transformer normalized *after* adding. Almost all models today normalize *before* each part. Then the notebook itself is never changed, the learning signal has a free way, and the training starts more stable. A good short answer: "pre-norm keeps the residual path clean."

```text file="Why adding helps: the learning signal after 50 blocks"
Without adding    each block multiplies the signal, for example by 0.8       0.8^50 = 0.00001     nothing arrives
With adding       each block multiplies by (1 + a small number)              stays near 1
```

## From the last vector to a word {must}
After the last block, the vector of the last token is compared with all entries of the vocabulary. Each gets a score, called a **logit**. Softmax makes chances out of them, and [sampling](#llm-basics) chooses one.

Small models often use the same table at the entrance and at the exit. It is called **weight tying** and saves memory: in a 1B model, the table can be a fifth of all weights. Large models usually keep two tables, because there it saves only a few percent.

## What changed since 2017? {must}
Interviewers like this question, because it shows if you read about models or only use them.

| Part | 2017 | A typical open model today | Why |
|---|---|---|---|
| Shape | Encoder and decoder | Decoder only | One simple task for all: predict the next token |
| Position | Added to the input | Rotation inside attention (RoPE) | Works better for long texts, see [Positions](#positions) |
| Normalization | LayerNorm, after | RMSNorm, before | More stable, a little cheaper |
| Bend in the feed-forward | ReLU | SwiGLU, with a gate | Better quality for the same number of weights |
| Keys and values | One set per head | Shared by groups, or compressed | Smaller KV cache |
| Feed-forward | One for all tokens | Often many experts | More knowledge for the same work |

## What goes wrong in production {must}
@story An invented incident: the mask that was forgotten
A team trains a small model to complete addresses. The error in training is 0.02, better than all large models. Everybody is happy. In production, it repeats the last word. A young engineer prints the input of the attention: the mask had the wrong shape and was silently ignored.
@end

They added two tests that every transformer should have. They run in a second:

| Test | How | What it finds |
|---|---|---|
| **Look into the future** | Change the last token of the input. The outputs of all *earlier* positions must stay exactly the same | A missing or wrong mask |
| **Learn one example by heart** | Train on the same 5 texts for 300 steps. The error must go to almost 0 | Any broken connection in the model |
| **First error** | Before training, the error must be near ln(vocabulary). For 128,256 entries that is 11.8 | A wrong start or wrong targets |

You find these tests as working code in [ML coding from scratch](#ml-coding).

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Pre-norm or post-norm | Pre-norm | Stable without tricks | Very deep models use mixtures of both |
| Number of heads | So that each head has 64 to 128 numbers | Enough for one relation | - |
| Width of the feed-forward | About 2.7 to 4 times the vector | Knowledge needs place | You use experts |
| Own implementation | For learning and interviews only | Libraries have fast, tested attention | Research |

@say
"A transformer is a stack of equal blocks. Each token has a vector, and the blocks add information to it. In attention, a token compares its query with the keys of all earlier tokens, turns the results into shares, and mixes the values. Then the feed-forward part processes each token alone. We divide by the square root of the size so that softmax does not become extreme, we mask the future so that training is honest, and residual connections with normalization make it possible to train 80 blocks."
@end

### Research and sources
@refs
1. Vaswani et al., "Attention Is All You Need", NeurIPS 2017. The authors replaced recurrent networks for translation by attention alone. On two translation tests, the quality was better than the best systems of that time, and training was much faster, because all words are processed at the same time. What it means for you: the speed was as important as the quality. [Paper](https://arxiv.org/abs/1706.03762)
2. Xiong et al., "On Layer Normalization in the Transformer Architecture", ICML 2020. The authors compared normalization before and after each part. With "after", the learning signal at the start was very large near the output, so training needed a slow start. With "before", it could be left out. What it means for you: this is the reason for pre-norm. [Paper](https://arxiv.org/abs/2002.04745)
3. Shazeer, "GLU Variants Improve Transformer", 2020. The author tested several gated forms of the feed-forward part with the same number of weights, and they were better than the usual one. He wrote openly that he has no explanation for it. What it means for you: not every choice has a deep reason, and you may say so. [Paper](https://arxiv.org/abs/2002.05202)
@end

## Spot the mistake {must}
@q "Attention is where the model stores its knowledge."
Mostly not. It moves information between tokens. Most weights, and many facts, are in the feed-forward parts.
@end
@q "More heads make the model more expensive."
The vector is divided between the heads. 32 heads with 128 numbers cost about the same as one head with 4,096.
@end
@q "The transformer understands the order of the words by itself."
No. Without position information, "dog bites man" and "man bites dog" give the same mix. See [Positions](#positions).
@end

## Check yourself {extra}
@q In the example, change the score of "suitcase" from 2 to 4. What are the shares?
Now two tokens have the score 4. After dividing by 2: 2, 2, 0. The shares are 47%, 47% and 6%. The model is undecided between trophy and suitcase.
@end
@q Why can all tokens of a prompt be read at the same time, but an answer only token by token?
In a prompt, all tokens are known. Each looks only at earlier ones, which are there. In an answer, token 5 must be chosen before token 6 can be calculated.
@end
@q You remove all feed-forward parts. What happens?
The model can still move information, for example copy a name from before. But it has lost most of its weights and its bends, so it knows and calculates much less.
@end
