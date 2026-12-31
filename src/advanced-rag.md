group: Concepts: retrieval
title: Advanced RAG and its alternatives
lead: What to do when simple search and answer is not enough: search in several rounds, knowledge graphs, long context or training, and how to choose between them.
---
## The question behind this page
Your assistant answers "What is our travel policy?" very well. Then somebody asks: "Which of our suppliers in Pune had more than two late deliveries, and do their contracts allow a penalty?" The answer stands in no single text. Simple RAG finds five similar chunks and writes something that sounds right.

The simple way is on [Chunking, hybrid search and reranking](#hybrid-search). First make that one good. Most problems are solved there.

@html
<div id="lvUI"></div>
@end

## Which kind of question is it? {must}
Different questions need different machines. So the first step of a good system is to sort them.

| Kind | Example | What works |
|---|---|---|
| **One fact** | "How many days of leave do I have?" | Simple search |
| **Several steps** | "Who is the manager of the person who wrote policy 7?" | Search in rounds |
| **Comparison** | "Leave rules in India and Germany" | Divide, then search for each |
| **Count and list** | "How many contracts end in 2027?" | A database. Search can never be sure that it found *all* |
| **Overview** | "What are the main complaints this year?" | Read everything once before, and store summaries |
| **Not in the documents** | "What will the weather be?" | Say no, or another tool |

@live The interviewer gives you a difficult question
I: "How many contracts end in 2027?" Your search finds 20 chunks with "2027". What does the model answer?
Y: It counts what it sees, perhaps 14, and says it with confidence. The truth may be 340. This is one of the most dangerous mistakes of RAG, because the answer looks exact. So such questions must not go to the search at all.
I: Where do they go?
Y: When a contract is imported, a model reads the fields once: partner, start, end, amount. They go into a normal table. Then "how many" is one SQL query, and it is complete. See [design 20](#case-text2sql).
I: And who notices that a question is a counting question?
Y: A small model at the beginning, with six kinds and examples. If it is unsure, it chooses "search", but the answer then says: "In the documents that I found, there are 14". I also measure how often it sorts wrongly.
N: "Search finds the best, not all" is the sentence to remember here.
@end

## Search in rounds {must}
In simple RAG, the program searches once. In **agentic RAG**, the model decides: search, read, think about what is missing, search again.

```text file="'Who is the manager of the person who wrote policy 7?'"
Round 1    search "policy 7 author"                    -> "Written by S. Rao, March 2025"
Round 2    search "S. Rao manager organization"        -> "S. Rao, Compliance, reports to M. Khan"
Answer     M. Khan. Sources: policy 7, organization chart
```
One search could not do this. The name in round 2 was not in the question.

| | One search | In rounds |
|---|---|---|
| Time | 1 second | 5 to 30 seconds |
| Cost | 1 | 3 to 10 |
| Questions with several steps | Bad | Good |
| Simple questions | Good | The same, but slower |
| New danger | - | It never stops, or it takes a wrong way |

So use rounds only for questions that need them. Limits: at most four searches, and stop if a round brings nothing new.

**A cheaper middle way:** search once, then let a small model judge: "Is the answer in these texts?" If not, write another query and search once more. This single extra check repairs many failures.

### A search in rounds, with everything that can go wrong
```json file="The question: 'Which suppliers in Pune had more than two late deliveries, and may we charge a penalty?'"
[
  {"round": 1, "thought": "Late deliveries are numbers. I need the database, not the documents.",
   "call": "deliveries_late(city='Pune', from='2026-10-01', min_count=3)",
   "result": [{"supplier": "S-114", "late": 5}, {"supplier": "S-207", "late": 3}]},
  {"round": 2, "thought": "Now the contracts of these two. Two searches at the same time.",
   "call": ["search('penalty late delivery', supplier='S-114')", "search('penalty late delivery', supplier='S-207')"],
   "result": ["Contract S-114, clause 9: 1% for each day, from the 3rd day", "no result"]},
  {"round": 3, "thought": "S-207: nothing found. Another word? Contracts say 'liquidated damages'.",
   "call": "search('liquidated damages delay', supplier='S-207')",
   "result": "Contract S-207, clause 12: only after a written warning"},
  {"round": 4, "thought": "Both are answered. Was there a written warning for S-207? Not in my tools. I must say so."}
]
```
Four details make the difference between a demo and a product:

- **The first round was not a search.** Counting goes to the database. The agent needs both tools and a clear description of when to use which.
- **The filter `supplier=` is a field, not a word in the search.** Otherwise the penalty clause of another supplier wins, because it fits better to the words.
- **"No result" is not "no penalty".** In round 3, the agent tries the legal word. A list of such words in the prompt saves this round.
- **The last thought names a gap.** The answer must say: "For S-207, check if a written warning was sent." Without this sentence, the answer would be wrong in court.

### When does it stop?
| Rule | Why |
|---|---|
| Each part of the question has a fact with a source | Normal end |
| Two rounds without a new fact | More searching will not help |
| 4 rounds or 20 seconds | Limit |
| The same search twice | A circle |

At a limit, it answers with what it has and names what is missing. **Never** "I could not finish" without the parts that were found.

## Repair the question, or change the text? {must}
A question and its answer often use different words. There are tricks on both sides.

| Trick | Side | How | Price |
|---|---|---|---|
| Several versions of the question | Question | Search with three wordings, join the lists | Some 100 ms |
| **HyDE** | Question | Let the model write an *invented* answer, and search with it. An invented answer looks more like the real one than the question does | One model call. Bad if it invents in a wrong direction |
| Questions for each text | Text | Store three possible questions with each chunk | Once, at the import |
| Context for each chunk | Text | One sentence: "This is from the policy for contractors, 2026" | Once |
| Small to find, large to read | Text | Search with small chunks, but give the model the whole section around it | A larger prompt |

The tricks on the text side cost money once. The tricks on the question side cost time for every question. For a busy system, the text side is better.

## Knowledge graphs {must}
A graph stores things and their relations: *supplier A — delivers to — factory B*. **GraphRAG** builds such a graph from texts with a language model and uses it for the search.

@flow From texts to a graph, and two ways to use it. Click a box.
col: a|Texts|contracts, emails|bx|The same material as before.
col: b|Extract|things, relations|a|A model reads each chunk: which companies, people, places are here, and how are they connected?
col: c|Join|same thing, one node|r|"Tata Motors", "Tata Motors Ltd." and "TML" must become one. This is the hardest step.
col: d|Graph|nodes, edges|t|Now you can follow relations over several steps. ;; e|Summaries|for each group|b|Things that belong together form a group. Each group gets a summary, written before anybody asks.
col: f|Answer|follow or read|bx|Questions with several steps follow the edges. Overview questions read the summaries.
edge: a>b, b>c, c>d, c>e, d>f, e>f
@end

| It is worth it if | It is not worth it if |
|---|---|
| Questions follow relations: who owns whom, what depends on what | Most questions ask for one fact |
| Overview over thousands of texts is needed | The texts change every hour |
| The things have clear names: companies, medicines, machines | Things are vague: opinions, ideas |
| Somebody takes care of the graph | It is "because graphs are modern" |

**The price:** reading all texts with a model is expensive, and each mistake in "join" connects two wrong things. If you already have the relations in a database, use the database. It is right, and it is free.

@live The interviewer pushes on graphs
I: Our head of data wants a knowledge graph for the support assistant.
Y: I would ask for ten questions that fail today. If seven of them are "how do I return this?", the graph does not help. If they are "which other products use the same broken part?", it does.
I: They are of the second kind.
Y: Then I look if the relation is already in a system. The list of parts for each product is probably in the ERP. So I give the assistant a tool: `products_with_part(part_id)`. That is a graph with one edge, exact and always fresh. I would extract relations from text only for things that stand in no system.
N: The candidate took the *idea* of the graph and left out the expensive part. This is what "senior" looks like.
@end

### Building a graph: one text, all steps
```text file="Text: 'Tata Motors Ltd. buys brake discs from Bharat Forge. The plant in Pune received them late in May.'"
Extract   things       Tata Motors Ltd. (company), Bharat Forge (company), brake discs (part), plant Pune (place)
          relations    Bharat Forge  --supplies-->  Tata Motors Ltd.      evidence: sentence 1
                       brake discs   --delivered to--> plant Pune, late, May      evidence: sentence 2
Join      "Tata Motors Ltd." = "Tata Motors" = "TML" ?      yes, by the company number and not by the name
          "plant Pune" = "Pune works" ?                     maybe -> a person decides, or both stay
Group     Tata Motors, Bharat Forge, brake discs, plant Pune   -> group "brakes, Pune"
Summary   "In 2026, late deliveries of brake discs to Pune were reported in 14 documents ..."
```
**What does it cost?** Each chunk is read by a model once, and it writes perhaps 300 tokens. For 100,000 chunks that is 50 million tokens in and 30 million out. With a small model it is some tens of dollars, with a large one thousands. Then come the summaries. And the real cost is not in this list: people who check the joins.

```text file="How mistakes add up in a graph"
A relation is extracted correctly             92%
Both things are joined correctly              95% each  ->  90%
One relation is right                         0.92 x 0.90 = 83%
A question over three relations               0.83^3      = 57%
```
This calculation is the reason why graphs from text often disappoint. A graph from a *database* has 100% in each step. So use the text only for relations that stand nowhere else.

## Search, long context, or training? {must}
| | Search (RAG) | Everything in the prompt | Training |
|---|---|---|---|
| New facts | At once | At once | Weeks |
| Rights for each person | Yes | Difficult | **No** |
| Shows the source | Yes | Yes, less exact | No |
| Size of the knowledge | No limit | Up to the window | Large, but not reliable |
| Connections over the whole text | Weak | Strong | - |
| Style and behavior | No | A little | **Strong** |
| Cost for each question | Low | High without a cache | Low |

```text file="The short answer for interviews"
What does it need to KNOW?        changes, private, must be proven   ->  search
How should it BEHAVE?             style, format, one narrow task     ->  training
One document, many connections?                                      ->  whole text in the prompt, with a cache
Often it is a mix: a model with trained behavior, search for the facts, and a long window to read complete sections.
```

## How do you know that the new way is better? {must}
Complicated systems look impressive in a demo. So compare with the simple one, for each kind of question:

```text file="200 questions, right answers (example)"
                       One fact (120)     Several steps (50)     Overview (30)     Cost each
Simple search               91%                38%                  27%             $0.002
+ check and second try      93%                56%                  27%             $0.003
In rounds                   92%                78%                  35%             $0.011
Graph with summaries        88%                71%                  74%             $0.006 + import $9,000
```
Read it by columns. No line wins everywhere. If 90% of your questions ask for one fact, the second line is the right system.

### How much does one more check bring?
The second line of the table ("check and second try") is the cheapest improvement. Here is what happens inside:

```text file="200 questions with simple search, then one check (example)"
First search: the answer is in the texts for                160
Check says "yes, it is here"                                150 of these 160, and 8 of the other 40
Check says "no" -> new words, second search                 42 questions
     of which now found                                     18
Right answers                                               from 152 to 165
Price: 1 small call for each question, and a second search for 21% of them
```
The 8 cases where the check says "yes" although nothing is there are the dangerous ones: the model then answers from similar text. So test the *check* itself, and prefer one that says "no" too often.

@live The interviewer asks for a decision with money
I: Your boss has read about GraphRAG and gives you three months.
Y: I ask for two weeks first. I take 200 real questions that failed, and sort them by kind. If 30 or more are relations or overviews, I build a small graph for *one* area, and compare it with simple search plus one check.
I: The result: the graph is better for overviews, 74 against 27%, but overviews are only 4% of the questions.
Y: Then I would not build the graph for these 4%. For overviews, I can write the 50 most wanted summaries once a week, with a normal job. That brings most of the gain in one week of work. If people begin to ask more overview questions, I look again.
I: He insists on a graph.
Y: Then I show both prices for one right answer more: the job costs almost nothing, the graph some thousand dollars plus a person for the joins. If he still wants it, that is his decision, and I start with the area where the relations are already in the ERP.
N: The candidate gave a cheap experiment, a cheaper solution, and in the end a clear comparison. No fight about technology.
@end

## What goes wrong in production {must}
@story An invented incident: the graph that merged two people
An insurance company builds a graph from claims. Two customers are called "Rahul Sharma" and live in Delhi. The joining step makes one node. An employee asks about one of them and sees that he "had a heart operation in 2024". That was the other one.
@end

A mistake in normal search shows a wrong *text*, and the reader can notice it. A mistake in a graph creates a wrong *fact* that stands in no document. Since then, two people are only joined if a customer number fits, and each edge keeps the sentence and the document from which it came. Rights are checked for each of these documents.

| What you see | Likely cause | What you do |
|---|---|---|
| Endless searching | No sign for "enough" | At most four rounds, stop without new facts |
| Exact but wrong numbers | Counting with search | A table and SQL |
| Summaries are old | Written once at the import | Store the date, write again when enough texts in the group have changed |
| Costs 5 times more, no better | Complicated way for simple questions | Sort the questions first |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Start | Simple search, made well | Most questions ask for one fact | A test shows a group that fails |
| Several steps | Rounds with a limit | The second search needs the first result | - |
| Counting | A table | Search never finds all | - |
| Graph | Only for relations that no system has | Expensive, and joining is hard | - |
| HyDE and other question tricks | After the text side is good | They cost time for each question | - |

@say
"I first look at the kinds of questions. One fact: simple hybrid search with a reranker. Several steps: the model searches in rounds, with a limit. Counting goes to a database, because search finds the best texts and never all of them. For overviews, I write summaries at the import, and a graph can help to group them. A knowledge graph is worth it if the questions follow relations, and I first check if these relations are already in a system. Then I compare each way with the simple one, for each kind of question."
@end

### Research and sources
@refs
1. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", NeurIPS 2020. The paper that gave RAG its name. A model that searched Wikipedia before it answered was better in several question tests than models that only used their memory. [Paper](https://arxiv.org/abs/2005.11401)
2. Edge et al., "From Local to Global: A Graph RAG Approach", 2024. For overview questions about large text collections, summaries of groups in a graph gave more complete and more varied answers than simple search. A model was the judge, so read the numbers with care. [Paper](https://arxiv.org/abs/2404.16130)
3. Gao et al., "Precise Zero-Shot Dense Retrieval without Relevance Labels" (HyDE), 2022. Searching with an invented answer was better than searching with the question, when there was no training data for the search. [Paper](https://arxiv.org/abs/2212.10496)
4. Asai et al., "Self-RAG", ICLR 2024. A model learned to decide itself when to search, and to judge if the texts support its answer. [Paper](https://arxiv.org/abs/2310.11511)
5. Sarthi et al., "RAPTOR", ICLR 2024. The authors built a tree of summaries over a text and searched on all levels. This helped for questions about whole books. [Paper](https://arxiv.org/abs/2401.18059)
@end

## Spot the mistake {must}
@q "GraphRAG is the next generation of RAG, so we should use it."
For questions about one fact, it is often not better, and it costs much more. It has its own field: relations and overviews.
@end
@q "The answer lists 14 contracts with sources, so 14 is right."
Each of the 14 is right. The number is not. The search showed only the best 20 chunks.
@end
@q "With a window of 1 million tokens, RAG is dead."
Rights, cost and size remain. See [Positions and long context](#positions).
@end

## Check yourself {extra}
@q "Summarize what changed between version 3 and 4 of our policy." Which way?
Not search. Take both versions completely and compare them, first with a program that shows the changed paragraphs, then let the model explain them.
@end
@q Your system in rounds needs 12 seconds. Users are unhappy. What can you do without a new model?
Send simple questions to the fast way. Run independent searches at the same time. Show the sources as they are found. And write the answer while the last check still runs.
@end
@q A graph has relations that are right in 95% of the cases. A question follows four of them. How often is the answer right?
0.95^4 = 81%. And the answer looks exact, because it names things and not chances. So show the way: "A supplies B (contract 12), B belongs to C (report 7)". Then a person can check each step.
@end
@q HyDE writes an invented answer and searches with it. For "What is our notice period?", it writes "30 days". Your policy says 90. Is this a problem?
Usually not. The invented text is used only for the *search*: it has the right form and words ("notice period", "days", "written"), so it finds the policy. The number 30 must never reach the answer. Keep the invented text out of the final prompt.
@end
