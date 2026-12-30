group: Cases · Rank 16
title: Design a document processing pipeline
lead: 2 million pages of invoices, contracts and forms arrive each day. The system must turn them into exact data for other systems. Nobody chats here. A wrong number is paid.
meta: 45-minute design round
---
## The question {must|1}
> "We receive 2 million pages a day: invoices, contracts, forms. Design a system that extracts the data into our databases."

**What it really tests.** Can you build a pipeline that runs through the night without losing a page? And above all: how do you know which results are wrong, when nobody looks at 2 million pages?

**Read these first:** [Queues, retries and failures](#queues-failures), [Evaluation](#evaluation). How a model reads a page is explained in [case 13](#case-multimodal).

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a system that reads 2 million pages per day.
W: "OCR, then an LLM extracts the fields."
S: "That is the core. What happens with the data after that? ... Invoices are paid automatically. Then a wrong amount is real money, and the question is not 'how good is the model', but 'how do we find the 2% that are wrong'. So I design from the end: which results may go through without a person?"
N: The candidate asks what the data is used for. That makes the checks the center, not the extraction.
---
T: 6
Q: Numbers.
W: "2 million pages, so many GPUs."
S: "23 per second on average. If all come during ten hours, 56 per second. A page has about 1,500 tokens in and 400 out with my prompt. So about $1,200 a day for the model. Now people: if 8% of the pages need a person for one minute, that is 2,670 hours a day, more than 330 people. So one point fewer for people is worth $4,000 or more each day, three times the complete model cost. I would use the better model at once."
N: The best use of numbers in this case: the model is cheap, the check is expensive.
---
T: 13
Q: Go through one invoice.
W: "We send it to the model and get JSON."
S: "First, what is it? A small model says 'invoice, 3 pages, supplier Kiran, English'. Then the page as text and picture goes to the model with a fixed form: number, date, lines, tax, total. For each value, it must also say *where* it found it. Then code checks: do the lines add up to the total? Is the tax 18%? Does this supplier exist? Have we seen this number before? If all is right, it goes on without a person."
N: Arithmetic as a check. An invoice contains its own proof.
---
T: 20
Q: How do you know how sure the model is?
W: "We ask it for a confidence between 0 and 1."
S: "Models say 0.95 for everything. I use signs that I can measure. Do two ways of reading agree? Is the value really in the text of the page? Do the sums fit? Do we know the supplier's layout? From these, a small model learns with old cases how probable a mistake is. And I test it: from all with '99% sure', are 99% really right?"
N: The candidate does not believe what a model says about itself. The last sentence, checking the "sure" value itself, is what experts do.
---
T: 27
Q: Where is the limit between machine and person?
W: "At 90%."
S: "By damage. An invoice of 500 rupees goes through when we are 99% sure. One of 5 million is seen by a person even at 99.9%. The rule is: probability of a mistake times amount. If that is more than the cost of one minute of a person, somebody looks."
N: A formula in one sentence, simple enough to use on the board.
---
T: 32
Q: At 3 in the morning, the model service is down for an hour.
W: "We retry."
S: "Each page is a small task with a state in the database: received, read, extracted, checked, done. The workers stop taking new ones. After an hour, 80,000 pages are waiting, and we work through them with double speed. Nothing is lost, and nothing is paid twice, because the invoice is stored with a key: supplier plus number. The second one is refused."
N: The unique key does the work, not hope. And the candidate calculated how much is waiting.
---
T: 38
Q: A page makes the program crash each time.
W: "We skip it."
S: "After three tries, it goes into a separate list with the reason, and a person sees it. The other two pages of the document wait for it: a contract with a missing page must not look complete. And if the list grows quickly, that is an alarm. Then it is not a bad page, but a bad release."
N: "Must not look complete" is the important idea: a silent hole is worse than an error.
---
T: 42
Q: A new version of the model is 1% better. Release?
W: "Yes."
S: "First I run it over 20,000 old pages with known results, and compare by field and by supplier. 'Better by 1%' can mean: dates much better, amounts slightly worse. For us, amounts count more. Then 5% of new pages go through both, and I look only at the ones where they differ."
N: Looking only at the differences is an efficient trick: a hundred pages tell you what 20,000 would.
@end

## The answer in one minute {must|1}
@say
"Each document is a set of small tasks with a state in the database, so nothing is lost. A small model says what it is, and a larger one fills a fixed form from text and picture and says where each value stands. Then code checks: sums, tax, known supplier, double numbers. From these signs, we calculate how probable a mistake is. If that probability times the amount is worth more than a minute of a person, somebody looks and sees the value next to the place on the page. Each correction is a new test case. The model costs $1,200 a day, the people much more, so quality is the best way to save."
@end

## Requirements {must|2}
| Requirement | Target | What it decides |
|---|---|---|
| Load | 2 million pages a day, 56 per second in ten hours | Queue, workers that grow |
| Ready | 95% within 30 minutes, urgent ones in 2 | Two queues |
| Wrong amounts that nobody sees | Under 1 in 10,000 invoices | Checks by code, people |
| Without a person | 92% of the pages | Good reading, good "how sure" |
| Nothing lost | Every page has an end state | State per page |
| Explain | Each value shows its place for 7 years | Place on the page is stored |

## How big is it? {must|3}
```text file="Pages, model and people"
2 million a day = 23 per second. In ten hours: 56 per second
Model: 2 million x (1,500 in + 400 out)        = $540 + $664 = $1,204 a day
People: 8% x 2 million x 1 minute              = 2,670 hours a day = about 330 people
At $4 an hour                                  = $10,700 a day
```
```text file="What is worth more?"
A model that costs twice as much               + $1,204 a day
People see 6% and not 8%                       - $2,670 a day
```
**So what?** Never save on the model here. Also, half of the model work can use the batch price at night, because most documents can wait some hours.

## Architecture {must|5}
@flow The pipeline. Click a box for the reason, the alternative and the trap.
col: i|Input|email, scan, upload|bx|Stores the original. It never changes.|You can always start again.|Only keep the result.|A mistake cannot be found later.
col: s|Split|pages, kind|b|One scan can have five invoices. A small model finds where each begins.|Each kind has its own form.|One file is one document.|Two invoices become one.
col: x|Extract|fixed form|t|Text and picture to the model. Each value with its place.|Can be checked.|Free text.|Nobody can use it.
col: c|Checks|code|r|Sums, tax, known supplier, double.|Finds most mistakes for free.|A second model only.|Two models make the same mistake.
col: d|Decide|risk x amount|a|Goes on alone or to a person.|People see only what is worth it.|One limit for all.|Small ones cost time, large ones slip through.
col: o|Database|supplier + number|t|Each invoice once.|-|-|- ;; h|Person|sees value and place|b|One click for right, or types the right value.|5 to 60 seconds.|Shows the complete page.|They must search.
edge: i>s, s>x, x>c, c>d, d>o, d>h, h>x_:new examples
@end

## One invoice, start to finish {must|4}
```json file="What the model gives"
{
  "kind": "invoice",
  "supplier": {"value": "Kiran Papers", "page": 1, "place": [60, 80, 310, 112]},
  "number":   {"value": "KP-2207",  "page": 1, "place": [420, 80, 520, 100]},
  "date":     {"value": "2026-12-12", "page": 1, "place": [420, 105, 520, 125]},
  "lines": [
    {"text": "Paper A4, 200 boxes", "amount": 36000},
    {"text": "Delivery", "amount": 1000}
  ],
  "tax":   {"value": 6660,  "page": 2, "place": [400, 610, 480, 630]},
  "total": {"value": 48660, "page": 2, "place": [400, 640, 480, 662]}
}
```
| Check by code | Result |
|---|---|
| Lines: 36,000 + 1,000 = 37,000 | Fine |
| Tax 18% of 37,000 = 6,660 | Fine |
| 37,000 + 6,660 = 43,660, but total says 48,660 | **Wrong** |
| Is "48,660" in the text of the page? | No. The text has "43,660" |
| Supplier is known, number is new | Fine |

A 3 was read as an 8. The sum found it, and the text of the page shows the right value. Code repairs it, marks "repaired", and the invoice goes on. No person was needed.

## Deep dive: how sure are we? {must|5}
**The problem.** 2 million results, and about 3% have a mistake. Which ones?

| Sign | How strong is it? |
|---|---|
| Sums do not fit | Very strong |
| The value is not in the text of the page | Strong |
| Two ways of reading give different values | Strong |
| New supplier, unknown layout | Medium |
| Bad scan | Medium |
| The model says "0.95" | Weak |

A small, simple model (not an LLM) learns from 50,000 old pages: with these signs, how often was the result wrong? It gives one number, such as 0.4%.

```text file="Is the number itself right? Check each month"
It said          Pages      Really wrong      Verdict
under 0.1%      1,500,000       0.08%          fine
0.1 to 1%         340,000       0.7%           fine
1 to 10%          120,000       4.9%           fine
over 10%           40,000       31%            fine. If it were 5%, people would work for nothing
```
**Now the rule:** a person looks when *probability of a mistake × amount* is more than the cost of a look.

```text file="Three invoices. One look costs 6 rupees"
Amount 500,         mistake 1%       expected damage 5 rupees        goes on
Amount 43,660,      mistake 0.01%    expected damage 4 rupees        goes on (after the repair, all signs agree)
Amount 5,000,000,   mistake 0.01%    expected damage 500 rupees      person
```

@live The interviewer pushes on the misses
I: What about the wrong ones that go through?
Y: Every day, 500 finished pages are chosen by chance and checked by a person, although all signs were green. This gives the real number of hidden mistakes in any field. Wrong amounts are only about a tenth of them, because the sums protect them. If it goes from 0.08% to 0.2%, something has changed. Often it is a supplier with a new layout.
I: 500 pages with 0.08%? You will find nothing on most days.
Y: Right, 0.4 per day. That is too few to see a change quickly. So I look at the month: 15,000 pages, 12 mistakes expected. And for quick alarms, I use other signs: how many sums do not fit, how many repairs per supplier. They react within an hour.
N: The interviewer caught a weak point, and the candidate calculated it and found a second way. That is exactly how a strong round looks.
@end

## Deep dive: a pipeline that loses nothing {must|4}
```text file="The state of a document"
document  d-5512     3 pages     state: extracting
  page 1  read ok     extracted ok
  page 2  read ok     extracted ok
  page 3  read ok     extracting, try 2, worker 14 until 03:12
```
- **Each step can be repeated.** The result of each step is stored with the version of the program that made it. The same page and the same version give the same row, never a second one.
- **A worker has a page for 2 minutes.** If it does not answer, another one takes it.
- **The document waits for all pages.** Only then are the sums checked, because the total is often on the last page.
- **Paid once.** The key "supplier + number" is unique in the database. If the same invoice comes by email *and* by post, the second one becomes "double", with a link to the first.

**When a mistake is found later.** In January, you find that dates of one supplier were read as month and day, not day and month. Because originals and versions are stored, you can ask: "all documents of this supplier, made with version 7", and run only these again. Without versions, you would have to do all 60 million pages of the month.

@live The interviewer pushes on the peak
I: On the last day of the month, 8 million pages come.
Y: Four times as many. With 56 per second, that is 40 hours. So: more workers, the model service can give us more at night, and an order: invoices with an end date first, old contracts last. I tell the departments in the morning when their documents will be ready. We know this peak a year before, so we can test it in the month before.
I: One supplier sends a file with 20,000 pages.
Y: It would block the queue for everybody. So each supplier has its own row, and the pages of one file are only a part of the work at each moment. Same idea as fair queues in [case 11](#case-api).
N: A known date for the peak, and a fair order. Calm and practical.
@end

## Deep dive: people as part of the machine {must|3}
| Bad screen | Good screen |
|---|---|
| "Please check this invoice" | "Is the total 43,660?" with the cut of the page next to it |
| All 14 fields | Only the 2 unclear ones |
| Free text | One key for "right", or type the value |
| 60 seconds | 8 seconds |

A good screen saves more than a good model: from 60 to 20 seconds on average is a third of the people.

**Corrections are gold.** Each one is a page where the machine was wrong. Every week, they are sorted by supplier and field. "Supplier Mehta: date wrong in 40%." Then one example of Mehta's layout goes into the prompt for this supplier, and the mistake is gone the next day, without training.

**But people make mistakes too,** about 1 in 100. So 2% of their work is checked by a second person, and known pages are mixed in.

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| Model service down for an hour | 80,000 to 200,000 pages wait | Nothing is lost, work through it later, urgent first |
| One page crashes the program | It would be tried forever | After three tries: separate list, a person looks |
| New layout of a large supplier | Many unclear cases | Alarm per supplier, add an example |
| A bad release | Many wrong results | 5% first, both versions compared, run again by version |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: invoice reader v1"
 1.  OCR text goes to the LLM: "Extract all important data." The answer is free text.
 2.  The model gives a confidence. Above 0.9, the invoice is paid.
 3.  One script processes the files of the day, one after the other, at night.
 4.  After processing, the original is deleted to save space.
 5.  A second LLM checks the result of the first.
 6.  If a page cannot be read, it is left out, and the rest is processed.
 7.  People see the complete document and check all fields.
 8.  Accuracy: 98% of all fields are right.
```
@q Line 1: what is lost before the model sees it?
The layout. And free text cannot be checked by code. Use the picture too, and a fixed form with places.
@end
@q Line 2: what does the model say for a wrong number?
0.95, like always. Use signs that you can measure.
@end
@q Line 3: what happens at file 40,000?
A crash, and nobody knows what was done. Small tasks with states. And one after the other: 2 million × 3 seconds are 69 days.
@end
@q Line 4: a supplier complains in March. What do you show?
Nothing. The original must stay.
@end
@q Line 5: is that useless?
It helps a little, but both make similar mistakes. Sums and known data are better and free.
@end
@q Line 6: which contract is dangerous?
The one where page 7 with the end date is missing, and it looks complete. **Silent holes are worse than errors.**
@end
@q Line 7: how many people do you need?
Many more. Show only the unclear fields, with the place.
@end
@q Line 8: an invoice has 14 fields. How many invoices are completely right?
0.98 to the power of 14 is 75%. One in four has a mistake. Measure documents, and amounts separately.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Result | Fixed form, each value with its place | Code and people can check it | - |
| How sure | Measured signs, not the model's word | It is right when tested | - |
| Who looks | Risk × amount against the cost of a look | People are the largest cost | Costs change |
| Work | Small tasks with state and version | Nothing lost, can be repeated | - |
| Model | The better one | $1,200 against $10,700 | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | What happens with the data | "Which results may go through alone?" |
| 6 to 13 | $1,200 model, $10,700 people | "Quality is the best way to save" |
| 13 to 20 | One invoice with checks | "An invoice contains its own proof" |
| 20 to 32 | How sure, risk × amount | "I do not believe what the model says about itself" |
| 32 to 45 | States, releases, decision log | "Silent holes are worse than errors" |

## Follow-up questions {extra|3}
@q Contracts have no sums. How do you check them?
By other rules: the end date is after the start date, both parties are named, each found clause has its exact words on the page. And two readings with different prompts are compared. The share for people is higher, maybe 25%, and that is right, because one contract is worth much more than one invoice.
@end
@q Would you train your own model?
After a year, you have hundreds of thousands of corrected pages. Then a small own model for the ten most frequent kinds can be cheaper and better. For rare kinds, the large general model stays. Start without training.
@end
@q A new kind of document arrives tomorrow. What must be done?
Write the form with its fields, five examples, and the rules for checks. In the first weeks, a person sees all of them. When the "how sure" value is right for this kind, more go alone. A new kind is a day of work, not a project.
@end
@q The documents are private. What do you do?
Own area per customer, encryption, no text in logs, and people see only the cut with the unclear field, not the complete page. For some data, the model must run in our own data center.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | OCR and LLM | A pipeline with states | Asks what the data is used for, designs from the end |
| Checks | A second model | Sums and rules in code | Probability that is tested itself |
| People | "They check" | Only unclear cases | Risk × amount, a screen for 8 seconds |
| Change | Release | Test with old pages | Run again by version, look only at differences |

@keys Remember these five
- Design from the end: which results may go through alone?
- Documents contain their own proof. Let code check sums and known data.
- Never ask the model how sure it is. Measure signs, and test the number.
- A person looks when risk × amount is more than the look costs.
- A silent hole is worse than an error.
@end

@refs
1. Guo et al., "On Calibration of Modern Neural Networks", ICML 2017. The authors show that modern networks are often too sure: of the answers with "90% sure", clearly fewer than 90% are right. They also show simple ways to repair the number. What it means for you: test the "how sure" value before you let it decide about money. [Paper](https://arxiv.org/abs/1706.04599)
2. The sources for queues, repeated tasks and unique keys are on the page [Queues, retries and failures](#queues-failures).
@end
