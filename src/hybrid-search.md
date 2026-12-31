group: Concepts: retrieval
title: Chunking, hybrid search and reranking
lead: How to cut documents into pieces, how to combine two kinds of search, and how a careful second step puts the right piece on top.
---
<!--use-->

**Used in cases [2](#case-rag), [10](#case-search), [15](#case-support), [20](#case-text2sql).** Also helpful for [13](#case-multimodal). Each of these cases has a short version of what you need, so this page is optional for them.

<!--/use-->

## The question behind this page
Your vector search works. But the assistant still gives wrong answers. You look at ten of them. In seven cases, the right text was in the company's documents, and the model never saw it. So the problem is not the model. How do you get the right piece in front of it?

@html
<div id="lvUI"></div>
@end

@flow From a question to the five best pieces. Click a box.
col: q|Question|make it complete|bx|A follow-up such as "and for managers?" is changed into a full question first.
col: v|Vector search|by meaning|b|Finds other words for the same thing. Returns the best 100. ;; w|Word search|by exact words|a|Finds codes, names and rare words. Returns the best 100.
col: m|Merge|one list|t|Both lists are combined by position, not by score. The best 50 stay.
col: r|Rerank|read carefully|r|A second model reads the question and each piece together, and sorts them again.
col: a|Best 5|to the model|t|Only these go into the prompt, with their titles and links.
edge: q>v, q>w, v>m, w>m, m>r, r>a
@end

## Step 1: cut documents into pieces {must}
A document can have 80 pages. One embedding cannot stand for all of it, and the model should not read all of it. So we cut it into **chunks**.

How large should a piece be? Look at one page of a travel policy:

```text file="The page"
## Hotels
In India, the limit is 6,000 rupees per night.
In Mumbai and Delhi, it is 9,000 rupees.
Managers may book one class higher.

## Flights
Economy for all flights under 6 hours.
```
```text file="Bad: cut after a fixed number of letters"
Piece 1    ## Hotels In India, the limit is 6,000 rupees per night. In Mumbai and De
Piece 2    lhi, it is 9,000 rupees. Managers may book one class higher. ## Flights Econ
```
```text file="Good: cut at the headings, and keep the path"
Piece 1    Travel policy 2026 > Hotels
           In India, the limit is 6,000 rupees per night. In Mumbai and Delhi, it is 9,000
           rupees. Managers may book one class higher.
Piece 2    Travel policy 2026 > Flights
           Economy for all flights under 6 hours.
```
The question is: "What is the hotel limit in Delhi?" With the bad pieces, "Delhi" is cut in half, and piece 2 does not say that it is about hotels. With the good ones, piece 1 has everything.

| Size | Good | Bad |
|---|---|---|
| Small, 100 tokens | One clear topic, found precisely | The rest of the rule is missing |
| **Medium, 300 to 500 tokens** | Usually one complete thought | A good start for most texts |
| Large, 2,000 tokens | Everything is there | Many topics in one embedding, and expensive prompts |

**Search small, read large.** You can have both. Search with small pieces. When one is found, give the model the whole section around it. This costs only a stored link from each piece to its section.

### Pieces that have lost their story
```text file="A piece from a finance report, alone"
"Revenue grew by 3% compared with the previous quarter."
```
Which company? Which quarter? Nobody can know, and the search cannot either. The fix: before you calculate the embedding, a small model writes one sentence about where the piece comes from.

```text file="The same piece, with context"
"From the report of Tata Example Ltd for July to September 2026. The quarter before had 314 crore.
 Revenue grew by 3% compared with the previous quarter."
```
This is done once for each piece. It costs one cheap model call, and the [prompt cache](#prompt-caching) makes it cheaper, because the document is the same for all its pieces.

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
Y: I start with 400 tokens and cut at headings. Then I test 200, 400 and 800 with 200 real questions. I do not believe that one number is right for contracts and for chat messages.
I: Why do people let pieces overlap?
Y: So that a sentence at the border is complete in at least one of them. About 10% is common. If I cut at headings and paragraphs, I need it much less. Too much overlap fills the results with almost the same text.
I: You found the right piece, but the answer is still wrong. How?
Y: The rule had an exception in the next section: "This does not apply to contractors." My piece did not contain it. So I give the model the whole section, and links to related sections if the text names them.
N: The last question is about real documents. Exceptions often stand somewhere else, and many RAG systems fail exactly there.
@end

## Step 2: search in two ways {must}
**Word search** counts words. A text gets a high score if it has the words of the question, especially the rare ones. The usual method is called **BM25**. It knows three things:

- A rare word such as "TS-999" says much more than a common word such as "error".
- Ten times the same word is better than once, but not ten times better.
- A short text with the word is better than a long one with the same word.

| Question | Vector search | Word search |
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

## Step 3: read the best 50 carefully {must}
Vector search has a weakness: the question and the text are turned into numbers **separately**. The model that made the numbers for the text did not know the question.

A **reranker** is different. It reads the question and one piece *together*, and answers only: how well does this piece answer this question?

| | Embedding | Reranker |
|---|---|---|
| Reads | Question and text separately | Both together |
| Work for one question | Compare numbers with 60 million texts, some milliseconds | Read 50 pieces of 400 tokens, about 80 ms on a GPU |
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
- **Copies:** if five pieces say the same, keep one. The space is better used for something else.

@live The interviewer pushes on the second step
I: You add 80 ms and a GPU for the reranker. Prove that it is worth it.
Y: I measure the share of questions where the right piece is in the top 5, with and without it. If it goes from 70% to 85%, the assistant can answer 15 more questions of 100. If it goes from 84 to 85, I remove it.
I: Why not give the model all 50 pieces? Then you need no reranker.
Y: That is 20,000 tokens for each question and not 2,000. It is ten times more to read, and the model finds facts in the middle of a long text less well. Sometimes more text makes the answer worse.
I: And if the right piece is not among the 50?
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
You need a list of real questions, and for each one the piece that has the answer. 200 are enough to begin.

| Number | What it says | Our target |
|---|---|---|
| Right piece in the top 50 | The search does not lose it | 95% |
| Right piece in the top 5 | The reranker puts it on top | 85% |
| Answer is correct | The whole system works | 80% |
| "I do not know" when nothing fits | It does not invent | 95% |

Where do the questions come from? Take real ones from the old search or from support. Do not let a model write them all, because a model uses the same words as the document. Then your test is too easy, and word search looks perfect.

### Find the broken step
```text file="100 wrong answers, sorted by their cause (invented)"
18    the document is not in the index               -> fix the import
31    in the index, but not in the top 50            -> chunks, word search, better question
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
| Codes are not found | Only vector search | Add word search |
| Five pieces with the same text | Copies in many folders | Remove copies at import |
| Half of a table in the answer | Cut in the middle | Special handling for tables |
| Worse after a change of chunk size | Tested with three examples | 200 questions before each change |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Pieces | 400 tokens, cut at headings, with the path | One complete thought | Contracts, code, chats: test again |
| Search | Vectors and words | Each finds what the other misses | Never only one for company texts |
| Merge | By position | Scores cannot be compared | You have enough data to train a better mix |
| Reranker | On the best 50 | Largest gain for little time | The gain is under 2 points |
| To the model | 5 pieces, with their sections | Less reading, better answers | Questions that need many documents |

@say
"I cut documents at their headings, about 400 tokens, and keep the title path with each piece. I search with vectors and with words, merge the two lists by position, and let a reranker read the best 50. The model gets the best 5. I measure two numbers apart: is the right piece in the top 50, and is it in the top 5. So I know which step to repair."
@end

### Research and sources
@refs
1. Anthropic, "Contextual Retrieval", 2024. The authors added a short, generated sentence of context to each piece before indexing it. They measured how often the right piece was missing from the top 20, on several collections such as code and scientific papers. With context for both vector and word search, failures fell by 49%, and with a reranker on top by 67%. What it means for you: the three methods add up, and the context is written only once. It is the report of a company that sells models, so repeat the test with your own texts. [Article](https://www.anthropic.com/engineering/contextual-retrieval)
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
@q "More pieces in the prompt can only help."
They cost time and money, and unrelated text can confuse the model. Often 5 good pieces are better than 30.
@end
@q "We let the model write 1,000 test questions from our documents."
It uses the words of the document, so the test is much easier than real life. Take real questions, or at least let people write them without looking at the document.
@end

## Check yourself {extra}
@q Somebody asks: "How many contracts end in 2027?" Will this system answer it?
No. It finds five pieces, but the answer needs all contracts. This is a question for a database: read the end date from each contract at import, store it in a table, and count there. Good systems notice such questions and send them another way.
@end
@q The reranker is slow because the GPU is busy. What do you do at the peak?
Give it a time limit, for example 150 ms. If it is late, use the merged list without it. The answer is a little worse, but the user does not wait. Count how often this happens.
@end
@q Two documents say different things. What should the assistant do?
Not choose silently. It should prefer the newer and more official one, and say it openly: "The policy from January 2026 says 9,000 rupees. An older page says 7,000." And it should report the conflict to the owner.
@end
