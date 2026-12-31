group: Concepts: retrieval
title: Training embedding models
lead: How a model learns that two sentences mean the same, why the difficult wrong examples matter most, and how to adapt an embedding model or a reranker to your own documents.
---
## The question behind this page
Your search finds "delivery is late" for the question "Where is my parcel?". But it does not know that in your company "RTO" means "returned to origin". The embedding model has never seen your words. Can you teach it? This is one of the most useful trainings for a company, and one of the cheapest.

How embeddings are used is on [Embeddings and vector search](#vector-search).

@html
<div id="lvUI"></div>
@end

## The idea: pull together, push apart {must}
The model gets a question and a text and gives each a vector. For a right pair, the vectors should be near. For a wrong pair, they should be far apart. This is called **contrastive learning**.

```text file="One step: a question, its right text and three wrong ones"
Question: "money not back after RTO"
                                                    Similarity now     Wanted
Refund after a returned parcel      right               0.80             up
Refund after you send it back       wrong, similar      0.62             down
Delivery times                      wrong               0.30             down
Login problems                      wrong               0.10             down
```
The loss is the same as in a language model: choose the right one among four. The similarities become chances with softmax, and the right one should get 100%.

**The temperature.** Similarities lie close together. So they are divided by a small number, such as 0.05, before softmax:

```text file="Why the small number is needed"
Similarities          0.80    0.62    0.30    0.10
Divided by 1          34%     28%     21%     17%       the model thinks it is nearly guessing, and pushes everything
Divided by 0.05       97%      3%      0%      0%       only the similar wrong text still teaches something
```

### Where do the wrong texts come from?
| Source | Cost | How much it teaches |
|---|---|---|
| **The other pairs in the batch.** With 256 pairs, each question has 255 wrong texts for free | Nothing | Little. Most are too easy |
| **Hard negatives:** texts that the present search puts at place 2 to 20, but that are wrong | One search | A lot. They are the real mistakes of your system |

This is the most important point of the page. A model that only sees easy wrong texts learns "refund is not login". It already knew that. A model with hard ones learns the difference between "return by the customer" and "return by the courier".

**Danger: false negatives.** The text at place 3 may be a second *right* answer. Then you teach the model something wrong. So let a strong model or a reranker check them first, and throw doubtful ones away.

@live The interviewer pushes on negatives
I: Why does a larger batch make the model better here? In normal training, the batch size is only about speed.
Y: Here, the batch is also the exam. With 8 pairs, the model must find the right text among 8. With 4,096, among 4,096. The task becomes harder and more similar to a real search. So here the batch changes *what* is learned.
I: 4,096 does not fit in my memory.
Y: Then I use fewer, but well-chosen hard negatives. 32 pairs with 4 hard ones each often teach more than 1,000 random ones. There are also tricks that calculate the vectors in small parts and the loss over all of them.
I: Your training loss is nearly zero after an hour. Are you finished?
Y: No. That only means that the wrong texts are too easy. I search for new hard ones with the *new* model, because its mistakes are different now, and train another round. Two or three rounds are usually enough.
N: "The loss is zero, so my data is too easy" is an answer that separates people who have done it from people who have read about it.
@end

## Measured: batch size against hard negatives {must}
The two claims above ("a larger batch helps" and "hard negatives teach more") can be tested. I built a small world: 1,000 texts, 50 topics, and 20 texts in each topic that differ only in details. A small model learns to find the right text for a question.

```text file="600 training steps each (measured)"
                                      Right text on place 1     Right topic on place 1     Training loss at the end
Batch 8, other pairs as negatives              25%                     100%                      0.07
Batch 32                                       74%                     100%                      0.07
Batch 128                                      98%                     100%                      0.03
Batch 8 + 4 hard negatives                     66%                      96%                      0.65
Batch 32 + 4 hard negatives                    94%                     100%                      0.06
```
Three lessons are in this small table:

@steps
1. **Look at the first line.** The topic is right in 100% of the cases, and the exact text only in 25%. The model has learned "refund is not login" and nothing finer. In a batch of 8, two texts of the same topic almost never meet.
2. **Hard negatives make a small batch strong.** Batch 8 rises from 25 to 66%, and batch 32 from 74 to 94%, almost as good as a batch of 128, which needs four times the memory.
3. **A low loss proves nothing.** Lines 1 and 2 have the same loss, 0.07, and 25% against 74%. The loss only says how easy the exam was. Line 4 has the *highest* loss and is much better than line 1.
@end

This is why you must measure the search itself (is the right text found?) and never compare the loss of two trainings with different batches.

## Teach it your words, in five steps {must}
@steps
1. **Questions from texts.** You have 50,000 chunks of text and no questions. Let a language model write two or three questions for each: "Which question would an employee ask, if this is the answer? Use the words that employees use." Add real questions from your log.
2. **Remove bad ones.** "What does the text say?" fits every text. Test: does the present search find the text in the first 100? If not, a person looks at it.
3. **Hard negatives** from your own search, checked by a reranker.
4. **Train** a small open embedding model. One GPU, one to three hours.
5. **Compare** on real questions that you kept outside. And *calculate all vectors again*: old and new vectors do not fit together.
@end

```text file="A typical result (invented numbers): the right text is in the first 10"
                              General questions     Questions with company words
Model as downloaded                  88%                     61%
After training                       87%                     84%
```
**Cost:** 67 million chunks must be embedded again. That is the largest part, see the import in [design 2](#case-rag). So do it once and well, and not each week.

## Three shapes of a search model {must}
| Shape | How it compares | Speed | Exactness | Use |
|---|---|---|---|---|
| **Bi-encoder** | One vector for the question, one for each text. Texts are calculated before | Millions in milliseconds | Good | First search |
| **Cross-encoder** (reranker) | Reads question and text *together* | 50 texts in 80 ms | Best | The last 50 |
| **Late interaction** (ColBERT) | One vector for each *word*. Each word of the question looks for its best partner | Between | Between | If one vector is too rough, and you have space |

```text file="Why one vector loses something"
Text:      a page about returns, warranty, and at the end one line about "assembly service costs 499"
Question:  "price of assembly"
One vector for the page     mostly "returns and warranty". The line about assembly is nearly lost
One for each word           "assembly" finds "assembly". Found
Price                       a page has 300 words, so up to 300 small vectors and not one
```

### How late interaction finds the small line
```text file="ColBERT, by hand. Question: 'price of assembly'"
Each word of the question looks for its best partner in the text:
   price       best partner "costs"        0.71
   of          best partner "of"           0.90          (words like this say little)
   assembly    best partner "assembly"     0.98
Points for this text = 0.71 + 0.90 + 0.98 = 2.59

Another text about "price of shipping":
   price 0.95     of 0.90     assembly -> "shipping" 0.31       = 2.16
```
The first text wins, although only one line of it is about the topic. The price is memory: 67 million chunks with 300 words each and 128 numbers per word would be about 2,600 GB, even with 8 bits. So it is used in two ways: for smaller collections, or as a *second* step on the best 1,000, where the word vectors are read from disk.

## Vectors that can be cut {extra}
**Matryoshka training** (named after the Russian dolls) teaches the model to put the most important information into the first numbers. Then you can cut a vector of 1,024 numbers to 256, and it still works.

```text file="67 million texts, 8 bits for each number"
1,024 numbers     69 GB        full quality
  256 numbers     17 GB        a little worse. Search with these, then compare the best 200 with the full ones
```
With a normal model, cutting destroys the vector. So check if your model was trained for it.

### One training step, calculated
```text file="Batch of 3 pairs, similarity divided by 0.05. Numbers in the table are similarities"
                         text 1      text 2      text 3         share of the right one     loss
question 1 (text 1)       0.80        0.70        0.20               88%                    0.13
question 2 (text 2)       0.75        0.72        0.10               35%                    1.04       <- wrong text is nearer
question 3 (text 3)       0.15        0.20        0.60              100%                    0.00
                                                                  average                   0.39
```
How to read it: question 2 is nearer to text 1 (0.75) than to its own text (0.72). So nearly all of the learning in this step comes from this one line: text 2 is pulled, text 1 is pushed away from question 2. Question 3 is already perfect and teaches nothing. **The loss finds the difficult pairs by itself**, but only if they are in the batch.

Usually both directions are calculated: also "which question belongs to text 1?". It costs nothing extra, because the table is the same, read by columns.

### Find hard negatives, and throw out the wrong ones
```text file="For the question 'COD refund kitne din mein'. The present search returns:"
place 1   "Cash orders: refund by bank transfer in 7 days"          the right one
place 2   "Card orders: refund in 5 to 7 days"                      reranker 0.41     -> good hard negative
place 3   "Refund for cash orders: voucher or bank transfer"        reranker 0.87     -> also right! throw it out
place 4   "Refund rules for sellers"                                reranker 0.22     -> good hard negative
place 40  "How to change my address"                                                  -> too easy, not worth it
```
A rule that works: take places 2 to 30, and only those to which the reranker gives less than half of the points of the right text. In a typical company collection, 10 to 20% of the first 30 places are second right answers. If they stay in, the model learns to push right texts away, and the result gets *worse* than without hard negatives. This is the most frequent reason why "hard negatives did not help us".

## Train the reranker too {extra}
Often this brings more than training the embedding model, and you need *no* new index.

| Step | What you do |
|---|---|
| Data | For 1,000 questions: the first 20 results, with a grade from 0 to 3. A strong model gives the grades, people check 200 of them |
| Training | The model reads question and text and gives a number. Better texts must get larger ones |
| Test | Is the right text in the first 5 more often? |

@live The interviewer gives you a choice
I: You have one week. Embedding model, reranker, or better cutting of the documents?
Y: First I look where the right text gets lost, with 100 questions. If it is not in the first 100 results, the first search or the cutting is the problem. If it is in the 100 but not in the 5, it is the reranker. I would guess cutting first, because bad pieces cannot be repaired by any model.
I: It is in the first 100 for 95% of the questions, but only for 70% in the first 5.
Y: Then the reranker. One week is enough: 1,000 questions, grades by a strong model, one night of training. No new index, and I can switch it off with one click.
N: Measure the place of the loss, then choose the cheapest repair with a way back.
@end

## Prompts for the training data, and how to clean it {must}
The questions decide the quality of the whole training. A first version of the instruction gives bad ones:

```text file="Text: 'Cash orders are refunded by bank transfer within 7 days after the courier returns the parcel.'"
Bad questions (from "write a question for this text")
   "What does the text say about cash orders?"             fits to no real user
   "Within how many days are cash orders refunded by bank transfer after the courier returns the parcel?"
                                                           all words are copied: keyword search finds it at once

Good questions (from a better instruction)
   "paid cash, when do I get my money back"
   "COD refund kitne din mein aata hai"
   "RTO done but no refund yet"
```
The better instruction contains: who asks (a customer in a hurry, on the phone), "do not use the important words of the text if there are others", "one of three in Hinglish", and two examples from the real log.

Then clean in three steps, each by program:

| Filter | Throws away | Typical share |
|---|---|---|
| The question fits to more than 5 texts equally | "How does it work?" | 15% |
| More than 60% of its words stand in the text | Copied questions | 20% |
| A strong model says: "This text does not answer it" | Mistakes | 10% |

@live The interviewer asks about the result
I: After the training, your test rises from 61 to 84%. Can I believe it?
Y: Only if the test questions come from real people. If the same language model wrote both the training and the test questions, I measure how well my model knows *its style*. I would keep 300 real questions from the log, from a time after the training data.
I: You have no log. The product is new.
Y: Then ten colleagues write 20 questions each, without seeing the documents. They only get a situation: "You paid cash and sent it back." 200 questions in an afternoon.
I: And after three months, the search gets slowly worse.
Y: Then new words have come: a new product, a new abbreviation. I look at the questions without a click or with a low reranker score, sort them by topic, and train another round with them. The full import is needed again, so I do it two or three times a year and not each week.
N: Real questions for the test, a cheap way without a log, and a rhythm that respects the price of the import.
@end

## What goes wrong in production {must}
@story An invented incident: the half-updated index
A team trains a better embedding model and switches the *question* side on Monday. The 67 million texts are being recalculated, and that takes until Thursday. For three days, new questions are compared with old vectors. The similarities look like normal numbers, between 0.2 and 0.6. The results are almost random.
@end

Vectors of two models live in different worlds, even if they have the same length. Now each index stores the name of its model, the service refuses a question vector from another one, and the new index is built *beside* the old one. The switch takes one second.

| What you see | Likely cause | What you do |
|---|---|---|
| Better in the test, not in use | Test questions were written by the same model as the training questions | Test only with real questions |
| General questions became worse | Trained only with company data | Mix in general pairs, train shorter |
| All similarities are between 0.7 and 0.9 | Normal for some models | Compare places, never use a fixed limit from another model |
| No gain | Negatives too easy | Hard ones from your own search |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Train at all? | Only if company words fail in a test | A new index costs time | A new and better base model |
| Negatives | 4 to 8 hard ones for each question, checked | They carry the learning | The search changes |
| First thing to train | The reranker | No new index | The right text is not in the first 100 |
| New vectors | A second index, then switch | Old and new do not fit together | Never mix |

@say
"An embedding model learns by contrast: pull the right pair together, push wrong ones apart. The hard wrong texts, which the present search ranks high, teach the most, but I must check that they are really wrong. For a company, I let a language model write questions for our texts, take hard negatives from our own search, and train a small model in some hours. The expensive part is to calculate all vectors again, so I look first if a trained reranker is enough. And I test only with real questions."
@end

### Research and sources
@refs
1. Reimers and Gurevych, "Sentence-BERT", EMNLP 2019. With normal BERT, comparing 10,000 sentences with each other took 65 hours. With one vector for each sentence, it took about 5 seconds, with nearly the same quality. [Paper](https://arxiv.org/abs/1908.10084)
2. Karpukhin et al., "Dense Passage Retrieval", EMNLP 2020. A search by vectors, trained with question and answer pairs, found the right passage in the first 20 clearly more often than word search in most tests. One hard wrong text for each question helped a lot. [Paper](https://arxiv.org/abs/2004.04906)
3. Khattab and Zaharia, "ColBERT", SIGIR 2020. One vector for each word, compared at the end, was nearly as exact as a full reranker and much faster. [Paper](https://arxiv.org/abs/2004.12832)
4. Kusupati et al., "Matryoshka Representation Learning", NeurIPS 2022. The authors trained vectors whose first part works alone. [Paper](https://arxiv.org/abs/2205.13147)
@end

## Spot the mistake {must}
@q "We changed the embedding model. The old vectors stay, because both have 1,024 numbers."
The numbers mean something else. All texts must be calculated again.
@end
@q "The similarity is 0.82, so the text is relevant."
0.82 can be high for one model and low for another. Only the order for one question is reliable.
@end
@q "We need labeled data from people, and we have none."
A language model can write questions for your texts. Keep some real questions for the test.
@end

## Check yourself {extra}
@q In the example with temperature 0.05, what does the "login" text teach?
Almost nothing. Its share is 0.00008%. It is already far away.
@end
@q Your search works well in English and badly in Hindi, with the same texts in both languages. What do you do?
Train with pairs across languages: a Hindi question with its English text, and the same text in both languages as a right pair. First test a model that was made for many languages.
@end
@q You train with a batch of 1,000 pairs, and 30 of the questions are about the same page. What goes wrong?
For each of these 30 questions, 29 right texts count as wrong ones. The model is pushed away from good answers. Take at most one pair for each page into a batch, or tell the loss which texts belong together.
@end
@q Two trainings: A ends with loss 0.02, B with 0.4. Which model is better?
You cannot know. The loss depends on the batch size and on how hard the negatives are. Compare them with the same search test.
@end
