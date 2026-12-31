group: Concepts: retrieval
title: Embeddings and vector search
lead: How a computer finds a text that means the same but uses other words, and how it does this in 67 million texts in a few milliseconds.
---
## The question behind this page
An employee asks: "Can I work from another country?" The right page has the title "Remote work abroad policy". The two texts share almost no words. A normal keyword search finds nothing useful. How can we find texts by their *meaning*? And how can we do it for a whole company, for thousands of people?

@html
<div id="lvUI"></div>
@end

## What an embedding is {must}
An **embedding** is a list of numbers that stands for the meaning of a text. A small model reads the text and returns, for example, 1,024 numbers. Texts with a similar meaning get similar numbers.

```text file="Three texts, shown with only 4 of the 1,024 numbers"
"Can I work from another country?"      [ 0.71, 0.10, -0.32, 0.55 ]
"Remote work abroad policy"             [ 0.68, 0.14, -0.29, 0.60 ]      very close
"How to book a meeting room"            [-0.20, 0.81,  0.15, 0.02 ]      far away
```
To compare two texts, you multiply the numbers in pairs and add the results. This gives one score. A higher score means a more similar meaning.

```text file="The score of the first text with the other two"
with "Remote work abroad policy"     0.71x0.68 + 0.10x0.14 + 0.32x0.29 + 0.55x0.60  =  0.92
with "How to book a meeting room"   -0.71x0.20 + 0.10x0.81 - 0.32x0.15 + 0.55x0.02  = -0.10
```

### How does the model learn this?
@steps
1. It gets millions of pairs that belong together, such as a question and its answer.
2. For each question it sees the right answer and many wrong ones.
3. It is changed a little, so that the right pair gets closer and the wrong pairs move apart.
4. After many rounds, "similar meaning" has become "close numbers".
@end

This explains what it can do and what it cannot do:

| Works well | Works badly | Why |
|---|---|---|
| Other words for the same thing | Exact codes, such as "TS-999" | A code has no meaning that the model has learned |
| Questions and their answers | Names of your own products | The model has never seen them |
| Different languages, with the right model | "Not", "without", "except" | "With sugar" and "without sugar" are often very close |
| Short texts about one topic | Long texts about ten topics | One list of numbers cannot stand for ten topics |

@live The interviewer checks the basics
I: Why not use the chat model itself to find the right page?
Y: It would have to read all 10 million documents for each question. An embedding is calculated once for each text. At question time I only compare numbers, and that takes milliseconds.
I: Two texts have a score of 0.8. Is that good?
Y: I cannot say from the number. Each embedding model has its own range. With some models, unrelated texts already have 0.7. So I do not use a fixed limit such as "above 0.8". I look at the order, and I let a second step decide what is really relevant.
I: What happens when a better embedding model comes out?
Y: The numbers of two models cannot be compared, so I must calculate all texts again. For 67 million chunks that is about 7.9 days on one GPU, or 19 hours on ten. I build the new index beside the old one, test it, and then switch.
N: Three short answers that show real use: it is cheap at question time, the score has no fixed meaning, and changing the model is a project.
@end

## Searching 67 million texts {must}
Comparing the question with every text gives the perfect result. It is called **exact search**. For 67 million texts it is slow and expensive, because all numbers must be read each time:

```text file="How much must be read for one question?"
67 million texts x 1,024 numbers x 4 bytes  =  274 GB
At 100 GB per second from memory            =  2.7 seconds for one question, on a whole server
```
So we accept a small mistake to be much faster. This is called **approximate search**: it finds *almost* all of the nearest texts. There are two main ideas.

### Idea 1: sort the texts into groups
@steps
1. Before any question arrives, sort the texts into groups with similar numbers. Each group has a centre.
2. For a question, compare it only with the centres.
3. Open the few closest groups and compare with the texts inside.
@end

I tested this with 200,000 generated texts in 447 groups. This table is the heart of the topic:

| Groups opened | Data read | Of the true top 10, found |
|---|---|---|
| 1 | 0.2% | 77% |
| 4 | 0.9% | 91% |
| 16 | 3.6% | 96% |
| 64 | 14% | 99% |
| All 447 | 100% | 100% |

Reading 4% of the data finds 96% of the right texts. The last 4% cost 28 times more. So "how exact?" is a setting that you choose, and it has a price. The share that is found is called **recall**.

### Idea 2: a network of neighbors
The second idea is used most often. Each text is a point, and it gets links to about 16 to 32 similar texts. This is called a **graph index**, and the best known one is **HNSW**.

@flow How a graph search finds the nearest text. Click a box.
col: a|Start point|far away|bx|The search always begins at the same few points. A small upper level has long links, so that it can cross the whole collection in a few jumps.
col: b|Look at links|16 to 32 texts|b|Compare the question with all neighbors of the current point.
col: c|Jump closer|to the best one|a|Go to the neighbor that is closest to the question. Keep a list of the best candidates that were seen.
col: d|No better one|stop|t|If no neighbor is closer, the search ends. The best texts in the list are the result.
edge: a>b, b>c, c>d, c>b_:repeat
@end

It is like asking for the way: from each place you go to the neighbor that is nearest to your goal. For 67 million texts, only some thousand comparisons are needed, a few milliseconds.

| | Groups (IVF) | Network (HNSW) |
|---|---|---|
| Speed at the same recall | Good | Better |
| Extra memory | Almost none | About 140 bytes for each text, 9 GB for 67 million |
| Adding texts | Easy | Easy, but slower |
| Deleting texts | Easy | Harder, because links point to the deleted text |
| Best for | Very large collections, on disk or GPU | Most services up to some hundred million texts |

@live The interviewer pushes on approximate search
I: You find 96% of the top 10. So 4% of the answers are wrong?
Y: No. The missing text is often number 9 or 10, and the first ones are found almost always. And I do not take only 10. I take 50 and let a second step choose. Then a missing number 47 changes nothing.
I: How do you know your recall in production?
Y: I take 1,000 real questions each night and run the exact search for them, slowly, in the background. Then I compare. If recall falls below 95%, there is an alarm.
I: Why should it fall? The program does not change.
Y: The data changes. New texts about new topics make some groups very large, and deleted texts leave holes in the network. After some months, a rebuild helps.
N: "Approximate" sounds dangerous. The candidate showed when it matters, how to measure it, and why it gets worse over time.
@end

### Measured: the dial of a graph index
HNSW has one setting that you use every day: how many candidates it keeps while it walks (`ef_search`). I built an index with 100,000 texts and compared it with the exact result:

```text file="100,000 texts, 64 numbers each, one processor core (measured)"
Candidates (ef)      Of the true top 10, found      Time for one question
   10                         84%                        0.02 ms
   20                         95%                        0.02 ms
   50                         99.7%                      0.04 ms
  100                        100%                        0.06 ms
  400                        100%                        0.30 ms
Exact search                 100%                        0.88 ms
```
So there is a point (here near 50) from which more work brings nothing. It is different for each collection. Find it with your own questions: raise the value until recall stops growing, then take one step more.

Two other settings are fixed when the index is *built*: the number of links for each text (`M`, 16 to 32) and the care while building (`ef_construction`, 200 to 400). More links give better recall and need more memory. They can only be changed by a new build.

### Measured: the filter problem
Now the part that most people do not know. Users may see only some of the texts. I tested three ways, with the same graph:

```text file="How many of the right texts are found? (measured, ef = 100)"
The user may see      Filter AFTER the search      Filter INSIDE the graph      Exact search in the allowed texts
20%                          100%                         100%                       100%    0.18 ms
 2%                           20%                          71%                       100%    0.02 ms
 0.5%                          5%                          27%                       100%    0.005 ms
 0.1%                          1%                           7%                       100%    0.002 ms
```
Filtering *after* the search is bad, and everybody knows it. But the third column is the surprise: a filter *inside* a simple graph search also loses a lot when the user may see little. The walk goes through a landscape where 98 of 100 places are forbidden. With 100 candidates, it meets only a few allowed ones and stops.

The last column shows the way out. If only 2% are allowed, comparing with *all* of them is faster than the graph, and it is perfect. So a good engine looks at the size of the allowed set first:

@steps
1. **Large set (over about 10 to 20%):** walk through the graph, with the filter inside.
2. **Small set:** exact search in the allowed texts only.
3. **Between:** the graph with many more candidates, or a special graph for filters.
@end

Ask your database for this point, and test it with a user who may see very little. In the average over all users, the problem is invisible.

## How much memory do you need? {must}
Each number can be stored with fewer bits, as in [Smaller and faster models](#smaller-faster).

| Stored as | For one text | For 67 million | What you lose |
|---|---|---|---|
| 32-bit numbers | 4,096 bytes | 274 GB | Nothing |
| 8-bit numbers | 1,024 bytes | 69 GB | Very little |
| 1 bit for each number | 128 bytes | 9 GB | A lot, so you must check again |

The trick is to use two steps:

@steps
1. Search with the small version in memory, and take 200 candidates.
2. Load the exact numbers of only these 200 from the disk.
3. Sort them again, and keep the best 50.
@end

```text file="Our service: 67 million texts"
8-bit numbers in memory      69 GB
Links of the network         9 GB
Texts and exact numbers      on disk
One server with 128 GB       is enough. Two more copies for failures and speed.
```
So for most companies, vector search is **not** a big data problem. Three normal servers are enough. The hard parts are in the next two pages: finding the right text, and showing only what the user may see.

@alt
- **An extension of the database you already have**, such as pgvector for PostgreSQL. One system less to run, and permissions are in the same place. Good up to about 5 million texts.
- **A special vector database.** Better filters and easier growth to several servers, but one more system and one more copy of the data.
- **A normal search engine with vectors**, such as OpenSearch. Keykeyword search and vector search in one place. Often the best choice for company documents, because you need both.
- **Everything on disk.** Much cheaper for a billion texts, and a little slower. See DiskANN below.
@end

### Measured: fewer bits
```text file="The same 100,000 texts, true top 10 found (measured)"
8 bits for each number                                        97%
1 bit for each number, take the best 10                       18%
1 bit, take the best 100, then sort them with exact numbers   69%
1 bit, take the best 400, then sort them                      95%
```
With 8 bits, almost nothing is lost, for a quarter of the memory. With 1 bit alone, the result is useless, and with a second look at 400 candidates it is good again. (My vectors have only 64 numbers. With 1,024, one bit works better, because there are more bits to compare.) The lesson: **rough search + exact second look** beats a single middle way.

## When one server is not enough {extra}
At one billion texts, even 8-bit numbers need 1 TB. Then the texts are split over several servers, called **shards**.

```text file="One question, 8 shards"
The question goes to all 8 shards at the same time
Each shard returns its own best 50
One place collects 400 results and keeps the best 50
The answer is as slow as the slowest shard
```
Because of the last line, each shard needs copies. If one copy is slow, ask the second one, as in [Latency and cost](#latency-cost).

**How should you split?** At random is a good start: every shard has the same work. Splitting by department looks clever, because then you ask fewer shards. But one department has 60% of the documents, and its shard is always overloaded.

## What goes wrong in production {must}
@story An invented incident: search became worse, and nobody changed it
The model team updates the embedding model to a new version. New documents get numbers from the new model. The 67 million old ones keep their old numbers. No error appears. But questions about new pages find old and unrelated ones. It takes three weeks until somebody notices, because the answers still look like answers.
@end

The numbers of two models live in different worlds. Comparing them gives a score, but the score means nothing. Three rules prevent this:

- Store the name and version of the model **with every vector**.
- The search refuses to compare different versions.
- A new model always gets a new, separate index.

| What you see | Likely cause | What you do |
|---|---|---|
| Codes and names are not found | Embeddings do not know them | Add keyword search, see [Chunking, hybrid search and reranking](#hybrid-search) |
| Recall falls slowly | Many changes since the last build | Rebuild the index beside the old one |
| New pages are never found | The update job has stopped | Alarm on the age of the newest text in the index |
| Search is slow after a restart | The index is being read from disk into memory | Send users only after a warm-up |
| Good in English, bad in Hindi | The embedding model knows little Hindi | Test per language, and take a model for many languages |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Kind of index | HNSW in memory | Fast and exact enough | More than some hundred million texts |
| Bits | 8 bits, exact numbers on disk | A quarter of the memory, almost no loss | Memory is very expensive |
| Number of results | 50, then a second step | One search cannot sort perfectly | The second step is too slow |
| Embedding model | Test 3 with your own questions | Public tests do not know your texts | Every year |
| New model | New index beside the old one | Numbers of two models cannot be mixed | Never |

@say
"An embedding turns a text into numbers, so that similar meanings are close. For 67 million chunks I need about 78 GB in memory with 8-bit numbers, so one server and two copies are enough for the size. I use an approximate index with about 95% recall, and I measure that every night against an exact search. It fails on codes and names, so I always combine it with keyword search."
@end

### Research and sources
@refs
1. Subramanya et al., "DiskANN", NeurIPS 2019. The authors wanted to search one billion vectors on one normal computer with 64 GB of memory and an SSD. They kept small versions of the vectors in memory and the network with the exact numbers on disk. The result: more than 5,000 questions per second, under 3 ms on average, and the true nearest text found in more than 95% of cases. What it means for you: very large collections do not need very large memory. The vectors in the test had only 128 numbers, so yours will need more space. [Paper](https://www.microsoft.com/en-us/research/publication/diskann-fast-accurate-billion-point-nearest-neighbor-search-on-a-single-node/)
2. Thakur et al., "BEIR", NeurIPS 2021. The authors tested ten search methods on 18 different collections, without training them for each one. Old keyword search (BM25) was a strong and stable base. Methods with a second, more careful step were best on average, but cost more. Embedding search alone was often worse than keyword search. What it means for you: never trust embeddings alone on texts that they were not trained for. Models are better today, but the test on your own data is still necessary. [Paper](https://arxiv.org/abs/2104.08663)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We only accept texts with a score above 0.8."
The range is different for each model, and often for each kind of question. A fixed limit throws away good texts for one question and lets bad ones in for another. Take the best 50 and let a second step judge them.
@end
@q "Our vector database has 99% recall, so our search is 99% correct."
Recall here only means: it finds the same texts as the exact search. If the embedding itself puts the wrong text first, both are wrong together. Measure with real questions and known right answers.
@end
@q "Vector search understands meaning, so we can remove the old keyword search."
Then "error TS-999", order numbers and product names are no longer found. Keep both.
@end
@q "We have 67 million texts, so we need a cluster of 20 servers."
With 8-bit numbers they fit into the memory of one server. You need two or three copies for safety, not 20 parts.
@end

## Check yourself {extra}
@q A larger model gives 3,072 numbers for each text, not 1,024. What changes?
Three times the memory and about three times the reading for each comparison. Quality may be only a little better. Many modern models are trained so that you can cut the list and use only the first part. So test 1,024 against 3,072 with your own questions before you pay for it.
@end
@q How would you find almost identical documents in the collection?
Search the nearest neighbors of each document and look at very high scores. Then compare the words, because "price 100" and "price 200" are almost the same for an embedding. For exact copies, a hash of the text is enough and much cheaper.
@end
@q Users ask in Hindi, and the documents are in English. What do you need?
An embedding model that was trained on pairs in both languages, so that the same meaning is close in both. Test it with real Hindi questions. The keyword search does not help here, so also translate the question into English and search with both.
@end
@q Your search has 98% recall in the test, and one department complains that it finds nothing. What do you check first?
How many texts this department may see. If it is 1% of all, the filter inside the graph can lose most of the results. Measure recall *by the size of the allowed set*, and switch to exact search for small sets.
@end
