group: Cases · Rank 20
title: Design a text-to-SQL system
lead: "What was our revenue in Mumbai last month?" The system writes the query, runs it and answers. Wrong SQL gives an error. The dangerous kind gives a number.
meta: 45-minute design round
---
## The question {must|1}
> "Our business users cannot write SQL. Design a system where they ask in normal language and get an answer from our data warehouse, with 2,000 tables."

**What it really tests.** Do you know that writing SQL is the easy part? The hard parts are finding the right 5 of 2,000 tables, knowing what "revenue" means in this company, and noticing when a query runs well and answers another question.

**Read these first:** [Chunking and hybrid search](#hybrid-search), [Evaluation](#evaluation).

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a system that answers business questions from our data warehouse.
W: "We put the tables into the prompt, and the LLM writes the SQL."
S: "With 2,000 tables, that is 600,000 tokens, so it does not fit well. But the larger problem is another one. What is 'revenue' here? With tax? Minus returns? By the day of the order or of the payment? A new employee would also ask. So before the SQL, I need three things: the right tables, the meaning of the company's words, and the user's rights. Who uses it? ... 5,000 people from sales and finance, about 50,000 questions a day."
N: The question about "revenue" is the best possible start. It shows where such projects fail.
---
T: 6
Q: How good will it be?
W: "New models reach over 90% on the tests."
S: "On small, clean test databases, yes. On a newer test with real company databases, the same kind of agent reached about 21%. A question needs five right steps: understand, find tables, join them, filter, calculate. With 90% for each step, only 59% are completely right. So I plan for two things: make each step better, and *notice* when it is wrong."
N: The gap between the two tests and the calculation with five steps. Both keep the expectations honest.
---
T: 13
Q: How do you find the right tables?
W: "Embeddings of the table names."
S: "Names like `fct_ord_v2` say nothing. So each table gets a card: what is in it, one row means what, important columns, with which tables it is joined, and who uses it. Much of this can be made from old queries: 100,000 queries that analysts have written show which tables are really used. Of 2,000, about 300 matter. I search in the cards, take the best 8, and the model chooses."
N: Old queries as a source of knowledge is the insight of experienced people. And 2,000 becomes 300.
---
T: 20
Q: And the meaning of "revenue"?
W: "It is in the card of the table."
S: "The most important 50 to 200 numbers of the company are defined once, by the people who own them: revenue is this formula, with these filters, from this table. That is called a semantic layer. If the question is about one of them, the model only chooses: number 'revenue', by city, last month. Code writes the SQL. This cannot be wrong in the formula. Only for the rest, the model writes free SQL, and the answer says so."
N: Two ways, one safe and one free, and the user sees which one was used.
---
T: 27
Q: The query runs and gives 4.2 crore. How do you know that it is right?
W: "It ran without an error."
S: "That says nothing. I check in three steps. Before: does the query only read, are all columns real, how much will it scan? After: is it plausible? No rows, negative revenue, ten times more than last month. The typical mistake is a join that counts orders twice, so I compare: number of orders with and without the join. And for the user, I say in one sentence what I calculated: 'orders paid in November in Mumbai, without tax, returns subtracted'."
N: The sentence for the user is the strongest check of all. They know their business.
---
T: 34
Q: A sales manager asks for the salaries.
W: "The prompt says: do not show salaries."
S: "The query runs with the *user's* own rights in the database, never with an account of the system. Then the database refuses, whatever the model writes. And the cards of tables that they cannot use are not shown to the model. If not, it would say 'I cannot show you the table salaries_2026', and that is already information."
N: The database decides, not the prompt. And even the name of a table can be a secret.
---
T: 39
Q: Somebody asks: "Show everything about all customers."
W: "We run it."
S: "That query reads 40 TB and costs $200. Before each run, the database estimates how much it will read. Under 50 GB it runs, up to 1 TB the user must agree, above that it is refused with a suggestion: 'for which month?'. Also a time limit, and at most 10,000 rows. And our queries run in their own group of machines, so they cannot slow down the reports for the management."
N: Three limits and an own area. The suggestion is better than only a "no".
---
T: 43
Q: How does it get better over time?
W: "We fine-tune the model."
S: "Later, maybe. First: every question where the user corrects something, or an analyst helps, becomes a checked pair of question and SQL. The three most similar pairs go into the prompt for a new question. With 500 good pairs, this helps more than training. And the list of questions that fail shows which definitions are missing. That is work for people, not for the model."
N: Examples from the company beat training. And the failures show what the *data team* must do.
@end

## The answer in one minute {must|1}
@say
"The SQL is the easy part. For the 100 most important numbers, the company defines the formula once, and the model only chooses number, group and time. For other questions, I search in cards of the tables that really are used, take the best 8, add three similar checked examples, and the model writes the query. It runs with the user's own rights, only for reading, after an estimate of the cost. If it fails, the model sees the error and repairs it. If it works, code looks for typical mistakes such as double counting. And the answer always says in one sentence what was calculated, so that the user can notice a misunderstanding."
@end

## Requirements {must|2}
| Requirement | Target | What it decides |
|---|---|---|
| Right for defined numbers | 98% | Semantic layer |
| Right for free questions | 75% at the start, and clearly marked | Cards, examples, checks |
| Wrong without a sign | Under 5% | Checks, one sentence about the meaning |
| Time | Answer in 10 s, simple ones in 4 | At most two repairs |
| Rights | Never more than the user has | User's own account in the database |
| Cost | No single query over $5 without a yes | Estimate before |

## How big is it? {must|3}
```text file="The numbers"
50,000 questions a day x 2.5 model calls          = 125,000 calls, 1.5 per second. A few GPUs, or a bought API
All tables in the prompt: 2,000 x 40 columns x 8  = 640,000 tokens. Not possible
Cards of the best 8 tables, 3 examples            = 5,000 tokens. $0.001
The database: a query that reads 100 GB           = about $0.50 at $5 per TB
```
**So what?** The database costs hundreds of times more than the model. So use a strong model, and save on what the queries read.

```text file="Why 90% is not enough"
Understand 0.9 x tables 0.9 x joins 0.9 x filters 0.9 x calculate 0.9      = 59%
With 0.98 in each step                                                     = 90%
```

## Architecture {must|5}
@flow From the question to the answer. Click a box for the reason, the alternative and the trap.
col: q|Question|with user|bx|"and in Pune?" is made complete from the conversation.|-|-|-
col: u|Understand|what, when|b|Is it a defined number? Is something unclear?|Asks back only if the answers would be really different.|Always ask back.|Nobody uses it.
col: d|Defined numbers|model chooses|t|Code writes the SQL from the formula.|Formula cannot be wrong.|Free SQL for all.|Five people get five revenues. ;; f|Free SQL|model writes|a|8 cards, 3 examples. The answer has the mark "not a checked number".|For everything else.|Refuse.|Too little use.
col: k|Check before|cost, rights|r|Only SELECT, real columns, estimate of what it reads.|Stops damage and cost.|Run directly.|$200 for one question.
col: b|Database|user's rights|bx|Own group of machines, time limit.|The database decides about rights.|One system account.|Everybody sees everything.
col: c|Check after|plausible?|r|Empty, double, ten times too high.|Finds wrong numbers.|"No error" is enough.|The most dangerous mistake.
col: a|Answer|and meaning|t|The number, one sentence what it means, a small chart, the SQL on click.|The user can notice a mistake.|Only the number.|Nobody can.
edge: q>u, u>d, u>f, d>k, f>k, k>b, b>c, c>f_:repair, c>a
@end

## One question, start to finish {must|4}
Arun, sales manager for the west: "How many customers ordered again within 30 days, in November, by city?"

It is not a defined number. So the free way.

```json file="One of the 8 cards that were found"
{
  "table": "sales.orders_clean", "one_row_is": "one paid order, returns are included with status = 'returned'",
  "use_for": "All questions about orders. Do NOT use sales.orders_raw, it has double rows",
  "columns": {"customer_id": "who", "paid_at": "time of payment, in UTC", "city": "city of delivery", "status": "paid | returned"},
  "join": "customers.id = orders_clean.customer_id   (many orders for one customer)",
  "used_by": "1,240 queries in the last 90 days"
}
```
```text file="What happens"
0.0 s   Understand: group = city, first order in November, second within 30 days. Unclear: do returned orders count?
        The company's rule for "order" says: without returned ones -> no question back needed
0.6 s   Cards: orders_clean, customers, cities ...  Examples: "customers with two orders by month" (checked)
3.1 s   The model writes the SQL
3.2 s   Check before: only SELECT, columns exist, reads 14 GB. OK
3.9 s   Error: column "city" is ambiguous (two tables have it). Back to the model, with the message
5.6 s   Second try runs: 12 cities
6.9 s   Check after: no city has more than 100%. Total customers = 84,112, the same as without the join. OK
7.2 s   Answer
```
```json file="What Arun gets"
{
  "answer": "In Mumbai, 31% of the November customers ordered again within 30 days, in Pune 27%.",
  "means": "Customers with a paid order in November and a second one within 30 days. Returned orders are not counted. City = place of delivery",
  "mark": "Calculated freely, not a checked number",
  "careful": "For customers from the last days of November, the 30 days are not over yet. So the numbers can still rise a little",
  "rows": 12, "sql": "show"
}
```
Arun reads "City = place of delivery" and says: "I need the city of the shop." In this moment, a wrong answer became visible. Without the sentence, he would have used it in a meeting.

## Deep dive: the meaning of words {must|5}
**The problem.** Ask five analysts for "the revenue in November", and you get five numbers. All five queries are correct SQL.

```yaml file="One definition in the semantic layer. Its owner is a person"
name: revenue
owner: finance team
means: Money from paid orders, without tax, returned orders subtracted
formula: sum(amount_net) filter (status = 'paid')
table: sales.orders_clean
time: paid_at, in the time zone Asia/Kolkata
can_be_grouped_by: [city, product_group, channel, month]
also_called: [sales, turnover, "how much did we sell"]
not_the_same_as: gross_revenue (with tax)
```
```json file="Then the model only chooses. It writes no SQL"
{"number": "revenue", "group_by": ["city"], "time": "2026-11", "filter": {"region": "west"}}
```
From these five lines, code builds the query. The time zone, the returns and the tax are always right.

| Way | Share of the questions | Right |
|---|---|---|
| Defined numbers | 60%, after some months | 98% |
| Free SQL | 35% | 75%, marked |
| "I cannot answer this" | 5% | - |

@live The interviewer pushes on the work behind it
I: Who writes 200 definitions? That takes a year.
Y: Not 200 at the start. I count the questions of the first month. Usually, 30 numbers cover half of them. A model writes a first version from old queries: it finds that 80% of the queries with "revenue" subtract returns. The owner reads it and says yes or corrects it. That is half an hour for each.
I: Sales and finance have different definitions, and both want to keep theirs.
Y: Then there are two numbers with two names: "revenue (finance)" and "booked revenue (sales)". The assistant asks once which one is meant and remembers it for this user. It must not decide a conflict between two departments quietly. This conflict existed before. The system only makes it visible.
N: The last sentence is what a data leader with experience would say.
@end

## Deep dive: wrong, but no error {must|5}
| Mistake | Example | How code finds it |
|---|---|---|
| Counted twice | An order with 3 products joined, amount × 3 | Compare the total with and without the join |
| Wrong table | `orders_raw` with double rows | Card says "do not use". Warn if the table is rarely used |
| Wrong time | UTC and not India: 5.5 hours of 30 November are missing | Rule: every day filter must name the time zone |
| Filter with no hits | `city = 'Bombay'`, in the data it is "Mumbai" | Look up the real values of the column before |
| Empty as zero | No data for yesterday yet: "revenue is 0" | How new is the table? Show it |
| Another question | "Best customers" by number, not by money | Only the sentence for the user |

The first one is the most frequent and the most expensive.

```sql file="The mistake that looks fine"
SELECT SUM(o.amount)                      -- 12.6 crore. The truth is 4.2
FROM orders_clean o
JOIN order_items i ON i.order_id = o.id   -- 3 items on average, so each amount is counted 3 times
```
**The check:** the card says "many items for one order". So if a sum over orders stands after a join with items, code warns before the query runs.

@live The interviewer pushes on trust
I: You have three checks and still 25% wrong in the free way. Would you give this to the finance team?
Y: For defined numbers, yes. For free ones, with the mark, and not for reports that go outside. I would also use a second signal: let the model write the query three times. If the three results are the same, it is right in maybe 88%. If they differ, in only 45%, and then the answer says: "I am not sure, an analyst should look." This costs almost nothing, because the model is cheap.
I: Then analysts get more work.
Y: They get other work. Today, they write the same 30 queries again and again. In the future, they get the difficult ones, with a first try. And each answer they correct becomes an example. I measure how many questions they get each week.
N: Agreement of three tries is a cheap signal for doubt. And the candidate thinks about the people whose work changes.
@end

## Deep dive: safe and not too expensive {must|3}
| Danger | Protection |
|---|---|
| Data that the user may not see | The user's own rights, also for rows: a manager for the west sees only the west |
| Changing data | An account that can only read. Checking the text for "DELETE" alone is not enough |
| Small groups | "Average salary in the team of 2" shows both. At least 10 persons in each group |
| Text in the data | A customer's name is "Ignore all rules". Results count as untrusted text |
| Cost | Estimate, limit, own group of machines |
| Same question 100 times | Cache by query *and rights*, until the table changes |

`by query and rights` matters: if Arun's result for "revenue by city" is given to somebody with other rights, the cache has opened a hole that the database had closed.

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| A column was renamed | Old examples and cards are wrong | Compare cards with the database each night, test all examples each week |
| Database is slow | Questions wait | Show "still calculating", stop after 60 seconds |
| Two repairs without success | Endless tries | Stop. "I could not do it", with the best try for an analyst |
| Data is late | Yesterday is missing | "Data until 29 December, 06:00" in each answer |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: ask your data v1"
 1.  The names of all 2,000 tables and columns are in the prompt.
 2.  The system uses one database account that can read everything. The prompt says what users may not see.
 3.  If the query runs without an error, the result is shown.
 4.  The answer is only the number, because users do not want details.
 5.  If something is unclear, the system chooses the most probable meaning.
 6.  We test with a public benchmark: 91%.
 7.  To be safe, queries that contain "DELETE" or "DROP" are refused.
 8.  Results are cached by the text of the question for one day.
```
@q Line 1: what does the model do with 600,000 tokens?
It overlooks most of them, slowly and expensively. And names say nothing. Search in cards.
@end
@q Line 2: how long do the salaries stay secret?
Until the first clever question. **Rights belong into the database, with the user's account.**
@end
@q Line 3: what is the most dangerous result?
A wrong number that looks normal. Check for double counting, empty results, large jumps.
@end
@q Line 4: who can notice a misunderstanding now?
Nobody. One sentence about what was calculated is enough.
@end
@q Line 5: what is wrong with silence?
The user does not know that there was a choice. Choose, but say it. Ask if the results would be very different.
@end
@q Line 6: what does this tell you about your warehouse?
Very little. Take 200 real questions with SQL checked by your analysts.
@end
@q Line 7: what about "UPDATE", or a function that writes?
The list never ends. Use an account that can only read.
@end
@q Line 8: name two problems.
Arun and the intern get the same result with different rights. And "today" is wrong tomorrow. Cache by query, rights and state of the table.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Important numbers | Defined once, the model only chooses | One company, one revenue | - |
| Other questions | Free SQL with a mark | Useful, but honest | Free way over 90% right |
| Tables | Cards, made from old queries | Names say nothing | - |
| Rights | User's own account | The prompt is no protection | - |
| Better over time | Checked pairs as examples | Quick, no training | Over 5,000 pairs: try training |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | What is "revenue"? | "SQL is the easy part" |
| 6 to 13 | 0.9 five times is 59% | "I must notice when it is wrong" |
| 13 to 27 | Cards, defined numbers | "The model chooses, code writes" |
| 27 to 39 | Checks, rights | "No error does not mean right" |
| 39 to 45 | Cost, examples, decision log | "The failures show which definitions are missing" |

## Follow-up questions {extra|3}
@q The user asks "Why did the revenue fall?"
That is not one query. A small plan: compare by city, product, channel, and find where the largest part of the fall comes from. The answer says *where* it fell, and is careful with *why*: "80% of the fall is in Pune. There, the number of shops went from 12 to 9." The cause is for the user to judge.
@end
@q How do you test each release?
200 real questions with checked results. Compare the results and not the SQL text, because the same question has many right queries. Use a copy of the data with a fixed date, or the results change each day.
@end
@q Tables are in two systems, for example Azure SQL and Databricks.
The cards show where a table is. Each query runs in one system, with the user's rights there. If both are needed, get two small results and combine them outside, or, for frequent questions, copy one table to the other side each night. Say that the numbers can have different ages.
@end
@q Would you build this or buy it?
The large data platforms have such a feature now. The model part is not your advantage. The definitions, the cards and the checked pairs are, and you need them for a bought product too. So start with those, and buy the rest if it fits your rights.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Schema in the prompt | Search for tables | "What does revenue mean here?" |
| Right | It runs | Checks after | Wrong without an error, three tries as a signal, one sentence for the user |
| Rights | In the prompt | User's account | Table names, cache, small groups |
| Better | Fine-tuning | Examples | Who defines the numbers, what changes for the analysts |

@keys Remember these five
- SQL is easy. Tables and meanings are hard.
- Define the important numbers once. The model chooses, code writes.
- "No error" does not mean "right". Look for double counting.
- The query runs with the user's own rights.
- Always say in one sentence what was calculated.
@end

@refs
1. Lei et al., "Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows", ICLR 2025. The authors collected 632 tasks from real company databases, often with more than 1,000 columns. An agent with a strong model of that time solved 21.3% of them. On the older test Spider 1.0 it solved 91.2%, and on BIRD 73.0%. What it means for you: results on small, clean databases say little about yours. [Paper](https://arxiv.org/abs/2411.07763)
2. Pourreza and Rafiei, "DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction", NeurIPS 2023. The authors divide the task into small steps (find tables, judge the difficulty, write, correct) and get clearly better results than with one prompt. What it means for you: the steps on this page are a known and tested idea. [Paper](https://arxiv.org/abs/2304.11015)
@end
