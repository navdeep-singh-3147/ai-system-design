group: Concepts: how models learn
title: Pretraining, data and scaling laws
lead: How a model gets its knowledge, why the data matters more than the design, and how to predict the quality of a training that costs millions before you start it.
---
## The question behind this page
You get 1,000 GPUs for one month. How large should the model be? How many tokens? Which texts? You have one try. This question is asked at every company that trains models, and the answer is a calculation.

The machines are on [Training across many GPUs](#training-scale). This page is about size, data and prediction.

@html
<div id="lvUI"></div>
@end

## What pretraining teaches {must}
There is only one task: predict the next token, in trillions of places. It sounds too simple. But look what is needed to be good at it:

```text file="To predict the last word well, the model must have learned ..."
"The capital of France is ___"                                    a fact
"She opened the box and saw that ___ was empty"                   grammar, and who is meant
"17 + 25 = ___"                                                   to calculate
"def is_even(n): return n % 2 == ___"                             to program
"The detective looked at all of us. The murderer is ___"          to understand the whole story
```
After pretraining, you have a **base model**. It continues text. If you ask it "What is the capital of France?", it may write "What is the capital of Spain?", because on the internet, questions often come in lists. To make an assistant of it is the next step, see [Fine-tuning](#fine-tuning).

## The three numbers that belong together {must}
The quality depends on three things: size of the model, number of tokens, and calculation. They are connected:

> **calculation = 6 × weights × tokens**

Why 6? Each weight does about 2 operations for each token when the model reads (multiply and add), and learning costs twice as much again: 2 + 4 = 6.

```text file="What can we do with 1,000 GPUs for 30 days?"
1,000 x 30 x 24                                    = 720,000 GPU-hours
One H100 does 989 trillion operations per second on paper, about 40% in practice
720,000 x 3,600 s x 989e12 x 0.4                   = 1.0e24 operations
```
Now you can spend this on a large model with few tokens, or a small one with many. What is best?

## Scaling laws {must}
If you train many models of different sizes, you find a surprisingly regular picture: each time you use ten times more calculation, the loss falls by about the same share. It is a straight line on a logarithmic paper. So you can train ten small models, draw the line and predict the large one.

**The Chinchilla result (2022):** for a fixed amount of calculation, the loss is lowest with about **20 tokens for each weight**. Earlier models were too large and had read too little.

```text file="Our 1.0e24 operations, divided in the best way"
6 x N x (20 x N) = 1.0e24        N x N = 8.3e21        N = 91 billion weights, 1.8 trillion tokens
```

**But this is not what companies do.** The rule finds the best model for the *training* money. A model is trained once and used for years. A smaller model that has read more costs more to train, and much less for each answer.

```text file="Same quality, two ways (estimated)"
                              Weights     Tokens for each weight     Training      Each answer
Best for training               91B              20                   $1.8M           1.0
Best for many users             30B             250                   about 1.3 x     0.33
```
Llama 3.1 8B read about 15 trillion tokens. That is almost 1,900 for each weight, and nearly 100 times more than the rule says.

@live The interviewer pushes on size
I: So how large is your model?
Y: First I ask: how many people will use it? If it is a research test, I take the 90 billion. If a million people use it each day, the answers cost more than the training after some weeks. Then I take about 30 billion and train it longer. I would also ask if there is enough *good* text. 30 billion times 250 are 7.5 trillion tokens.
I: How do you know that your model will be good before you spend the money?
Y: I train five small models, from 100 million to 3 billion weights, with exactly the same data and settings. I draw the line and predict the loss of the large one. In the first two days of the large run, I compare. If it is above the line, something is wrong, and I stop.
I: The loss is as predicted. But the users are not happy.
Y: The line predicts the *loss*, not if the model can follow an instruction or solve a task. Those can come late or suddenly. So I also test some tasks at each size.
N: Size from the use, a prediction before the money, and the limits of the prediction. This is the reasoning of somebody who has responsibility for a budget.
@end

### Make the prediction yourself
```text file="Five small runs, then one large prediction (invented, but typical numbers)"
Weights       Operations      Loss on new text
0.1B           1e19             3.10
0.3B           1e20             2.72
1B             1e21             2.42
3B             1e22             2.18
                                              each time 10 times more work: the part above 1.2 shrinks by about 20%
                                              (1.90 -> 1.52 -> 1.22 -> 0.98)
Prediction
30B            1e24             1.2 + 0.98 x 0.8 x 0.8 = 1.83
```
The number 1.2 in this example is the part of the loss that *no* model can remove. Text has real surprise: after "My favorite color is", nobody can know the next word. So the curve does not go to zero. It goes to this floor.

Three rules, so that the prediction is worth something:

- **Everything else stays the same:** same data, same tokenizer, same way to set the learning rate for each size. If you use the best rate for the small ones and guess the large one, the line breaks.
- **Look at least two sizes before the target.** From 3B to 30B is one step. From 3B to 1,000B is hope.
- **Compare during the run.** After 1% of the training, the large model must lie on its predicted curve. This is the cheapest moment to find a mistake.

@why
**The learning rate for a size that you cannot test.** You cannot search the best rate for a model that costs millions. A method called **muP** changes the start values and rates of each layer with the width, in such a way that the best rate of a *small* model is also the best for a large one. So the search happens at 1% of the cost.
@end

### Do abilities appear suddenly?
You may hear: "At 10 billion weights it could not add, at 100 billion it suddenly could." Such jumps are called **emergent abilities**. Part of the jump comes from how we measure. If only a completely right result counts, 5 digits with 80% each give 33%, and with 95% each 77%. The skill grew slowly, and the score jumped. So look at a finer measure before you speak of magic.

## The data {must}
Everybody has nearly the same design and the same formulas. The data is the difference.

@flow From the internet to training text. The shares are typical examples. Click a box.
col: a|Web pages|100%|bx|Billions of pages, plus code, books with a license, papers.
col: b|Text only|remove menus|b|Keep the article, throw away navigation, advertising and cookie notes.
col: c|Remove copies|exact and similar|r|The same text on 1,000 pages would be learned by heart.|Each copy wastes calculation and makes the model repeat texts.|Keep everything.|The same licence text ten million times.
col: d|Quality|small classifier|a|A small model gives each page points. Only the best part stays.|A few good tokens teach more than many bad ones.|Only simple rules.|It also removes dialects and unusual topics.
col: e|Clean|private, harmful, tests|r|Remove personal data, and remove the questions of the tests that will be used later.
col: f|Mix|web, code, math ...|t|How much of each kind. This is tested with small models. About 10 to 15% of the start is left.
edge: a>b, b>c, c>d, d>e, e>f
@end

| Question | Good answer |
|---|---|
| Why remove copies? | Repeated texts are learned word by word, so private data can come out again. And calculation is wasted |
| How do you choose the mix? | Train small models with different mixes and compare. Code helps with logic, also outside of code |
| May a text be used twice? | A few times is fine. After about four rounds, it brings less and less |
| Is there enough text? | Good text is limited. So people use better filters, other languages, images, and generated text |

**Generated text (synthetic data).** A strong model writes textbooks, exercises and explanations for a smaller one. This works well if three things are true: there is a *check* (does the program run, is the result right?), there is *variety* (many topics, many styles), and real text stays in the mix. If models learn again and again only from their own unchecked texts, rare things disappear first, and then the quality. This is called **model collapse**.

@live The interviewer pushes on data
I: Your quality filter is a model. Who decides what is "quality"?
Y: That is the important question. If I train the filter with encyclopedia pages as "good", it prefers formal English. Forum posts of a nurse with practical tips get low points. So I look at samples of what is *removed*, for each language and topic, and I set the limits for each group. And in the end, only the test with a small model counts: does the mix make it better?
I: How do you find out if your test questions are in the training data?
Y: I search for longer word groups, for example 13 words in a row, of all test questions in the training texts, and remove these pages. It does not find translated or rewritten questions. So I also use a test that was written after the data was collected.
N: "Look at what is removed" is a habit of people who have really built such a pipeline.
@end

## Removing copies from 10 billion pages {must}
"We remove duplicates" is one line on a slide and one of the largest jobs in the project. Exact copies are easy: calculate a hash of each page and keep one page for each hash. But most copies are *almost* equal: the same news article with another date and another menu.

You cannot compare 10 billion pages with each other. That would be 5 × 10^19 pairs. The usual method is **MinHash**:

@steps
1. **Cut each page into short word groups,** for example all groups of 5 words. Two pages are similar if they share most groups.
2. **Give each group a random number** (a hash), and keep only the *smallest* number of the page. The useful fact: two pages have the same smallest number with exactly the chance that they are similar. 80% common groups = 80% chance.
3. **Do this with 128 different hash functions.** Now each page is a short list of 128 numbers, whatever its length is.
4. **Sort into boxes.** Take the 128 numbers in 16 bands of 8. Two pages that agree completely in one band land in the same box. Only pages in the same box are compared.
@end

```text file="How sharp is the cut? (16 bands of 8 numbers, calculated)"
Similarity of two pages        Chance to land in the same box
50%                                   6%
70%                                  61%
80%                                  95%
90%                                  99.99%
```
So nearly all pages that are 80% equal are found, and most different ones are never compared. The work grows with the number of pages and not with its square.

**Then a decision that people forget:** which copy stays? The longest, the oldest, the one from the original site? And a poem that is quoted on 1,000 pages: once is too rarely for something that everybody should know. Some teams therefore keep 2 or 3 copies of texts that are repeated very often.

## Judging the quality filter {must}
A filter is a small model that gives each page points. Before it decides about trillions of tokens, test it like any other product:

```text file="1,000 pages, read by people, compared with the filter (invented)"
                             People: good       People: bad
Filter keeps                     410                 90          82% of the kept pages are good
Filter removes                   140                360          but 140 of 550 good pages are lost = 25%

Where are the 140 lost ones?     58 forum answers, 31 Indian English, 24 recipes, 27 others
```
The average looks fine. The last line shows the problem: practical knowledge and Indian English disappear. The model would later be weak exactly there. So look at the lost pages **for each group**, and give each group its own limit.

@live The interviewer asks for a plan
I: You have 200,000 dollars for data experiments, before the large run. How do you use them?
Y: I train small models, about 1 billion weights, each for some thousand dollars, and change one thing at a time: the limit of the filter, the share of code, with and without generated texts. Each is measured on the same tests. That gives me about 40 experiments.
I: Do results from 1 billion hold for 100 billion?
Y: Mostly for the *order*: a better mix for the small one is usually better for the large one. Not always for details. So I repeat the two best mixes with a 7B model before I decide.
I: The business wants 30% Hindi in the mix.
Y: Then I ask for the goal. The web has perhaps 0.1% to 1% good Hindi text. For 30%, I would repeat the same pages twenty times, and that brings little. I would use everything that exists, repeat it up to four times, add translated textbooks with a check, and move the rest to the later training steps. And I need a tokenizer that treats Hindi well.
N: Money for experiments, the limits of small models, and a wish that is translated into something possible.
@end

## What goes wrong in production {must}
@story An invented incident: the model that loved cookies
A team trains a 3B model. The loss is excellent, better than predicted. But the model ends many answers with "We use cookies to improve your experience." The step that removes menus had failed for one large site, and 2% of all pages had this line. It is so easy to predict that it *improved* the average loss.
@end

They learned to read 200 random texts from the final data before each training. It takes one hour. Since then they also compare the loss for each source and not only the average.

| What you see | Likely cause | What you do |
|---|---|---|
| Loss below the prediction | Copies, or text that is too easy | Look at the loss per source |
| Loss above the prediction | Damaged data, wrong learning rate | Compare with the small models |
| Great in public tests, weak with users | Test questions in the data | New tests, search for word groups |
| Writes private phone numbers | Copies, no cleaning | Remove copies, filter personal data |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Size | By use: smaller and trained longer | Each answer costs money, for years | Research only |
| Tokens for each weight | 20 is the lowest cost for training, 100 to 2,000 in practice | See above | Good text runs out |
| Before the large run | Five small ones, one line | One try costs millions | Never leave it out |
| Generated text | Checked, varied, mixed with real text | Else the quality falls | - |
| Train from zero at all? | Almost never. Continue with an open model | It costs millions | Another language or kind of data |

@say
"Pretraining is next-token prediction on trillions of tokens. The calculation is six times weights times tokens. For a fixed budget, about 20 tokens for each weight gives the lowest loss, but if many people will use the model, I take a smaller one and train it much longer, because each answer is cheaper. I train small models first and predict the large one from the line. And most of the quality comes from the data: remove copies, filter, choose the mix with small tests, and remove the test questions."
@end

### Research and sources
@refs
1. Hoffmann et al., "Training Compute-Optimal Large Language Models" (Chinchilla), 2022. The authors trained more than 400 models and found that size and tokens should grow together. Their 70B model with 1.4 trillion tokens was better than a 280B model that had used the same calculation. What it means for you: quote the 20 tokens for each weight, and say when you do not follow it. [Paper](https://arxiv.org/abs/2203.15556)
2. Kaplan et al., "Scaling Laws for Neural Language Models", 2020. The first large study that showed the regular lines over many sizes. Its advice on size was corrected later by Chinchilla. [Paper](https://arxiv.org/abs/2001.08361)
3. Penedo et al., "The FineWeb Datasets", 2024. The authors built an open data set with 15 trillion tokens and tested each filter by training small models. A filter for educational pages helped clearly on knowledge tests. What it means for you: the best open description of a data pipeline. [Paper](https://arxiv.org/abs/2406.17557)
4. Schaeffer et al., "Are Emergent Abilities of Large Language Models a Mirage?", NeurIPS 2023. Many sudden jumps disappeared when the authors used a smoother measure. [Paper](https://arxiv.org/abs/2304.15004)
5. Shumailov et al., "AI models collapse when trained on recursively generated data", Nature 2024. Models that learned only from the texts of earlier models became worse in each round. [Paper](https://www.nature.com/articles/s41586-024-07566-y)
@end

## Spot the mistake {must}
@q "Chinchilla says the best model has 20 tokens for each weight."
It is the best for a fixed *training* budget. For a product with many users, much more training on a smaller model is cheaper.
@end
@q "More data is always better."
More good data. A filter that throws away 80% can make the model better with the same calculation.
@end
@q "Our model has a lower loss than theirs, so it is better."
Only if both use the same test text and the same unit. Another tokenizer or easier text changes the number.
@end

## Check yourself {extra}
@q You have 100 GPUs for 10 days. Which size does the 20-token rule give?
100 x 240 h = 24,000 GPU-hours x 3,600 x 989e12 x 0.4 = 3.4e22 operations. N x N = 3.4e22 / 120 = 2.8e20, so N is about 17 billion, with 340 billion tokens.
@end
@q A startup wants a model for Indian law. Pretrain from zero?
No. Take an open model, continue the pretraining with the law texts (some billion tokens), then fine-tune. And use search for the exact text of the laws, because they change.
@end
@q You have 8,000 GPUs for 90 days, with the same speed as in the example. How large is the best model by the 20-tokens rule?
The work is 8 × 3 = 24 times more: 2.4e25 operations. 120 × N² = 2.4e25, so N = 450 billion weights and 9 trillion tokens. If you want cheap answers later, choose fewer weights and more tokens.
@end
@q Your loss is exactly as predicted, but the model is bad at math. What went wrong?
Maybe nothing in the training. The loss is an average over all text, and math is a small part. If only 0.5% of the tokens are math, a weakness there is invisible in the average. Measure the loss for each kind of text separately, and look at the mix.
@end
