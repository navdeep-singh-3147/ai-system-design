group: Concepts: quality
title: RAG metrics
lead: Context recall, context precision, faithfulness, answer relevance and the others. What each one measures, which ones need a right answer to compare with, how to calculate them by hand, and which part to repair when one of them falls.
---
## The question behind this page
Your assistant answers from documents, and an answer is wrong. "The quality is 81%" does not help you. Was the right text not found? Was it found and drowned in bad ones? Did the model add something? Or was the document itself old? Each of these has its own number. Interviewers ask: "Which metrics do you use for RAG, and what do you do if faithfulness is high and users are still unhappy?"

How to build a test set, and how to know if a difference is real, is on [Evaluation](#evaluation). For agents, see [Agent metrics](#agent-metrics).

@html
<div id="lvUI"></div>
@end

## The map: four things, and the lines between them {must}
Every RAG metric compares two of four things: the **question**, the **context** (the chunks that were found), the **answer**, and the **reference** (the right answer, written by a person).

@flow What is compared with what? Click a box.
col: q|Question|from the user|bx|The only thing that you always have.|Everything is judged by whether it helps this question.
col: c|Context|chunks that were found|b|Context against the question: is it about the topic? Context against the reference: is everything there that the right answer needs?|Judges the SEARCH.|Look only at the answer.|You repair the model although the search is broken.
col: a|Answer|from the model|a|Answer against the context: is each claim supported? Answer against the question: does it answer what was asked?|Judges the MODEL.|One number for everything.|You do not know what to repair.
col: r|Reference|right answer, by a person|t|Answer against the reference: is it really right? Only this comparison finds a document that is itself wrong.|Judges the RESULT.|Leave it out, because it is work.|Faithful and wrong answers look perfect.
edge: q>c:search, c>a:model, a>r:compare
@end

| | Metric | Compares | Needs a reference? | Judges |
|---|---|---|---|---|
| Search | **Context recall** | Reference ↔ context | **Yes** | Is everything there that the right answer needs? |
| | **Context precision** | Context ↔ reference or question | Both forms exist | Are the useful chunks at the top? |
| | **Context relevance** | Context ↔ question | No | How much of it is about the topic? |
| Model | **Faithfulness** (groundedness) | Answer ↔ context | No | Is each claim supported? |
| | **Answer relevance** | Answer ↔ question | No | Does it answer what was asked? |
| | **Citation precision and recall** | Sources ↔ claims | No | Do the sources say it? Has each claim one? |
| | **Noise sensitivity** | Answer ↔ reference and context | **Yes** | Do bad chunks lead it astray? |
| Result | **Answer correctness** | Answer ↔ reference | **Yes** | Is it right? |
| | **Abstention** | Answer ↔ "has an answer?" | **Yes** | Does it say no at the right moment? |

### With and without a reference
This difference decides *where* you can use a metric.

| | With reference | Without reference (reference-free) |
|---|---|---|
| Needs | A right answer or the right chunks, checked by a person | Only question, context and answer |
| Price | 10 to 20 minutes of an expert for each case | A model call |
| Where | Before a release, on the golden set | **In production,** on real questions that nobody has answered before |
| Finds | Wrong documents, missing facts | Invented claims, off-topic answers, bad chunks |
| Blind for | Questions that are not in your set | **An answer that is faithful to a wrong document** |

The three numbers without a reference are often called the **RAG triad**: context relevance, groundedness, answer relevance. If all three are high, the answer is about the question, and it stands in the sources. It is *not* proven that it is true.

## One question, all metrics by hand {must}
Lena asks: "How long is parental leave in Germany, and when must I tell my employer?" This is what the system did. The example is invented.

```text file="The reference, divided into claims (by an expert)"
R1   up to 36 months for each child
R2   tell the employer in writing, 7 weeks before
R3   working part-time during the leave is possible
```
```text file="The five chunks that were found, in this order"
1   Policy v4, German addendum     "up to 36 months for each child"                 useful (R1)
2   Office Berlin                  "how to book a meeting room"                     useless
3   HR FAQ, Elternzeit             "written notice, 7 weeks before"                 useful (R2)
4   Policy v3, REPLACED            "notice: 8 weeks before"                         old, wrong
5   Policy France                  "parental leave in France"                       useless
```
```text file="The answer, divided into claims (by a small model)"
A1   "You can take up to 36 months for each child [1]."
A2   "Tell your employer 8 weeks before [4]."
A3   "The time also counts for your pension."
```

### The search
**Context recall: is everything there?** Take each claim of the reference and look for it in the chunks. R1 is in chunk 1, R2 in chunk 3, R3 nowhere.

> context recall = supported claims of the reference / all claims of the reference = 2 / 3 = **0.67**

So even a perfect model could not have mentioned part-time work. This is the ceiling for everything after it.

**Context precision: are the good ones on top?** For each *useful* chunk, look how many of the chunks up to there are useful, and take the average:

> chunk 1: 1 of 1 = 1.00. Chunk 3: 2 of 3 = 0.67. Average = **0.83**

If the same two chunks stood at places 4 and 5, it would be (1/4 + 2/5) / 2 = 0.33. The same chunks, another order. So this metric judges the *reranker*.

**Context relevance:** 2 of 5 chunks are about the question in a useful way = **0.40**. It needs no reference, so it can run in production. A low value means that you pay for noise.

### The model
**Faithfulness: does each claim stand in the context?** A1 yes (chunk 1). A2 **yes** (chunk 4 says 8 weeks). A3 no.

> faithfulness = supported claims / all claims of the answer = 2 / 3 = **0.67**

Look at A2. It is *wrong*, and it counts as faithful, because an old document says it. Faithfulness judges the honesty of the model and not the truth.

**Answer relevance:** the answer is about length and notice, exactly what was asked: high, about **0.9**. A common way to measure it: a model writes three questions that this answer would fit to, and their embeddings are compared with the real question. A side topic (A3, the pension) and evasive answers ("it depends on many things") pull the value down. It says nothing about truth.

**Citation precision:** 2 sources are given, and both really say it = **1.00**. **Citation recall:** 2 of 3 claims have a source = **0.67**.

### The result
**Answer correctness.** Compare the claims of the answer with those of the reference:

```text file="Right, wrong, missing"
Right      (in both)                      A1 = R1                              1
Wrong      (in the answer, not right)     A2, A3                               2
Missing    (in the reference, not said)   R2, R3                               2

precision = 1 / (1 + 2) = 0.33     recall = 1 / (1 + 2) = 0.33     F1 = 0.33
```
**Noise sensitivity:** 1 of 3 claims (A2) is wrong *because* of a bad chunk = **0.33**. Here low is good. It shows that the old policy did real damage.

### Read the whole picture
```text file="One answer, nine numbers"
Context recall      0.67     part-time was not found                 -> search, chunks
Context precision   0.83     fine
Context relevance   0.40     three of five chunks are ballast        -> stop earlier, better reranker
Faithfulness        0.67     A3 was invented                         -> check of the claims
Answer relevance    0.90     fine
Citations           1.00 / 0.67     A3 has no source                 -> refuse claims without a source
Noise sensitivity   0.33     the OLD policy won                      -> hide replaced versions
Correctness (F1)    0.33     the user got a wrong date               <- what Lena feels
```
With "correctness 0.33" alone, you would try a larger model. The other numbers show three different repairs, and none of them is a larger model.

@live The interviewer starts with the classic question
I: Faithfulness is 0.97, and users say that the answers are wrong. How can that be?
Y: Faithfulness only compares the answer with the chunks. So the chunks are wrong or incomplete. I look at context recall: if it is low, the right text is not found, and the model honestly answers from the wrong one. If it is high, the documents themselves are old, or they disagree.
I: How do you find out which one?
Y: With the reference. I take 50 of these cases, and an expert writes the right answer with its document. Is the document in the index? Was it found? Was an older version found too? After an hour I have a table.
I: And the opposite: correctness 0.9, but faithfulness only 0.6?
Y: Then the model answers from its own knowledge. It is right by luck, for well-known facts. For our internal rules, it will invent. I would treat this as a serious problem, although the users are happy today.
N: The two numbers disagree in both directions, and each direction has its own meaning. This is the most frequent RAG question of all.
@end

## Metrics for the search alone {must}
If you know the right chunks for each question, you need no model as a judge. These metrics are exact, free and take seconds. So use them first.

The search returned ten chunks. Four chunks in the whole collection belong to the answer, and they were found at places 1, 3 and 6.

| Metric | Question | Calculation | Value |
|---|---|---|---|
| **Hit rate@5** | Is at least one right chunk in the first 5? | yes | 1 |
| **Precision@5** | How many of the first 5 are right? | 2 / 5 | 0.40 |
| **Recall@5** | How many of all right ones are in the first 5? | 2 / 4 | 0.50 |
| **Recall@10** | The same for 10 | 3 / 4 | 0.75 |
| **MRR** | Where is the first right one? | 1 / 1 | 1.00 |
| **MAP** | Are all of them near the top? | (1/1 + 2/3 + 3/6) / 4 | 0.54 |
| **nDCG@10** | The same, with a softer curve, also with grades | see below | 0.72 |

```python run file="search_metrics.py"
from math import log2

def search_metrics(found, right, k):
    hits = [1 if c in right else 0 for c in found[:k]]
    first = next((i for i, h in enumerate(hits, 1) if h), None)
    ap = sum(sum(hits[:i]) / i for i, h in enumerate(hits, 1) if h) / len(right)
    dcg = sum(h / log2(i + 1) for i, h in enumerate(hits, 1))
    best = sum(1 / log2(i + 1) for i in range(1, min(len(right), k) + 1))
    return {"hit": int(any(hits)), "precision": sum(hits) / k, "recall": sum(hits) / len(right),
            "mrr": 1 / first if first else 0, "map": round(ap, 2), "ndcg": round(dcg / best, 2)}

found = ["a", "x", "b", "y", "z", "c", "u", "v", "w", "t"]      # what the search returned
right = {"a", "b", "c", "d"}                                    # "d" was never found
print(5, search_metrics(found, right, 5))
print(10, search_metrics(found, right, 10))
```

**Which one do you use when?**

| Situation | Metric | Because |
|---|---|---|
| First search, before the reranker | **Recall@50** | It may bring ballast, but it must not lose anything |
| After the reranker | **nDCG@10**, or context precision | Now the order counts |
| One right document for each question (FAQ) | **MRR** or hit rate | There is only one to find |
| Answers from several places | **Recall@k**, strict: *all* needed chunks | Two of three are not enough |

**With grades.** In real life, a chunk is not only right or wrong. An expert gives 3 (answers it), 2 (helps), 1 (a little) or 0. nDCG can use this: a chunk with 3 in place 5 hurts more than a chunk with 1. For the example with the grades 3, 2 and 1 at the same places, and a missing one with 2, the value is 0.77.

**Where do the right chunks come from?** From people for 200 questions. For more: take a chunk, let a model write a question for it, and this chunk is the right one. Careful: other chunks may answer it too, and then a good search is punished. So let people look at the "wrong" results at the top. 10 to 20% of them are often right, and must be added.

## When must it say "I do not know"? {must}
A RAG system needs a metric for silence. Take 1,000 questions, of which 150 have no answer in the documents:

```text file="Did it say no at the right moment? (invented)"
                              It answered        It said "I could not find this"
Has an answer (850)               828                       22        too careful
Has no answer (150)                12                      138        right

When it says no, is it right?          138 / 160 = 86%        precision of the "no"
How many of the needed "no" did it say? 138 / 150 = 92%        recall of the "no"
F1                                                 89%
```
The 12 are the dangerous ones: invented answers. The 22 are annoying. How much each one costs depends on the topic, see [Hallucination](#hallucination).

Two more numbers belong together: **coverage** (how many questions get an answer at all) and **selective accuracy** (how many of the *given* answers are right). A system that answers only the ten easiest questions has 100% selective accuracy, and it helps nobody. Always report both.

## Which part do I repair? {must}
| Recall of the context | Faithfulness | Correctness | What happened | What you do |
|---|---|---|---|---|
| High | High | High | Good | Look at time and price |
| **Low** | High | Low | Honest answer from the wrong text | Search: chunks, keyword search, question repair |
| High | **Low** | Low | The right text was there, and the model added or mixed something | Prompt, fewer chunks, check of the claims, better model |
| High | High | **Low** | The *documents* are wrong, old, or disagree | Owners, versions, dates |
| Low | Low | **High** | The model knows it from its training | Dangerous. Test questions that only your documents can answer |
| Low | High, and it says "not found" | - | It works as it should | Is the document missing in the company? |

Go from left to right. If context recall is 0.6, every hour on the prompt is wasted: the model cannot use what it never got.

## How is it really calculated? {must}
Most of these metrics need a model as a judge. Know what happens inside, because the interviewer will ask how far you trust the number.

@steps
1. **Divide the answer into claims.** "Refunds take 5 to 7 days after we receive the parcel" has two: the time, and when it begins. A small model does this.
2. **Ask for each claim:** "Can this be concluded from these chunks? yes / no / contradicted." Give all chunks and one claim.
3. **Count.** Supported / all.
4. **Average over the test set,** and also look at the share of answers with *at least one* unsupported claim. A user feels this second number.
@end

```text file="Why the average alone is too friendly (example)"
100 answers with 8 claims each. 95% of the claims are supported.
If the 40 bad claims are spread over 34 answers, 34% of the users get at least one invented claim
```
### Four things that make these numbers unreliable
| Problem | Example | What you do |
|---|---|---|
| The judge changes its mind | The same answer: 0.80, then 0.90 | Fix the model and version, temperature 0, run three times for small sets |
| Few claims, large steps | An answer with 2 claims can only be 0, 0.5 or 1 | Look at the set and never at a single answer |
| Empty is perfect | "I cannot help" has no claims. Faithfulness 1.0? | Count "no answer" separately, before the average |
| The tools differ | The same name, another formula | Compare numbers only within one tool and one version |

And before you believe the judge: 200 claims, judged by two people. How many unsupported ones does it find? See [Evaluation](#evaluation).

```text file="What does it cost? 500 test cases, a small model as the judge"
Divide into claims              500 calls
Check 6 claims each           3,000 calls  x 3,500 tokens (the chunks)       <- nearly everything
Relevance, correctness        1,000 calls
Together about 13 million tokens = some dollars. Cheap enough for each release, too much for each commit
Trick: check all 6 claims in ONE call: 500 calls and not 3,000. Test if the judge stays as good
```

@live The interviewer pushes on production
I: In production you have no references. What do you measure?
Y: The triad on a sample of 2 to 5%: context relevance, faithfulness, answer relevance. Free signals for all: best reranker score, share of "I could not find this", share of claims with a source, and if people ask again within two minutes.
I: Faithfulness falls from 0.96 to 0.90 on Tuesday. What do you do?
Y: First, is it real? With 300 judged answers of 6 claims each, 6 points are not chance. Then by source: is it one group of documents? Then the other two numbers. If context relevance fell too, the search changed, and the model fills the gaps. If only faithfulness fell, I look at prompt and model.
I: And how do you find mistakes that these three cannot see?
Y: The faithful but wrong ones? With the golden set each night, and with people: 50 answers a week for an expert. Plus one trick: I compare the date of the used document with the newest version. That needs no judge and finds the old-policy problem at once.
N: Without a reference in production, with a reference each night, people for the rest, and a simple rule for a known hole. That is a complete system.
@end

## What goes wrong in production {must}
@story An invented incident: 0.98 and a lawsuit
An insurance assistant shows faithfulness 0.98 on the dashboard for months. Then a customer sues. He was told that water damage is covered for 30 days. The rule had been 14 days since spring. The answer was perfectly faithful, to the old brochure. Nobody measured correctness, because "the experts have no time for references".
@end

They now have 150 references for the questions about money and deadlines only. That took two experts four days. The number "correctness" was 0.83 on the first day, and all 17 points came from old documents.

| What you see | Likely cause | What you do |
|---|---|---|
| All metrics rise, users are not happier | The test questions are too easy, or written by a model | Real questions |
| Context precision falls after you raised k | More chunks, more ballast | That is normal. Look at recall and correctness together |
| Faithfulness rises, correctness falls | It became more careful and leaves things out | Look at the *recall* of the correctness |
| Answer relevance is low for right answers | Short answers: "Yes, 7 days" | Known weakness. Use a judge with a clear question |
| Numbers jump between two runs | Judge without a fixed version | Fix it, repeat |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| First metric | Recall@50 with known chunks | Exact, free, and it is the ceiling | - |
| Core set before a release | Context recall, faithfulness, correctness, abstention | Search, model, result, silence | Many sources: citations too |
| In production | Triad on 2 to 5%, plus free signals | No reference exists | - |
| References | 150 to 300, first for money, law and health | Only they find wrong documents | The rules change |
| Targets | Recall@20 0.90, faithfulness 0.95, citation precision 0.90, "no" F1 0.85 | A start for a company assistant | The price of a mistake |

@say
"I separate search, model and result. For the search: context recall tells me if everything needed was found, and context precision or nDCG if it is on top. For the model: faithfulness, is each claim supported by the chunks, and answer relevance. For the result: correctness against a reference, and if it says 'I do not know' at the right moment. The triad needs no reference, so I use it in production. Its blind spot is an answer that is faithful to a wrong document, and only references find that. If a number falls, I start with the search, because the model cannot use what it never got."
@end

### Research and sources
@refs
1. Es et al., "Ragas: Automated Evaluation of Retrieval Augmented Generation", 2023. The authors proposed to measure faithfulness, answer relevance and context relevance without a reference: an answer is divided into statements, and a model checks each one against the context. They compared with people's choices on questions about Wikipedia pages. Faithfulness fitted best, context relevance was the hardest. What it means for you: trust the three numbers to a different degree. [Paper](https://arxiv.org/abs/2309.15217)
2. Ragas documentation, list of metrics. It has context precision and recall, noise sensitivity, faithfulness and response relevancy, and separate groups for agents, SQL and text comparison. What it means for you: the names on this page are the ones that people use, but read the formula of your version. [List](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
3. Järvelin and Kekäläinen, "Cumulated gain-based evaluation of IR techniques", 2002. The origin of nDCG: useful documents count, and they count less the further down they stand. What it means for you: search has been measured for decades. You do not need to invent anything for this part. [Paper](https://dl.acm.org/doi/10.1145/582415.582418)
@end

## Spot the mistake {must}
@q "Faithfulness is 0.98, so our answers are right."
They are supported by *your documents*. If a document is old, the answer is faithful and wrong. Only a reference shows this.
@end
@q "We raised k from 5 to 20, and context recall rose from 0.7 to 0.9. Great."
Perhaps. Context precision fell, the prompt is four times longer, and the model may be distracted. Look at correctness and price before you are happy.
@end
@q "Our answer relevance is 0.93, so users get what they need."
It only says that the answer is *about* the question. "Parental leave in Germany is 12 months" would be very relevant, and wrong.
@end
@q "Average faithfulness is 0.95. So 95% of the answers are fine."
0.95 of the *claims*. With eight claims for each answer, a third of the answers can contain an invented one.
@end

## Check yourself {extra}
@q The reference has 5 claims. 4 are in the chunks. The answer has 4 claims: 3 are supported by the chunks and right, 1 is in no chunk and wrong. Calculate context recall, faithfulness and correctness.
Context recall 4 / 5 = 0.80. Faithfulness 3 / 4 = 0.75. Correctness: right 3, wrong 1, missing 2. Precision 0.75, recall 0.60, F1 = 0.67.
@end
@q Useful chunks stand at places 2 and 3 of 5. What is the context precision?
Place 2: 1 of 2 = 0.50. Place 3: 2 of 3 = 0.67. Average 0.58. If they stood at 1 and 2, it would be 1.00.
@end
@q You have no references and one week. What do you do?
Day 1: known chunks for 100 real questions, so that you have recall and nDCG. Day 2: the triad on 300 answers from the log. Days 3 to 5: references only for the 60 questions where a mistake is expensive. That covers all three parts.
@end
