group: Concepts: inside the model
title: Positions and long context
lead: How a model knows which word came first, why a model that was trained with 8,000 tokens fails at 9,000, and what "1 million tokens" really means.
---
## The question behind this page
Attention compares tokens like a bag of words. Mix the words of a sentence, and the comparison gives the same results. But the order carries the meaning: "Refund Priya, not Arun" is not "Refund Arun, not Priya". So the model must get the position from somewhere. How this is done decides how long a text can be.

@html
<div id="lvUI"></div>
@end

## Four ways to say "I am number 5" {must}
| Way | How it works | Problem | Used in |
|---|---|---|---|
| A learned table | Position 5 has its own vector, which is added to the token | Position 1,025 does not exist, if the table has 1,024 rows | GPT-2, BERT |
| Fixed waves | A pattern of sine waves is added to the token | Weak for long texts | The first transformer |
| Distance as a penalty (ALiBi) | The further away a token is, the more is subtracted from its score | Far tokens are almost ignored | Some models |
| **Rotation (RoPE)** | The query and the key are turned by an angle that depends on the position | Needs care when texts get longer | Most open models today |

## Rotation, with a clock {must}
RoPE sounds difficult and is not. Imagine the hand of a clock. Each position turns the hand by the same angle, for example 10 degrees.

```text file="A token at position 3 looks at a token at position 1"
Position 1     hand at 10°
Position 3     hand at 30°            difference 20°

The same two tokens later in the text, at 101 and 103
Position 101   hand at 1,010° = 290°
Position 103   hand at 1,030° = 310°  difference 20°       the same!
```
Attention compares two vectors, and the result depends on the *angle between them*. So it depends only on the **distance** of the two tokens and not on the absolute position. "The word two places before me" looks the same everywhere in the text. That is exactly what language needs.

**Why many clocks?** One hand is not enough. After 36 positions of 10 degrees, it is back at the start, and position 1 looks like position 37. So the vector is cut into pairs, and each pair is a clock with its own speed.

```text file="A head with 128 numbers = 64 clocks"
Clock          One full turn after       Useful for
first                 6 tokens           the next word, grammar
number 17            63 tokens           the sentence
number 33           628 tokens           the page
last             54,000 tokens           the chapter
```
It is the same idea as seconds, minutes and hours.

@live The interviewer asks about RoPE
I: Why do you rotate the query and the key, but not the value?
Y: The position should decide *where* the token looks. This is the comparison of query and key. The value is *what* it takes. If I rotated the value, the content of the word "refund" would change with its place in the text.
I: What is better than a learned table?
Y: Two things. It has no last row, so I can at least try longer texts. And it knows distances. With a table, the model must learn separately that 5 and 7 are as far apart as 505 and 507.
I: So RoPE works for any length?
Y: No, and this is the trap. The slow clocks have only made a small part of their turn in training. If I trained with 8,000 tokens, the model has never seen the angles for 20,000. It gets angles that mean nothing, and the text becomes nonsense.
N: The last answer corrects a common half-truth: "RoPE generalizes to longer texts". It does, but only with help.
@end

## What happens after the last known position? {must}
Everybody says "it breaks". I measured how. A small transformer learned one simple task: a random sequence comes twice, and in the second half it must continue correctly. In training, the texts had at most **64 tokens**.

```text file="Right tokens, by length of the text (small models, measured)"
Length of the text           32      64      96     128     256
Rotation (RoPE)             98%     99%     39%     22%      4%          4% is close to guessing
Learned table               98%     80%      -      33%     17%
```
It does not become slowly worse. It falls off a cliff directly after the trained length, and there is **no error message**. The model still writes fluent tokens, only wrong ones.

Then I continued the training of the RoPE model with texts of up to 256 tokens:

```text file="After a little more training with long texts"
Length of the text                        32      64     128     256
0 extra steps                            98%     99%     22%      4%
60 extra steps                           98%     97%     97%     93%
180 extra steps                          99%     98%     98%     97%
```
The first training had 1,000 steps. **Six percent more training repaired almost everything.** The model had not lost the ability to copy. It only did not know what to do with the new angles. This is the reason why model makers can turn an 8,000-token model into a 128,000-token model for a small part of the original cost.

I also tried the trick "slow all clocks down by four" *without* training. In this small model, the result fell from 99% to 10%, also for short texts, because neighbors became hard to tell apart. Large models survive this better, but the direction is the same: changing the angles without a little training is a risk that you must measure.

@live The interviewer has a real case
I: Our model has a window of 8,192. Somebody set the limit in the server to 16,384, and it runs. What happens?
Y: Up to 8,192, nothing. After it, the answers become nonsense, and nobody sees an error. In the monitoring, everything is green. I would look for exactly this: compare the quality of long and short requests. And I would set the limit back today.
I: Customers need 16,000. What now?
Y: Three ways. First, look if there is a version of the same model with a longer window. That is almost always the case, and it costs nothing. Second, change the angles with YaRN and train some hundred steps with our long texts. Third, do we need it? Maybe a search with 5,000 good tokens is better than 16,000 mixed ones.
I: How do you test it?
Y: With the same tasks at different lengths: 4,000, 8,000, 12,000 and 16,000. And the important sentence stands at the start, in the middle and at the end. A single average would hide a hole in the middle.
N: A silent failure, a cheap way first, and a test that can really find the problem.
@end

### Rotation, calculated by hand
One clock is a pair of numbers. To turn a pair (x, y) by an angle: *new x = x·cos − y·sin, new y = x·sin + y·cos*. Take a clock with 30 degrees per position:

```text file="Two tokens with the same content [1, 0], and a third one [0, 1]"
Query at position 5:   [1, 0] turned by 150 degrees      = [-0.87,  0.50]
Key   at position 4:   [1, 0] turned by 120 degrees      = [-0.50,  0.87]      product = 0.43 + 0.43 = 0.87
Key   at position 2:   [1, 0] turned by  60 degrees      = [ 0.50,  0.87]      product = -0.43 + 0.43 = 0.00

The same distances somewhere else in the text
Query at position 105, key at 104                          product = 0.87        equal
Query at position 105, key at 102                          product = 0.00        equal
```
One step away gives 0.87 = cos(30°), three steps away 0 = cos(90°). The absolute position has disappeared from the result. And the *content* still counts: a key with [0, 1] would give other products. So attention sees both: what it is, and how far away.

**Why does the model not simply prefer near tokens?** It can choose. With 64 clocks, each head learns to look at some of them. A head for grammar uses the fast clocks, where one step makes a large difference. A head that searches a name uses the slow ones, where 500 steps change almost nothing.

## Making the window longer {must}
You have a model for 8,000 tokens, and you need 32,000. Training a new one is not possible.

@steps
1. **Slow the clocks down.** If all hands turn four times slower, position 32,000 has the angle that 8,000 had before. All angles are known again. This is **position interpolation**.
2. **But then the fast clocks are too slow.** Neighbors are hard to tell apart now: "not" before or after a word matters. So change mostly the slow clocks and leave the fast ones. This is the idea of **YaRN**, used by many open models.
3. **Train a little with long texts.** Some hundred to some thousand steps are enough, because the model already knows the language.
4. **Test with long texts.** See below. "It gives no error" is not a test.
@end

```text file="What each step brings (typical picture, invented numbers)"
                                       8,000 tokens      32,000 tokens
Original model                              91%                12%     nonsense
Only slowed down                            87%                61%     short texts are a little worse
Slow clocks changed more, + training        91%                84%
```

### How YaRN does it, a little deeper
Each clock has its own speed, so treat them by group:

| Clocks | How far they turned in training (8,192 tokens) | What to do for 32,768 |
|---|---|---|
| Fast, one turn in under about 250 tokens | Many full turns. All angles are known | Leave them. They tell neighbors apart |
| Middle | A few turns | Slow down a little, with a soft change between the groups |
| Slow, one turn in more than 8,192 tokens | Only a part of a turn. Larger angles are unknown | Slow down by 4, so that the largest angle stays the same |

There is one more detail. With four times more tokens to look at, the shares become flatter: each token gets less. So YaRN makes the scores a little larger before the softmax. A model with `"rope_type": "llama3"` in its settings uses a similar idea with groups.

## "1 million tokens" on the box {must}
A long window has three different limits. Always ask which one is meant.

| Limit | Question | Who solves it |
|---|---|---|
| **Memory** | Does the KV cache fit? | Smaller KV cache, more GPUs. See [Model families](#architectures) |
| **Angles** | Does the model know such positions? | RoPE with changes, and training |
| **Use** | Does it *find and combine* what is there? | Only training with long tasks, and tests |

The third one is the honest limit. A model can accept 1 million tokens and still use only a part of them well.

```text file="Three tests with the same 100,000 tokens, from easy to hard"
Find       "What is the secret number?"  It stands in one sentence.             almost all models: near 100%
Many       "List all 12 deadlines in this contract."                            some are missing
Combine    "Which of the 12 deadlines would change if clause 4 is removed?"     much worse
```
The first test is called **needle in a haystack**. It is in every advertisement, because it is the easiest one. Ask for the other two.

@live The interviewer pushes on long context
I: The new model takes 1 million tokens. So we can close the retrieval team?
Y: Let me calculate one question. 1 million tokens at $0.50 per million is 50 cents. With search, I send 5,000 tokens: a quarter of a cent. That is 200 times cheaper. A cache helps for the same documents, but not if each user has others.
I: Money is not a problem.
Y: Then there are three more reasons. Our documents have 24 billion tokens, so I must choose anyway. Permissions: I cannot put everything into one prompt if people may see different things. And quality: for questions that need several places, I would test it before I believe it.
I: When would you use the long window?
Y: When the whole document is needed: compare two contracts, find contradictions, work in a code project. There, search would cut away exactly the connections that matter. So I would use both: search finds the documents, and the long window reads them completely.
N: Cost, amount, rights, quality, and then a clear case *for* it. The candidate was not defending a side.
@end

### Which model for a long text? A small calculation first
```text file="Question: 30 contracts with 60,000 tokens each, 5 questions about each one"
Way 1   whole contract in the prompt, with a cache
        first question    60,000 tokens written to the cache
        4 more            60,000 x 10% each                         = 84,000 tokens of price for each contract
Way 2   search: 5 x 4,000 tokens                                    = 20,000
Way 3   first a list of facts (one pass), then answer from it       = 60,000 + 5 x 2,000 = 70,000
```
Way 2 is the cheapest, and weak for "does any clause contradict another one?". Way 1 costs four times more and sees everything. Way 3 is a good middle: the list of facts can be checked once by a person, and all later questions use it. So the choice is about the *kind of question* and not about "how large is the window".

## Where in the prompt should the important part stand? {must}
Models use the beginning and the end of a long text better than the middle. This was found in 2023 with 20 documents in the prompt, and the right one at different places. The curve had the form of a U. It is called **lost in the middle**. New models are much better at it for simple questions, and it still appears when several facts must be combined.

```text file="A prompt that respects this"
1  Rules and role                 the start, always the same, so it can be cached
2  Long documents                 the middle, the best one FIRST or LAST, never in the center
3  The question                   the end
4  The most important rule again  the end: "Answer only from the documents. Name the source."
```
| Situation | What helps |
|---|---|
| 20 documents from a search | Send 5, or put the best at both ends |
| A contract with 80 pages | Ask first: "Which clauses matter for the question?" Then answer only from these |
| A chat with 200 messages | A summary at the start, the last 10 messages at the end |
| A rule is forgotten after an hour | Repeat it in the last message, by code |

**Why does it happen?** Two reasons work together. In training, most texts are short, and for the next word, the near words are the most useful. So the model has a habit to look at the end. And the first tokens get much attention for technical reasons, which are explained in the next section.

## Why the first token gets so much attention {extra}
If you look inside a model, you see something strange. Many heads give 50% or more of their attention to the very first token, even if it is only a start mark. This is called an **attention sink**.

The reason: the shares must add up to 100%. If a head finds nothing useful, it must put its attention somewhere. The first token is always visible, so it becomes the place for "nothing".

This matters in practice. A chat becomes too long, and somebody removes the oldest tokens from the KV cache. The model breaks at once. If you keep the first few tokens and remove the ones after them, it continues normally. The same finding is used in many engines.

## What goes wrong in production {must}
@story An invented incident: the setting that nobody read
A team runs an open model with a "128K" window. For short chats it is perfect. With contracts over 30,000 tokens, it repeats sentences. The settings file of the model has a block with the name `rope_scaling`. Their engine was old, did not know this block, and ignored it with one line in the log.
@end

| What you see | Likely cause | What you do |
|---|---|---|
| Nonsense after a certain length, always the same one | The angle settings are not used | Compare the settings of engine and model. Test at 90% of the window |
| Good with short, slightly worse than before | The window was made longer without training | Use the original for short texts |
| Facts from the middle are missing | It accepts the length but does not use it | Put important text first and last, or send less |
| The first word is very late | Reading grows with the square of the length | [Cache](#prompt-caching), or send less |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Window of an open model | The one it was trained for | Longer needs training and tests | You can train |
| Long window or search | Search to choose, window to read | Cost, rights, quality | Everything fits and is asked many times |
| Test for long texts | Several facts that must be combined | Finding one needle is too easy | - |
| Shortening a chat | Keep the start, summarize the middle | The start holds rules, and the attention sink | - |

@say
"Attention alone does not know the order, so we add positions. Most models use rotary embeddings: the query and key are rotated by an angle that depends on the position, so their comparison depends only on the distance. For longer texts than in training, the angles are unknown, so we slow the rotation down and train a little more. But a long window has three limits: memory, positions, and if the model really uses the text. I test the third one with questions that combine several places."
@end

### Research and sources
@refs
1. Su et al., "RoFormer: Enhanced Transformer with Rotary Position Embedding", 2021. The authors turned queries and keys by an angle for each position and compared it with other methods in several language tasks. It was as good or better. What it means for you: this is the method in most open models. [Paper](https://arxiv.org/abs/2104.09864)
2. Peng et al., "YaRN", ICLR 2024. The authors made the window of Llama models up to 128,000 tokens long. They changed fast and slow rotations differently and needed only a short extra training. What it means for you: look for `yarn` in the settings of a model, and check that your engine supports it. [Paper](https://arxiv.org/abs/2309.00071)
3. Hsieh et al., "RULER: What's the Real Context Size of Your Long-Context Language Models?", 2024. The authors gave 17 models tasks of increasing length, not only finding one fact but also collecting, counting and following names. Almost all were perfect at finding one needle, and most became clearly worse in the other tasks, long before the promised length. What it means for you: test your own task at your own length. [Paper](https://arxiv.org/abs/2404.06654)
4. Xiao et al., "Efficient Streaming Language Models with Attention Sinks", ICLR 2024. The authors found that models put much attention on the first tokens. If these stayed in the cache, models could write very long texts with a small window. If not, they failed. [Paper](https://arxiv.org/abs/2309.17453)
@end

## Spot the mistake {must}
@q "It passed the needle test at 1 million tokens, so it understands long documents."
It can find one sentence. Combining ten places is another task, and usually much worse.
@end
@q "RoPE adds the position to the token."
It adds nothing. It *turns* queries and keys inside each attention layer. The notebook of the token stays clean.
@end
@q "The model got a longer window, and nothing else changed."
Often the short texts become a little worse. Compare both.
@end

## Check yourself {extra}
@q With 10 degrees per position, which positions look the same as position 4 for this one clock?
40, 76, 112 and so on, always 36 later. Only the slower clocks can tell them apart.
@end
@q Your engine supports a 128,000 window, but you allow only 32,000. Name three good reasons.
Memory for each user, time to the first word, and your own test shows that the answers get worse after 32,000.
@end
@q A model was trained with 8,192 tokens and has a clock with one full turn in 54,000 tokens. How far did this clock turn in training?
8,192 / 54,000 = 15% of a turn, about 55 degrees. At position 32,000 it would stand at 213 degrees, an angle that the model has never seen.
@end
@q You test a long-context model with one hidden sentence and get 100% at all places. Your users still complain. What do you test next?
Tasks that need several places: "list all", "compare A and B", "what changes if". And *similar* wrong sentences near the right one. A single strange sentence in a normal text is easy to find, because nothing else looks like it.
@end
