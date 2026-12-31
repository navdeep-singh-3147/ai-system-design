group: Concepts: retrieval
title: Chunking, hybrid search and reranking
lead: How to cut documents into chunks, how to combine two kinds of search, and how a careful second step puts the right chunk on top.
---
## The question behind this page
Your vector search works. But the assistant still gives wrong answers. You look at ten of them. In seven cases, the right text was in the company's documents, and the model never saw it. So the problem is not the model. How do you get the right chunk in front of it?

@html
<div id="lvUI"></div>
@end

@flow From a question to the five best chunks. Click a box.
col: q|Question|make it complete|bx|A follow-up such as "and for managers?" is changed into a full question first.
col: v|Vector search|by meaning|b|Finds other words for the same thing. Returns the best 100. ;; w|Keykeyword search|by exact words|a|Finds codes, names and rare words. Returns the best 100.
col: m|Merge|one list|t|Both lists are combined by position, not by score. The best 50 stay.
col: r|Rerank|read carefully|r|A second model reads the question and each chunk together, and sorts them again.
col: a|Best 5|to the model|t|Only these go into the prompt, with their titles and links.
edge: q>v, q>w, v>m, w>m, m>r, r>a
@end

## Step 1: cut documents into chunks {must}
A document can have 80 pages. One embedding cannot stand for all of it, and the model should not read all of it. So we cut it into **chunks**.

How large should a chunk be? Look at one page of a travel policy:

```text file="The page"
## Hotels
In India, the limit is 6,000 rupees per night.
In Mumbai and Delhi, it is 9,000 rupees.
Managers may book one class higher.

## Flights
Economy for all flights under 6 hours.
```
```text file="Bad: cut after a fixed number of letters"
Chunk 1    ## Hotels In India, the limit is 6,000 rupees per night. In Mumbai and De
Chunk 2    lhi, it is 9,000 rupees. Managers may book one class higher. ## Flights Econ
```
```text file="Good: cut at the headings, and keep the path"
Chunk 1    Travel policy 2026 > Hotels
           In India, the limit is 6,000 rupees per night. In Mumbai and Delhi, it is 9,000
           rupees. Managers may book one class higher.
Chunk 2    Travel policy 2026 > Flights
           Economy for all flights under 6 hours.
```
The question is: "What is the hotel limit in Delhi?" With the bad chunks, "Delhi" is cut in half, and chunk 2 does not say that it is about hotels. With the good ones, chunk 1 has everything.

| Size | Good | Bad |
|---|---|---|
| Small, 100 tokens | One clear topic, found precisely | The rest of the rule is missing |
| **Medium, 300 to 800 tokens** | Usually one complete thought | A good start for most texts. We begin with about 500 |
| Large, 2,000 tokens | Everything is there | Many topics in one embedding, and expensive prompts |

**Search small, read large.** This is called **parent-child**, and it usually wins. You can have both. Search with small chunks. When one is found, give the model the whole section around it. This costs only a stored link from each chunk to its section.

### Chunks that have lost their story
```text file="A chunk from a finance report, alone"
"Revenue grew by 3% compared with the previous quarter."
```
Which company? Which quarter? Nobody can know, and the search cannot either. The fix: before you calculate the embedding, a small model writes one sentence about where the chunk comes from.

```text file="The same chunk, with context"
"From the report of Tata Example Ltd for July to September 2026. The quarter before had 314 crore.
 Revenue grew by 3% compared with the previous quarter."
```
This is done once for each chunk. It costs one cheap model call, and the [prompt cache](#prompt-caching) makes it cheaper, because the document is the same for all its chunks.

### Difficult documents
| Document | Problem | What helps |
|---|---|---|
| Table | A row alone means nothing | Keep the header with each row, or turn each row into a sentence |
| Scanned PDF | It is only a picture | Read it with text recognition, and check the quality |
| Slides | Few words, a lot in pictures | Let a vision model describe each slide |
| Source code | Cut in the middle of a function | Cut at functions and classes |
| Chat history | One message means nothing | Keep a whole conversation together |

@live The interviewer pushes on chunking
I: What chunk size do you use?
Y: I start with about 500 tokens and cut at headings. Then I test 200, 400 and 800 with 200 real questions. I do not believe that one number is right for contracts and for chat messages.
I: Why do people let chunks overlap?
Y: So that a sentence at the border is complete in at least one of them. About 10% is common. If I cut at headings and paragraphs, I need it much less. Too much overlap fills the results with almost the same text.
I: You found the right chunk, but the answer is still wrong. How?
Y: The rule had an exception in the next section: "This does not apply to contractors." My chunk did not contain it. So I give the model the whole section, and links to related sections if the text names them.
N: The last question is about real documents. Exceptions often stand somewhere else, and many RAG systems fail exactly there.
@end

## Step 2: search in two ways {must}
**Keykeyword search** counts words. A text gets a high score if it has the words of the question, especially the rare ones. The usual method is called **BM25**. It knows three things:

- A rare word such as "TS-999" says much more than a common word such as "error".
- Ten times the same word is better than once, but not ten times better.
- A short text with the word is better than a long one with the same word.

| Question | Vector search | Keykeyword search |
|---|---|---|
| "Can I work from another country?" | Finds "Remote work abroad" | Finds nothing useful |
| "Error TS-999" | Finds pages about errors in general | Finds the exact page |
| "Leave policy for new parents" | Finds "Maternity and paternity leave" | Finds "Annual leave policy" |
| "Contract with Reliance, clause 14.2" | Finds many contracts | Finds the right one |

Each one is strong where the other is weak. So use both. This is **hybrid search**.

### How do you combine two lists?
The scores cannot be added. A vector score is between 0 and 1, and a BM25 score can be 27. So we use only the **position** in each list. Each text gets 1 / (60 + position) from each list, and the two are added. This is called **reciprocal rank fusion**.

```text file="Question: 'TS-999 when I export a report'"
             Vector list    Word list    1/(60+position), added          New position
Page A            1             8        0.01639 + 0.01471 = 0.03110          2
Page B            3             1        0.01587 + 0.01639 = 0.03227          1
Page C            2             -        0.01613 + 0       = 0.01613          4
Page D            -             2        0       + 0.01613 = 0.01613          4
Page E            9             5        0.01449 + 0.01538 = 0.02988          3
```
Page B wins, because both lists like it. Page A was first in one list, but only eighth in the other. The number 60 makes the difference between position 1 and 2 small, so that one list cannot decide alone.

### BM25, calculated once
Everybody names it, few can calculate it. The question is "TS-999 export". The collection has 1,000,000 chunks.

```text file="How much is each word worth? Rare words are worth more"
"TS-999"    stands in     40 chunks      weight ln(1,000,000 / 40)      = 10.1
"export"    stands in 25,000 chunks      weight ln(1,000,000 / 25,000)  =  3.7
```
```text file="Two chunks (simplified, with the usual settings)"
                       TS-999         export         length       Points
Chunk A                1 time         0 times        average      10.1 x 1.00            = 10.1
Chunk B                0 times        6 times        average       3.7 x 1.83            =  6.8
Chunk C                1 time         1 time         3 times longer    (10.1 + 3.7) x 0.55  =  7.6
```
Three things can be seen. One rare word beats six times a common one. Six times "export" is worth only 1.83 and not 6, because the curve becomes flat. And the long chunk C loses, although it has both words, because in a long text words appear by chance. (The factors come from the formula with k = 1.2 and b = 0.75: *n × 2.2 / (n + 1.2 × (0.25 + 0.75 × length / average))*.)

If your chunks have all the same length, the last effect disappears. If you mix short tickets with long manuals, it matters a lot.

## Step 3: read the best 50 carefully {must}
Vector search has a weakness: the question and the text are turned into numbers **separately**. The model that made the numbers for the text did not know the question.

A **reranker** is different. It reads the question and one chunk *together*, and answers only: how well does this chunk answer this question?

| | Embedding | Reranker |
|---|---|---|
| Reads | Question and text separately | Both together |
| Work for one question | Compare numbers with 67 million texts, some milliseconds | Read 50 chunks of 500 tokens, about 120 ms on a GPU |
| Understands "without", "except", "before 2025" | Badly | Much better |
| Can search in everything | Yes | No, far too slow |

So the first step is fast and rough, and it must not *lose* the right text. The second is slow and careful, and it must put it on *top*.

```text file="Question: 'Hotel limit in Delhi for managers', before and after reranking"
Before                                          After
1  Travel policy 2023 > Hotels (old)            1  Travel policy 2026 > Hotels
2  Office Delhi > Meeting rooms                 2  Travel policy 2026 > Approval for managers
3  Travel policy 2026 > Hotels                  3  Travel policy 2023 > Hotels (old)
...                                             ...
```

### Not everything is about words
Position 3 is an old policy. It fits the question perfectly, and it is wrong. So use what you know about the documents:

- **Date:** newer versions of the same document replace the old ones.
- **Source:** the official policy page counts more than a chat message.
- **Copies:** if five chunks say the same, keep one. The space is better used for something else.

The reranker has a second use. If even its *best* score is low, for example under 0.35, nothing fits. Then the assistant says "I could not find this" and saves the large model call. Choose this limit with your own test questions.

@live The interviewer pushes on the second step
I: You add 120 ms and a GPU for the reranker. Prove that it is worth it.
Y: I measure the share of questions where the right chunk is in the top 5, with and without it. If it goes from 70% to 85%, the assistant can answer 15 more questions of 100. If it goes from 84 to 85, I remove it.
I: Why not give the model all 50 chunks? Then you need no reranker.
Y: That is 25,000 tokens for each question and not 2,500. It is ten times more to read, and the model finds facts in the middle of a long text less well. Sometimes more text makes the answer worse.
I: And if the right chunk is not among the 50?
Y: Then no reranker can help. So I measure two numbers: is it in the top 50, and is it in the top 5? The first tells me about the search, the second about the reranker.
N: Two separate numbers for two steps. This is how you find out which part is broken.
@end

## Repair the question first {must}
People write short and unclear questions. Three repairs help:

```text file="Before and after"
Follow-up      "and for managers?"
          ->   "What is the hotel limit per night in Delhi for managers?"

Two in one     "Compare the leave rules in India and Germany"
          ->   "Leave rules India"  +  "Leave rules Germany"

Own words      "WFH from Bali ok?"
          ->   "Remote work from another country, rules and approval"
```
A small model does this in about 250 ms. Only do it when it is needed: a complete question can go directly to the search. And always search with the original words too, because a repair can also destroy something.

## How do you measure it? {must}
You need a list of real questions, and for each one the chunk that has the answer. 200 are enough to begin.

| Number | What it says | Our target |
|---|---|---|
| Right chunk in the top 50 (Recall@50) | The search does not lose it | 94% |
| Right chunk in the top 20 (Recall@20) | It is near enough to be useful | 90% |
| Right chunk in the top 5 | The reranker puts it on top | 85% |
| Order of the first 10 (nDCG@10) | The best ones stand first | 0.75 |
| Answer is correct | The whole system works | 80% |
| "I do not know" when nothing fits | It does not invent | 95% |

Where do the questions come from? Take real ones from the old search or from support. Do not let a model write them all, because a model uses the same words as the document. Then your test is too easy, and keyword search looks perfect.

### Three names that you will hear
Take one question. Four chunks in the whole collection belong to the answer. The search returns ten, and the right ones are in places 1, 3 and 6.

```text file="One result list, three numbers"
Place          1    2    3    4    5    6    7    8    9    10
Right?         yes  -    yes  -    -    yes  -    -    -    -

Recall@10   3 of 4 found                                        = 0.75     was it found at all?
MRR         1 / place of the first right one = 1 / 1            = 1.00     how far must I read?
nDCG@10     (1.00 + 0.50 + 0.36) / (1.00 + 0.63 + 0.50 + 0.43)  = 0.72     are the good ones on top?
```
In **nDCG**, a right chunk in place 1 counts 1.00, in place 3 only 0.50, in place 6 only 0.36. The sum is divided by the best possible order. So with the same recall, a better order gives a higher number. This is what a reranker improves.

Precision, MAP, graded relevance and the metrics for the *answer* (faithfulness, context recall) are calculated on [RAG metrics](#rag-metrics).

### Find the broken step
```text file="100 wrong answers, sorted by their cause (invented)"
18    the document is not in the index               -> fix the import
31    in the index, but not in the top 50            -> chunks, keyword search, better question
22    in the top 50, but not in the top 5            -> reranker
17    in the top 5, but the model used it wrongly    -> prompt, or a better model
12    the documents themselves are wrong or old      -> owners of the content
```
Many teams would now try a larger model. That can help with 17 of 100. This small table saves weeks of work.

## What goes wrong in production {must}
@story An invented incident: the policy of 2023
An employee asks for the hotel limit and gets 7,000 rupees. The real limit is 9,000 since January. The assistant even shows a link, and the link works. It goes to the old policy. Finance rejects the bill, and the employee is angry with the assistant.
@end

Both versions were in the index. The old one had more matching words, so it won. Nobody had told the search that one document replaces the other. The fix: each document has a "valid from" and "valid until". The import marks old versions, and the search leaves them out, except when somebody asks about the past.

| What you see | Likely cause | What you do |
|---|---|---|
| Good answers, but from old documents | Versions are not marked | Store validity, filter old versions |
| Codes are not found | Only vector search | Add keyword search |
| Five chunks with the same text | Copies in many folders | Remove copies at import |
| Half of a table in the answer | Cut in the middle | Special handling for tables |
| Worse after a change of chunk size | Tested with three examples | 200 questions before each change |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Chunks | 300 to 800 tokens, cut at headings, with the path | One complete thought | Contracts, code, chats: test again |
| Search | Vectors and words | Each finds what the other misses | Never only one for company texts |
| Merge | By position | Scores cannot be compared | You have enough data to train a better mix |
| Reranker | On the best 50 | Largest gain for little time | The gain is under 2 points |
| To the model | 5 chunks, with their sections | Less reading, better answers | Questions that need many documents |

@say
"I cut documents at their headings, about 500 tokens, and keep the title path with each chunk. I search with vectors and with words, merge the two lists by position, and let a reranker read the best 50. The model gets the best 5. I measure two numbers apart: is the right chunk in the top 50, and is it in the top 5. So I know which step to repair."
@end

### Research and sources
@refs
1. Anthropic, "Contextual Retrieval", 2024. The authors added a short, generated sentence of context to each chunk before indexing it. They measured how often the right chunk was missing from the top 20, on several collections such as code and scientific papers. With context for both vector and keyword search, failures fell by 49%, and with a reranker on top by 67%. What it means for you: the three methods add up, and the context is written only once. It is the report of a company that sells models, so repeat the test with your own texts. [Article](https://www.anthropic.com/engineering/contextual-retrieval)
2. Cormack, Clarke and Buettcher, "Reciprocal Rank Fusion", SIGIR 2009. The authors combined the result lists of many search systems with the simple formula above. It was better than each single system and better than more complicated methods of combining. What it means for you: start with this formula, because it needs no training and no tuning. [Paper](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The answers are wrong, so we need a better model."
First look where the right text was lost. If the model never saw it, a better model only gives a nicer wrong answer.
@end
@q "We add the vector score and the BM25 score."
They have different ranges, so one of them always decides alone. Use the positions.
@end
@q "More chunks in the prompt can only help."
They cost time and money, and unrelated text can confuse the model. Often 5 good chunks are better than 30.
@end
@q "We let the model write 1,000 test questions from our documents."
It uses the words of the document, so the test is much easier than real life. Take real questions, or at least let people write them without looking at the document.
@end

## Check yourself {extra}
@q Somebody asks: "How many contracts end in 2027?" Will this system answer it?
No. It finds five chunks, but the answer needs all contracts. This is a question for a database: read the end date from each contract at import, store it in a table, and count there. Good systems notice such questions and send them another way.
@end
@q The reranker is slow because the GPU is busy. What do you do at the peak?
Give it a time limit, for example 300 ms. If it is late, use the merged list without it. The answer is a little worse, but the user does not wait. Count how often this happens.
@end
@q Two documents say different things. What should the assistant do?
Not choose silently. It should prefer the newer and more official one, and say it openly: "The policy from January 2026 says 9,000 rupees. An older page says 7,000." And it should report the conflict to the owner.
@end
@q In the BM25 example, chunk C contains both words and loses against chunk A. Is this what you want?
Usually not for this question. Two ways to repair it: cut long texts, so that all chunks have a similar length, or make the length less important (b = 0.3 and not 0.75). This is also a reason why the reranker comes after it: it reads C and sees that it answers the question.
@end
