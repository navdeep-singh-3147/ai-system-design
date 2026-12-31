group: Concepts: quality
title: Benchmarks and metrics
lead: What MMLU, SWE-bench, BLEU or an Elo score really measure, why a model with better points can be worse for you, and how to read a table of results without being fooled.
---
## The question behind this page
Your manager shows a table: "Model B has 91.2, our model has 89.8. Why do we not switch?" You need three minutes to explain what these numbers say. In interviews, the question is: "Which metrics would you use, and what is wrong with them?"

How to build your *own* test is on [Evaluation](#evaluation).

@html
<div id="lvUI"></div>
@end

## Metrics for text {must}
| Metric | How it works | Good for | Fails when |
|---|---|---|---|
| **Exact match** | Same text or same result | Numbers, classes, SQL results | "7 days" and "one week" |
| **F1 over words** | How many words are shared, in both directions | Short answers | The word "not" is missing |
| **BLEU** | Shared word groups, seen from the *answer*. "How much of what I wrote is in the reference?" | Translation, comparing versions of one system | Other words, same meaning |
| **ROUGE** | Shared word groups, seen from the *reference*. "How much of the reference did I cover?" | Summaries, roughly | A text that copies everything gets good points |
| **BERTScore** | Compares meanings with embeddings | Free text | Wrong numbers look similar |
| **Perplexity** | How surprised is the model by a text? | Pretraining | Says nothing about usefulness |
| **Pass rate** | Do the tests pass? | Code, agents | Weak tests |
| **A model as judge** | Judges by written rules | Open answers | Needs its own test |

```text file="Why shared words can fool you"
Reference    "The refund is possible within 7 days."
Answer A     "You can get your money back during the first week."      almost no shared words, right
Answer B     "The refund is not possible within 7 days."               all 7 words of the reference are there, WRONG
```
BLEU and ROUGE prefer answer B. So today they are used for quick comparisons only, and never as the reason for a release.

All metrics in this table except the last two need a **reference**: a right text to compare with. For search assistants and agents, there are better ones, also without a reference. They have their own pages: [RAG metrics](#rag-metrics) and [Agent metrics](#agent-metrics).

### BLEU and ROUGE, calculated once
```text file="Reference (7 words):  'the refund is possible within 7 days'"
Answer B:  "the refund is not possible within 7 days"        (8 words, wrong!)

Single words   of my 8 words, 7 are in the reference                          7/8 = 88%
Pairs          the-refund, refund-is, possible-within, within-7, 7-days       5/7 = 71%
Threes         the-refund-is, possible-within-7, within-7-days                3/6 = 50%
BLEU (up to three words)  = third root of (0.88 x 0.71 x 0.50)                = 68 points. "Very good"

ROUGE-1        of the 7 words of the reference, I covered                     7/7 = 100%

Answer A:  "you can get your money back during the first week"
BLEU = 0. ROUGE-1: only "the" fits                                            1/7 = 14%
```
So the wrong answer gets 68 points, and the right one 0. This is not a strange exception. Every time when one small word turns the meaning ("not", "without", "up to"), word counting is blind.

Where these numbers are still useful: many translations, always the same system, only to see if something *broke*. If BLEU falls from 41 to 12 over night, you do not need to ask why it matters.

## The well-known tests {must}
| Name | What it asks | What to know about it |
|---|---|---|
| **MMLU** | 14,000 questions with four choices, from 57 subjects | Best models are above 90%. It hardly separates them any more, and some questions have wrong answers |
| **GPQA** | Very hard questions in science, written by experts | Only 448 questions, 198 in the hardest set. So differences of 3 points mean little |
| **GSM8K, MATH, AIME** | School math up to competitions | Known on the internet, so they may be in the training data |
| **HumanEval** | 164 small functions with tests | Too easy today |
| **SWE-bench** | Repair a real error in a real code project | Close to real work. The *harness* matters as much as the model |
| **IFEval** | Instructions that can be checked: "exactly three paragraphs" | Measures obedience and not quality |
| **Arena (Elo)** | People compare two unknown models with their own questions | Measures what people *like*: length, style, tone |
| **MTEB** | Embeddings on many tasks | Look at the part that fits: search, your language |
| **τ-bench** | An agent with tools and rules talks to a simulated customer | Repeats each task and asks: does it work *every* time? |

New tests appear all the time, because the old ones become too easy. So learn how to *judge a test*, and not all names.

@live The interviewer asks you to read a table
I: Model B has 91.2 on a test with 500 questions, ours has 89.8. Is B better?
Y: 1.4 points of 500 questions are 7 questions. With 500 questions, the uncertainty for one model is about 2.5 points in each direction. So this difference can easily be chance. I would look at the questions one by one: B wins 20 and loses 13 is not a clear result.
I: And with 14,000 questions?
Y: Then the uncertainty is about half a point, and 1.4 is probably real. But the next question is: real for *what*? If the test is about university subjects and we answer support questions, it says little.
I: What would you do?
Y: I take 200 of our own real questions and compare both models with their best prompts, by case. In one day I know more than from all public tables.
N: First chance, then relevance, then the own test. This order fits every benchmark question.
@end

### How to calculate if a difference is real
You need two small tools. Both fit on a napkin.

**Tool 1: the uncertainty of one score.** Roughly ± 2 × √(p × (1 − p) / n).

```text file="How exact is a score? (calculated)"
Questions        Score        Real value is probably between
   50             90%              82 and 98%
  200             80%              74.5 and 85.5%
  500             90%              87.4 and 92.6%
1,000             80%              77.5 and 82.5%
5,000             90%              89.2 and 90.8%
```
**Tool 2: compare question by question.** Look only at the questions where the two models differ. If both are equally good, wins and losses are like throwing a coin.

```text file="Could it be chance? (calculated)"
B wins    B loses       Chance that a coin does this or more       My reading
  14          8                    29%                             nothing proven
  20         13                    30%                             nothing proven
  30         14                     2%                             probably real
  12          1                     0.3%                           real
  20          2                     0.01%                          real
```
Look at lines 2 and 4. In line 2, the models differ in 33 questions, and the result means nothing, because so many go in both directions. In line 4, they differ in only 13, and it is clear. A change that repairs 12 and breaks 1 is a good change, even if the total rises only from 80 to 85.5 in 200 questions.

**A third trap: many comparisons.** If you test 20 prompts that are all equally good, one of them will look "better with 95% certainty" by luck. So choose with one set and confirm with another.

## Elo: a score from comparisons {must}
In an arena, people see two answers from unknown models and choose. From many such games, each model gets a score, as in chess.

```text file="What a difference means"
Difference     The better one wins in
  20 points          53%
  50                 57%
 100                 64%
 200                 76%
```
So "20 points better" means: in 100 comparisons, 53 to 47. Almost nobody would notice it.

What pulls these scores in a wrong direction: people like longer answers, lists, and a friendly tone. Easy questions are over-represented. And a company can test many hidden versions and publish only the best one.

### How Elo moves after one game
```text file="Model A has 1,500, model B has 1,400"
Expected: A wins in 1 / (1 + 10^((1400 - 1500) / 400))     = 64%
A wins    -> A gets 16 x (1 - 0.64) = +5.8      B loses 5.8       little news
B wins    -> B gets 16 x (1 - 0.36) = +10.2     A loses 10.2      a surprise counts more
```
After thousands of games, the numbers stand still. Modern arenas calculate all games at once and also give an uncertainty, for example 1,462 ± 6. If two models overlap in this range, they share a place. And there is one more trick to know: "**style control**". The effect of length, lists and bold text is calculated out. The order of the models then changes clearly. That shows how much of the normal score is style.

## Four ways in which points lie {must}
@steps
1. **The questions were in the training data (contamination).** The model remembers the answer. Sign: it is much worse on a new version of the same test. In one study with fresh school-math questions, several model families were clearly worse than on the known ones, while the strongest models lost hardly anything.
2. **Trained for the test.** If all companies optimize one number, it stops being a good number. This is **Goodhart's law**: when a measure becomes a goal, it is no longer a good measure.
3. **Different conditions.** One result is with 32 tries and the best one chosen, the other with one try. Or 5 examples in the prompt against none. Read the small text.
4. **The average hides a group.** 90% in total can be 95% in English and 60% in Hindi.
@end

```text file="The same model, 'a score of 82% on MATH' (example)"
One try, no tools                 71%
One try, long thinking            78%
64 tries, vote                    82%      <- this one is in the headline
Cost of this result               64 times more for each question
```

@live The interviewer pushes on contamination
I: How do you find out if your model has seen the test?
Y: Three checks. First, I search for long word groups of the questions in the training data, if I have it. Second, I change things that do not matter: other names, other numbers, another order of the choices. If the result falls a lot, it has remembered and not solved. Third, I give the first half of a question and see if the model completes it word by word.
I: The model is from another company. You do not have its data.
Y: Then I use the second and third check, and questions that were written after its training. Also our own questions, which were never on the internet.
N: Three methods, each with what it needs. "We check for contamination" alone would not have been enough.
@end

### Read a real-looking table together
```text file="From an announcement (invented)"
                       Our new model      Model X      Model Y
MMLU                        92.1             91.4         90.8
GPQA (hardest set)          81.3 *           78.9         79.2
SWE-bench                   71.0 **          68.4         63.1
Arena                       1,462            1,455        1,449
*  with 32 tries and vote       ** with our own harness, best of 3
```
Go line by line, as in an interview:

@steps
1. **MMLU:** 14,000 questions, so ± 0.5 points. 92.1 against 91.4 is just real. But over 90%, a part of the remaining mistakes are wrong questions. It says: all three know school and university facts.
2. **GPQA, hardest set:** 198 questions, so ± 5.5 points. 81.3 against 78.9 are 5 questions. And one model had 32 tries, the others perhaps one. This line says nothing.
3. **SWE-bench:** another harness and three tries. A part of the 2.6 points comes from the program around the model and not from the model.
4. **Arena:** 7 points of Elo are 51 to 49. Nobody can feel this.
5. **What is missing?** Price, speed, language, and the date of the tests.
@end

So the honest summary of this table: "All three are in the same class. Test them on our own cases." That takes 60 seconds, and it impresses more than knowing the numbers by heart.

## Test agents: once is not enough {must}
An agent that solves a task in 80% of the tries sounds good. But a company needs: *each* of eight customers with the same problem gets help.

```text file="The same agent, asked again and again"
Works in 1 of 1 tries        80%
Works in 4 of 4              0.8^4 = 41%
Works in 8 of 8              0.8^8 = 17%        if the tries are independent
```
So ask for two numbers: how often does it work, and how often does it work *every time*. For more on tests for agents, see [Evaluation](#evaluation).

## How SWE-bench works, and what an agent score contains {must}
Agent tests are the ones people quote most today, so know one of them in detail.

@steps
1. **Take a real project** on GitHub and a real problem that people solved there. Go back to the version *before* the repair.
2. **The agent gets the text of the problem** and the complete code. It may search, change files and run programs.
3. **Hidden tests decide.** They come from the real repair. Some tests must change from red to green, and others must stay green.
4. **Points: solved or not.** No half points.
@end

```text file="Why two teams get different results with the same model (example)"
Model with a simple loop: read, edit, run                    52%
+ a good search in the code                                  58%
+ tests are run by itself after each change                  63%
+ 3 tries, choose the one that passes its own tests          69%
```
So "model A has 69%" is a sentence about a *system*. If you compare models, use the same harness for all. If you compare products, use the complete products.

**Its weaknesses:** the projects are public, so the model may have seen the repair in training. Some hidden tests demand a detail that does not stand in the problem. And a green test does not say if the code is good. That is why a checked subset exists, and why newer tests take problems from *after* the training date.

@live The interviewer asks you to build a small benchmark
I: Build a test for our customer support agent. You have one week.
Y: 60 real cases from last month: 30 normal, 20 difficult, 10 where the right answer is "no" or "ask a person". For each, I write the final state: which order is changed, which must not be touched. A copy of our systems with fixed data, so that each run begins the same. A second model plays the customer.
I: Why only 60?
Y: Because each case must be right, and I run each one five times. 300 conversations tell me more than 300 half-checked cases with one run each. And 60 I can read.
I: How do you know that the simulated customer is realistic?
Y: I read 20 conversations. Typical mistakes: it is too polite, it says everything in the first message, and it gives up its goal too early. I write this into its instructions: "You are in a hurry. Do not tell your order number until you are asked."
N: Small, checked, repeated, and the simulated customer is tested as well.
@end

## What goes wrong in production {must}
@story An invented incident: the switch that everybody wanted
A team changes its model, because the new one is 6 points better in a well-known coding test. In the first week, their assistant for SQL gets more complaints. The new model writes excellent Python, but it uses functions that their old database does not have. The public test has no SQL.
@end

They now have a page called "What we need", with six abilities and 50 cases for each. A public test is only used to *choose three candidates*. The own test decides.

| What you see | Likely cause | What you do |
|---|---|---|
| Great table, bad product | The test measures something else | Own cases |
| The score changes by 2 points each run | Too few cases, temperature | More cases, several tries, show the uncertainty |
| Every new version is a little better, users see nothing | You optimize the test | New cases from real use each month |
| BLEU falls, people like it more | Other words, better text | Stop using BLEU for this |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Public tests | To choose candidates | Cheap and known | Never to decide |
| Decision | Own cases, compared one by one | Your work is not in public tests | - |
| Metric | The simplest that catches your real mistakes | People must understand it | A new kind of mistake |
| Report | Result, number of cases, uncertainty, conditions, cost | Else nobody can compare | - |

@say
"I use public benchmarks to choose two or three candidates and my own cases to decide. When I see a score, I ask four questions: how many questions, so is it more than chance? Could they be in the training data? Which conditions: one try or 64? And does it measure what we need? For text, word-based metrics such as BLEU and ROUGE miss the meaning, so I use exact checks where possible and a tested judge for the rest. And for agents, I measure if they work every time and not only once."
@end

### Research and sources
@refs
1. Hendrycks et al., "Measuring Massive Multitask Language Understanding" (MMLU), ICLR 2021. When it appeared, the largest model was only about 20 points better than guessing. [Paper](https://arxiv.org/abs/2009.03300)
2. Jimenez et al., "SWE-bench", ICLR 2024. 2,294 real problems from 12 Python projects. In the first study, the best model solved about 2%. [Paper](https://arxiv.org/abs/2310.06770)
3. Zhang et al., "A Careful Examination of Large Language Model Performance on Grade School Arithmetic", 2024. The authors wrote a new version of a known math test. Several model families were clearly worse on it, a sign that they had seen the old one. The strongest models hardly changed. [Paper](https://arxiv.org/abs/2405.00332)
4. Chiang et al., "Chatbot Arena", ICML 2024. How the comparisons by people are collected and turned into scores. [Paper](https://arxiv.org/abs/2403.04132)
5. Yao et al., "τ-bench", 2024. Agents with tools and company rules. Even good ones solved less than half of the tasks, and much fewer in all of eight tries. [Paper](https://arxiv.org/abs/2406.12045)
@end

## Spot the mistake {must}
@q "Model A: 87.3. Model B: 87.9. B is better."
Without the number of questions and the uncertainty, this says nothing.
@end
@q "Our summary has a ROUGE score of 0.52, so it is good."
Compared with what? And it does not see a wrong number or an invented sentence.
@end
@q "It is number one in the arena, so it is the most intelligent."
It is the one whose answers people liked most, for their questions, in this form.
@end

## Check yourself {extra}
@q An agent works in 95% of the tries. How often does it work ten times in a row?
0.95 to the power of 10 = 60%. This is why 95% is not enough for a daily process.
@end
@q You must choose between three models by Friday. What is your plan?
Monday: 100 real cases with clear results. Tuesday: a good prompt for each model, half a day each. Wednesday: run three times, compare by case. Thursday: read 30 lost cases of each, add price and speed. Friday: decide, with one page of reasons.
@end
@q You compare 12 prompts on 200 questions. The best one has 84%, the present one 80%. Release?
Not yet. With 12 tries, the best one is partly lucky. Take these two and compare them on 300 *new* questions. Expect that the gain becomes smaller, perhaps 2 points.
@end
@q On a public test, a model has 88%. With other names and numbers in the same questions, it has 71%. What does it mean for your use?
A part of the 88% was memory. For your work, 71% is the more honest number, because your questions are new to the model.
@end
