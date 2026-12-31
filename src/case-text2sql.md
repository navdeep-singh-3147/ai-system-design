group: Cases · Rank 20
title: Design a text-to-SQL system
lead: "What was our revenue in Mumbai last month?" The system writes the query, runs it and answers. Wrong SQL gives an error. The dangerous kind gives a number.
meta: 45-minute design round
---
## The question {must|1}
> "Our business users cannot write SQL. Design a system where they ask in normal language and get an answer from our data warehouse, with 2,000 tables."

**What it really tests.** Do you know that writing SQL is the easy part? The hard parts are finding the right 5 of 2,000 tables, knowing what "revenue" means in this company, and noticing when a query runs well and answers another question.

<!--pre-->

### Before you start: what you need to know
You can start here. No concept page is required. Read this table: if a line is clear to you, go on. If it is new, open its page.

| Topic | What you must know | Used here for |
|---|---|---|
| [Chunking, hybrid search and reranking](#hybrid-search) | Cut documents at headings, search by meaning *and* by words, join both lists, then let a slower model (**reranker**) choose the best few. | Finding the right 8 of 2,000 tables |
| [Evaluation](#evaluation) | Test with real cases, compare two versions case by case, and look at each group. A model can be the judge, if you have tested the judge against people. | Comparing results and not the text of the SQL |

**Helpful for deeper questions, not required:** [Prompting and in-context learning](#prompting), [Permissions and freshness](#access-freshness), [Hallucination and uncertainty](#hallucination).

<!--/pre-->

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
### What to ask
1. Who asks, and what do they do with the answer?
2. How many tables, and how many are really used?
3. Are there official definitions for the important numbers?
4. Who may see what? Is this already solved in the database?
5. What happens today when somebody has a question?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Right for defined numbers | 98% | The formula is fixed. Only the choice can be wrong | Semantic layer |
| Right for free questions | 75% at the start, and clearly marked | Real company data, no miracles. It grows with the examples | Cards, examples, checks |
| Wrong without a sign | Under 5% | A wrong number in a meeting costs more than ten "I am not sure" | Checks, one sentence about the meaning |
| Time | Answer in 10 s, simple ones in 4 | Today, people wait two days for an analyst | At most two repairs |
| Rights | Never more than the user has | Sales must not see salaries | User's own account in the database |
| Cost | No single query over $5 without a yes | A query over 1 TB costs about $5 | Estimate before |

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

### Which technology, and why
| Part | Reasonable choice | Why | Change it when |
|---|---|---|---|
| Defined numbers | A semantic layer such as dbt metrics or Cube, or an own YAML with a small program | Code writes the SQL, tests exist | - |
| Cards of tables | A small table with text, search by words and meaning | 300 to 2,000 cards | - |
| Knowledge about columns | The catalog of the warehouse | Types, owners, last change | - |
| Model | A strong one | Tokens are cheap here, mistakes are not | - |
| Check of the SQL | A parser such as sqlglot | Knows tables, columns and joins before it runs | - |
| Running | The warehouse itself, with the user's login | Rights, limits and cost are there | - |

A parser is better than a search for words. `SELECT ... -- drop table` is harmless, and `WITH x AS (DELETE ... RETURNING *) SELECT ...` is not. Only a parser sees the difference.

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

### Edge cases on this path
| Case | What happens |
|---|---|
| "And in Pune?" | The last question is repeated with another filter. The stored form of the last query helps, not the text |
| "Last week" on a Monday | The rule of the company: Monday to Sunday. Shown in the answer: "21 to 27 December" |
| "Bangalore", but the data says "Bengaluru" | Look up the real values of the column *before* writing the SQL |
| The result has 40,000 rows | Show the first 20 and the sum, offer a file |
| No rows | Never "0". Say: "No orders found for Kochi. In the data, there is no city with this name" |
| The question has nothing to do with data | "I can only answer questions about our data" |
| Two readings would give very different numbers | Ask back, with both numbers if they are cheap |

## Deep dive: 2,000 tables, and only 300 matter {must|5}
**The problem.** Nobody has described the tables. Names are `fct_ord_v2`, `fct_ord_v2_new`, `tmp_meera_test`. Writing 2,000 descriptions by hand would take a year.

But there is a treasure: the 100,000 queries that analysts wrote in the last year. They *know* which table is right.

```text file="What old queries tell"
Table                 Queries in 90 days     By how many people     Last change
sales.orders_clean         1,240                   38               today
sales.fct_ord_v2              22                    2               March       <- old
sales.orders_raw              61                    3               today       <- only by data engineers
tmp_meera_test                 0                    0               2024        <- not shown at all
```
@steps
1. **Count.** 300 tables have 96% of all queries. Begin with these.
2. **Joins.** In 890 queries, `orders_clean` is joined with `customers` over `customer_id`. So this join is right. A join that only one person ever wrote is suspicious.
3. **Filters.** In 80% of the queries with `amount`, there is also `status = 'paid'`. That is a hidden rule. It goes onto the card: "Usually with status = 'paid'".
4. **First text by a model,** from columns, ten sample rows and these numbers.
5. **The owner reads it,** five minutes for each table. 300 tables with 20 owners: about an hour for each.
@end

**Then the search.** For a question, the best 8 cards are chosen. How good is it?

```text file="Is the right table under the first 8? (200 real questions)"
Only the names of the tables                       46%
Names and columns                                  63%
Cards                                              88%
Cards + questions that were answered with them     95%
```
The last line is a trick. On each card stand three real questions that this table answered: "How many orders in Pune last month?" A new question is much more similar to an old *question* than to a description.

**The 5% that are missing** cannot be repaired later. The best model cannot use a table that it does not see. So if the model says "I am missing a table with returns", it may search once more itself.

@live The interviewer pushes on tables
I: A new table comes every day. Who writes the card?
Y: The model writes the first version when the table is created, with the mark "new". It is not used for answers until it has either an owner's yes or 20 queries by three people. Before that, it is only noise.
I: Two tables have the same data, and both are used a lot.
Y: I ask the owners, because one of them is probably dying. If both must live, the cards say when to use which: "per day, fast" and "every order, slow". Without this sentence, the model chooses by chance, and the numbers differ by 0.3%. And 0.3% is enough for an argument in a meeting.
N: The candidate thinks like a data team: owners, life and death of tables, arguments in meetings.
@end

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
| Wrong time | UTC and not India: the first 5.5 hours of 1 November are missing, and 5.5 hours of 1 December are counted | Rule: every day filter must name the time zone |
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

## Deep dive: ask back, or answer? {must|4}
**The problem.** "Who are our best customers?" By money? By number of orders? This year? If the assistant asks each time, nobody uses it. If it never asks, it is often wrong.

| Situation | What we do | Example |
|---|---|---|
| The company has a rule | Use it, and say it | "Last month" = calendar month |
| Two readings, almost the same result | Take the usual one, say it | With or without test customers: 0.1% |
| Two readings, very different results | Show both, or ask | By money: company A. By orders: company B |
| Something is missing without which no query is possible | Ask | "Compare it with the plan". Which plan? |

The third row can be decided by *trying*: queries are cheap. Run both, look at the difference, and only then decide if a question is needed.

```json file="An answer that needs no question"
{
  "answer": "By revenue: Mehta Foods, 41 million. By number of orders: Kiran Store, 1,204 orders.",
  "means": "January to December 2026, paid orders, without tax",
  "next": ["Only revenue", "Top 10 as a table", "Compare with 2025"]
}
```

**One clear question is better than three.** If it must ask, it gives choices to press: "Which plan: budget 2026, or forecast of October?" And it remembers the answer for this user.

@live The interviewer pushes on conversations
I: The user asks six questions in a row. The sixth: "And without the south?"
Y: I do not send all six texts and hope. After each answer, I store the *form* of the question: number, groups, time, filters. The new sentence changes one field: region is not "south". For defined numbers, this is exact. For free SQL, the last query goes into the prompt, and the model changes it.
I: What is the danger?
Y: Filters that stay by accident. In question two, the user said "only Mumbai". In question six, they think of all India and have forgotten it. So each answer shows the active filters as small buttons: "Mumbai ×". The user sees it and can remove it. This was the most frequent misunderstanding in our tests.
N: A small button in the window solves what no model can solve: the user's own forgetting.
@end

## Deep dive: repair after an error {must|3}
```text file="Three tries, with the real messages"
Try 1    SELECT city, SUM(amount) FROM orders_clean o JOIN customers c ... GROUP BY city
         ERROR: column "city" is ambiguous: orders_clean.city, customers.city
Try 2    ... SUM(o.amount) ... GROUP BY c.city
         runs. 14 rows. But the check: the user wanted the place of delivery = o.city, card says so
Try 3    ... GROUP BY o.city
         runs. 12 rows. Checks are fine
```
| Kind of error | Who repairs it | How often it works |
|---|---|---|
| Spelling, unknown column | The model, with the message and the real column names | 90% |
| Wrong table | Search again, with the error in mind | 60% |
| Too expensive | The model adds a time filter, or uses a table with daily sums | 70% |
| No rights | Nobody. Say it to the user, with the name of the person who can give the right | - |
| It runs, but a check fails | The model, with the reason of the check | 65% |

**At most two repairs.** After that, the chance is under 15%, and the user has waited 15 seconds. Then the honest way: "I could not do it. Shall I send the question to an analyst?" The analyst gets the question, the three tries and the errors. That saves half of the work.

@live The interviewer pushes on repairs
I: The database gives the error text to the model. Is that dangerous?
Y: It can be. "Permission denied for table salaries_2026" tells the model, and then the user, that this table exists. So rights errors are changed into one neutral sentence before the model sees them. Other errors go through as they are, because the details help.
I: The model repairs the error by removing the difficult part. Now it runs, and the filter for returned orders is gone.
Y: That is the typical bad repair: it runs because it does less. So after a repair, I compare with the *question* and not with the error: a small model gets the question and the new SQL and lists what each filter does. "Returned orders are not removed" does not fit to the first plan, so it goes back. Code can check a part of this too: the second try must not have fewer filters than the first.
I: Why not three or five repairs?
Y: I measured it on failed questions: the first repair helps in 70%, the second in 30% of the rest, the third in under 15%. And with each try, the chance of "runs, but is wrong" grows. After two, a person is the better choice.
N: "It runs because it does less" is the most important sentence about automatic repair, for SQL and for code.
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

### The estimate before the run
```text file="'Show all orders of our customers with their items since 2020'"
Estimate of the database:   reads 6.2 TB, about $31, 3 minutes
Rule: over 1 TB -> not without help. What can make it smaller?
   only the columns that are needed (6 of 41)                6.2 TB -> 0.9 TB
   only this year                                            0.9 TB -> 0.15 TB
   daily sums and not single orders (sales.daily)            0.15 TB -> 0.002 TB
Answer: "This would read 6 TB. Do you need every single order? For totals by month, I can answer in 2 seconds."
```
The first saving is free and always right: never `SELECT *`. In a warehouse that stores data by columns, reading 6 of 41 columns costs a seventh. A rule in the parser refuses `*` before anything runs.

### Rights, with an example
```text file="The same question from three people: 'Revenue by region'"
Meera, head of sales        north 12.1    south 14.8    west 21.0    east 6.3
Arun, manager west                                      west 21.0                     <- the database shows only his rows
                            the answer says: "For the regions that you can see: west"
An intern                   "You have no access to sales numbers. Ask Meera K."
```
Arun's answer needs the sentence in the third line. If it only said "Revenue: 21.0", he would think that this is the revenue of the company. **A filter by rights changes the meaning of a number,** so it must be visible.

@live The interviewer pushes on cost
I: 50,000 questions a day, 100 GB each. That is $25,000 a day!
Y: If it were so, yes. In reality, most questions are about daily sums: 2 GB or less, one cent. I look at the list of the most expensive questions each week. Usually ten questions make half of the cost, and for them, a small table with prepared sums is made. That is the oldest trick of data warehouses, and now the log tells me exactly which tables to build.
I: Somebody uploads our tool into a program and asks every second.
Y: Limits for each user, in money and not in questions: $5 a day without asking, more with a yes from the manager. Money is the right unit, because one question can cost a thousand times more than another. The same thought as with tokens in the LLM API.
N: The log becomes the plan for the data team. And the last sentence connects two cases.
@end

## Failures {must|2}
| What fails | How you notice | What happens | What we do |
|---|---|---|---|
| A column was renamed | The nightly comparison of cards and database | Old examples and cards are wrong | Compare cards with the database each night, test all examples each week |
| Database is slow | Time of simple queries | Questions wait | Show "still calculating", stop after 60 seconds |
| Two repairs without success | The counter of repairs | Endless tries | Stop. "I could not do it", with the best try for an analyst |
| Data is late | Time of the last load, for each table | Yesterday is missing | "Data until 29 December, 06:00" in each answer |

## One bad Monday {must|4}
@story The meeting with two numbers
The head of sales shows a slide: "Revenue in November: 4.9 crore." The head of finance shows another: "4.2 crore." Both asked the assistant. Invented for practice.
@end

| Who asked | How | What happened |
|---|---|---|
| Finance | "Revenue in November" | Defined number: 4.2 |
| Sales | "How much did we sell in November, by sales person?" | "By sales person" is not in the definition. So the free way. The model used `amount` with tax, without returns |

```text file="The difference of 0.7, piece by piece"
4.20    revenue, as defined
+0.51   returned orders were not subtracted
+0.76   tax was included
-0.57   orders without a sales person were lost in the join
4.90
```
Three mistakes, and one of them made the number *smaller*. So the result looked possible. No check for "ten times too high" would have found it.

**What they changed**

@steps
1. **If a word is defined, the definition is always used.** The question has "sell", which stands in `also_called`. So the formula is fixed. If the group is missing, the assistant says: "I cannot divide revenue by sales person yet." It does not calculate its own revenue.
2. **Sales person became a group** in the definition. It took the finance team 20 minutes.
3. **A new check:** if a free query has a sum over money, compare the total with the defined number for the same time. 4.9 against 4.2 → warning.
4. **The mark became visible.** "Calculated freely" was a small grey text. Now the number has a yellow border, also when it is copied into a slide.
@end
Point 1 is the lesson: **a "no" is better than a second truth.**

## How do you know that it is good? {must|4}
**The test set.** 200 real questions, with SQL that an analyst has checked. Real ones, from old emails and chats: "hey can u tell me how many new cust in blr since diwali".

| What is compared | Good | Bad |
|---|---|---|
| Text of the SQL | - | Two right queries can look completely different |
| The result, on a frozen copy of the data | Exact | Sometimes right by chance |
| The result, on *two* different copies | Finds "right by chance" | A little more work |

The third row is a cheap trick. If a query forgets the filter `status = 'paid'`, and there is no returned order in the copy, the result is still right. In a second copy with some returned orders, the mistake becomes visible.

```text file="An early release, by part"
Right table under the first 8            95%
Model chooses the right tables           91%
Join is right                            93%
Filters are right                        88%      <- work here
Calculation is right                     96%
All right                                about 68%, measured on 200 questions
```
**In daily use,** look at three numbers: how often people correct the answer, how often the same question comes again in other words, and how many questions go to analysts.

### Rolling it out
@steps
1. **For analysts first.** They see the SQL and find mistakes in seconds. Each correction becomes an example.
2. **30 defined numbers for one department.** Only the safe way. After a month: 98% right, and people trust it.
3. **The free way, with the yellow mark,** for people who had an hour of training: "What does this sentence under the number mean?"
4. **Next department.** Each brings its own words and definitions.
@end
Teams that begin with "ask anything" for all 5,000 people lose their trust in the first week, and it does not come back.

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

@q How do you stop somebody from finding one person's salary with clever questions?
"Average salary of the team" and then "average without Arun" gives Arun's salary. A minimum of ten persons for each group helps, but not against two overlapping groups. For such data, only fixed reports, or a little random noise on the results. And the log shows people who ask many similar questions.
@end
@q Can it write into the database, for example "set the price to 499"?
Not with SQL. That is a tool with one job, `change_price(product, price)`, with rights, limits and a yes. See [case 8](#case-agents). A system that reads must not be able to write.
@end
@q The data scientists want Python and not only SQL.
The query brings a small result, and the code runs in a closed VM with it, as in [case 12](#case-sandbox). The database does the large work, Python the last step, such as a forecast. Never load a complete table into the VM.
@end
@q How do you handle a warehouse with bad data?
The assistant makes bad data visible, and is blamed for it. So show how new and how complete the data is: "Delhi is missing for 3 December". And tell the data team which problems are met most often. After three months, this list is one of the best results of the project.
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
