group: Concepts: using models
title: Hallucination and uncertainty
lead: Why models invent things with full confidence, how to notice it, and why "just tell it not to" does not work.
---
## The question behind this page
A lawyer asks for court decisions. The model gives six, with names, numbers and dates. None of them exists. This has really happened, and it will be asked in every interview: "How do you reduce hallucinations?" A list of tricks is not enough. You must know where they come from, because each source needs another protection.

@html
<div id="lvUI"></div>
@end

## Why it happens {must}
A model writes what is *likely*. A true sentence and a well-made false one can be equally likely.

```text file="Where the model stands on firm ground, and where not"
"The capital of France is ___"                    seen 100,000 times       -> right
"The capital of Burkina Faso is ___"              seen 3,000 times         -> mostly right
"The birthday of our mayor in 1974 was ___"       seen once or never       -> a date that looks good
```
In all three cases, the model produces a fluent answer. Nothing in the text shows the difference.

There are four sources:

| Source | What happens | Protection |
|---|---|---|
| **Rare facts** | It never learned it, or saw it once | Give it the text, by [search](#hybrid-search) |
| **Old facts** | It was true two years ago | Search, and the date in the prompt |
| **Rewarded guessing** | In training and in tests, a guess can win a point, and "I do not know" never does | Reward honesty in training, allow it in the prompt |
| **The question itself** | "Why did Einstein win the Nobel Prize for relativity?" contains a false claim (it was for the photoelectric effect) | Let it check the claims in the question first |

The third one explains why the problem does not simply disappear with larger models. Imagine an exam in which a wrong answer costs nothing. Every student would fill all fields. Models are trained and compared with such exams.

@live The interviewer pushes on the cause
I: So the next model has no hallucinations?
Y: It will have fewer for common facts, because it knows more. But there will always be facts that stand in the training text once or never. For them, the model must either know that it does not know, or invent. The first is a question of training and of our tests.
I: Can you measure with your test if it guesses?
Y: Yes. I give three results and not two: right, wrong, "I do not know". And I give points like in an exam with penalties: right +1, "do not know" 0, wrong −2. Then a model that guesses falls behind. With normal accuracy, it would win.
I: Why minus 2?
Y: It comes from the damage. If a wrong answer costs twice as much as a right one brings, the model should answer only if it is more than two thirds sure. 2 divided by 3. For medicine I would take minus 9, so it needs 90%.
N: The penalty and the needed confidence are connected by a simple formula. This is an answer that people remember.
@end

## What happens inside: a fluent machine with gaps {must}
It helps to see how a false sentence is built, token by token. Question: "Which judge decided the case Miller against the city in 1987?" The model has no memory of it.

```text file="The chances at each step (example)"
"The case was decided by Judge"      each word 90% and more: this is how such sentences go
next: a first name                   Robert 9%, William 8%, John 8%, ...     1,000 possible names, nobody stands out
it must choose                       "William"
next: a family name                  after "Judge William": Harris 6%, Clark 5%, ...
result                               "Judge William Harris", in 1987, with a perfect sentence around it
```
Two things can be seen. First: **the uncertainty is visible inside, and invisible in the text.** At "William", the best choice had 9%. The reader sees only the name. Second: **once the first false word is written, the rest follows.** The model now has "William" in its text and continues in a way that fits. It does not go back. This is called a snowball: later sentences defend the first mistake with invented details.

So the best moment to stop a hallucination is *before* the first false word. That is why "search first, then write" is stronger than "write, then check".

**Can the model know that it does not know?** Partly, yes. When researchers look at the numbers inside, they can often predict if an answer will be wrong, better than the model says it itself. The information is there, but normal training does not teach the model to use it. Training with questions that the model cannot answer, and with "I do not know" as the right answer for exactly these, improves this clearly.

## Two kinds, and they need different tests {must}
| | Against the source | Against the world |
|---|---|---|
| Example | The document says 7 days, the answer says 14 | "The Eiffel Tower is in Lyon" |
| Name | Not faithful | Not factual |
| How you check | Compare each sentence with the given text | You need a trusted source |
| Where it matters | Search assistants, summaries | Open questions |

The first kind is much easier to find, because you have the text. This is a strong reason for giving the model sources: not only does it make fewer mistakes, you can also *check* them.

## How sure is the model? {must}
There are three ways to ask.

**1. Ask it.** "How sure are you, from 0 to 100?" Models often say 90 or 95, for everything. It is cheap and weak.

**2. Look at the chances of the tokens.** If the model gave 30% to the chosen word, it was unsure. The problem: it can be unsure about the *wording* and sure about the fact. "Paris" and "It is Paris" share the chance.

**3. Ask several times and compare the meaning.** If it knows the fact, all answers say the same. If it invents, each one is different.

```text file="The same question 5 times: 'When was the bridge in our town opened?'"
Knows it     1932 / in 1932 / It was opened in 1932 / 1932 / 1932              one meaning     -> believe it
Invents      1928 / 1934 / 1931 / in the 1950s / 1934                           four meanings   -> do not
```
This is called **semantic entropy**: count the meanings and not the words. It costs five answers, so use it where a mistake is expensive.

**Its limit:** if the model has learned something *wrong*, it says it five times in the same way. Agreement shows confidence and not truth.

### Teach a model to say "I do not know"
The behavior can be trained, and the method is simple enough for an interview:

@steps
1. **Find out what this model knows.** Ask 10,000 questions with known answers, ten times each.
2. **Sort them.** 9 or 10 times right: it knows. 0 to 2 times: it does not. The middle is unclear.
3. **Write the training answers accordingly.** For the known ones: the answer. For the unknown ones: "I am not sure. You can check it at ...". The *same kind* of questions must be in both groups, or it learns "all questions about sport → I do not know".
4. **Train** with a mix, and test with other questions.
@end

```text file="Before and after (example)"
                         Right      "I do not know"      Wrong
Before                    62%              3%              35%
After                     59%             29%              12%
```
It lost 3 points of right answers, and 23 points of wrong ones became honest ones. With +1, 0 and −2 points, that is a change from −8 to +35. The important detail is step 1: the examples must come from *this* model. If you take them from another one, you teach it to deny things that it knows, or to state things that it does not.

### Calibration
A model is **calibrated** if "80% sure" is right in 80% of the cases.

```text file="1,000 answers, sorted by what the model said"
It said         Number      Right in reality
90 to 100%       620             81%         too confident
70 to 90%        240             64%
50 to 70%        140             49%
```
You can correct this with your own data: "when it says 95, treat it as 81". The correction holds only for this model, this prompt and this kind of question.

@live The interviewer wants a decision
I: You have a number for the confidence now. What do you do with it?
Y: I use it to choose between three ways. Above a high limit: answer. In the middle: answer with a mark, or search again. Below: "I do not know", or a person. The limits come from the costs of a mistake.
I: How do you choose them?
Y: With a curve. I sort 1,000 tested answers by confidence. If I answer only the best 70%, how many of them are wrong? Perhaps 3%. If I answer all: 14%. I show this curve to the product team, and they choose a point: "3% wrong and 30% without an answer" or something else. That is a business decision.
I: They want 0% wrong and 100% answered.
Y: Then I show that this point is not on the curve. It moves only if the search or the model gets better.
N: The curve of "how many do we answer" against "how many are wrong" turns an endless discussion into one choice.
@end

### Build the uncertainty check, step by step
@steps
1. **Ask 5 times** with a temperature near 1, in one request with 5 answers. The question is read only once.
2. **Take only the claim.** From "It was opened in 1932 by the mayor", keep "opened: 1932". Otherwise you compare styles.
3. **Compare the meanings.** For short facts: normalize ("in 1932" = "1932"). For sentences: a small model answers "Do both say the same?".
4. **Count.** 5 of 5 the same: high. 3 of 5: medium. All different: low.
5. **Connect it with real results.** On 500 questions with known answers: how often is "5 of 5" right? This table makes the signal useful.
@end

```text file="The table from step 5 (example)"
Agreement       Share of questions       Right        What we do
5 of 5                 58%                95%         answer
4 of 5                 17%                81%         answer, with the source
3 of 5                 12%                62%         search again with other words
less                   13%                34%         "I am not sure" + offer a person
```
Price: about 5 times the output tokens, and the input only once. For a short fact, that is a tenth of a cent. For a report with 60 claims, you do it only for the numbers and names.

## Protection in the right order {must}
@flow Each step stops a part of the mistakes. Click a box.
col: a|Give sources|search|b|The strongest step. The model reads and does not remember.
col: b|Allow "no"|in the prompt|t|"If it is not in the text, say so." Plus examples in which this is the right answer.
col: c|Show places|quote, number|a|Each sentence names its source. A quote can be checked by code.
col: d|Check|each sentence|r|A small model asks: does the source say this? If not, remove the sentence.
col: e|Tools for facts|database, code|bx|Numbers, dates, prices and calculations never come from the model.
edge: a>b, b>c, c>d, e>d_:also checked
@end

```text file="What each step brings (example, 500 questions, share of answers with a mistake)"
Model alone                         27%
+ search                             9%
+ "I do not know" allowed            6%      but 8% of the questions now get no answer
+ quotes, checked by code            4%
+ check of each sentence             2%
```
It never reaches 0. So for the last 2%, you need a design in which a mistake is not a catastrophe: a person signs, the action can be undone, the source is one click away.

### Check a long answer, claim by claim
"Check each sentence" is easy to say. For a real answer it is done like this:

```text file="An answer and its check"
Answer     "Refunds take 5 to 7 days after we receive the parcel. For cash orders, you get a voucher.
            You can also choose a bank transfer in the app."

Claims                                                   Source              Result
1  refunds take 5 to 7 days                              policy/refunds#3    supported
2  the time begins when the parcel is received           policy/refunds#3    supported
3  cash orders get a voucher                             policy/cash#1       CONTRADICTED: "voucher or bank transfer"
4  bank transfer can be chosen in the app                -                   NOT FOUND

Shown      "Refunds take 5 to 7 days after we receive the parcel [1]. For cash orders, you can get a voucher
            or a bank transfer [2]."
```
Note three different results: *supported*, *contradicted* and *not found*. They need different reactions. "Contradicted" is an error to repair. "Not found" can be true, so remove it or mark it. And sentence 2 contained two claims. If you check whole sentences, half-true ones pass.

The checker also makes mistakes. Test it with 200 claims that people have judged. In practice, it misses mostly small words: "after receiving" against "after sending", "up to" against "at least". So numbers, dates and such words are also compared by code.

@live The interviewer pushes on numbers
I: Your system has 2% wrong answers. The client demands proof that it is under 1%.
Y: Then I first calculate how many answers I need. To show 1% with some certainty, 300 checked answers without a single mistake are the minimum: the rule is 3 divided by the number. With mistakes in it, I need more, about 1,500. So this is some days of work for people. I would offer that.
I: And how do you get from 2 to 1?
Y: I sort the 2% by source. Say half are wrong numbers. Numbers can be taken from the source by code and not by the model. Then I am near 1%.
I: The client says: just refuse when unsure.
Y: That works too, and it has a price. On my curve, 1% wrong means that about 20% of the questions get no answer. I show both ways and their costs.
N: "3 divided by n" is a small formula with great effect: it shows what a promise of quality really costs.
@end

## What does not work {must}
| Idea | Why not |
|---|---|
| "Do not hallucinate" in the prompt | It does not know that it does |
| Temperature 0 | It then says the same wrong thing each time. Temperature is about variety and not about truth |
| "Are you sure?" | Many models change a *right* answer too, because they think you are unhappy |
| A larger model alone | Fewer mistakes, but better hidden ones |
| Training with your facts | Can make it worse: the model learns to state things that it did not know before |

The last line surprises many. If you fine-tune with facts that are new to the model, it learns the *behavior* "answer with confidence although I do not know it". Use training for behavior, and search for facts.

## Where does the mistake come from in a search assistant? {must}
"The answer is wrong" has four different places, and only one of them is a hallucination in the strict sense:

```text file="100 wrong answers of an assistant with search, looked at one by one (example)"
38   the right text was not among the sources          search      -> chunks, keyword search, reranker
21   the source itself was old or wrong                content     -> owner of the document, dates
17   two rules were mixed                              reading     -> fewer sources, clear borders between them
14   the source was right, the answer adds something   invented    -> check each claim
10   the question was misunderstood                    question    -> ask back
```
So a better model would help with perhaps 30 of 100. And there is a typical pair: 38 + 14. If the right text is missing, the model often does not say "not found". It takes the most similar text and fills the rest. That means: **bad search causes hallucinations.** Teams that see only the last step blame the model.

A quick test shows which side is the problem. Take 50 wrong answers, put the *right* text into the prompt by hand, and ask again. If 40 are right now, repair the search.

## What goes wrong in production {must}
@story An invented incident: the medicine that was not in the list
A hospital assistant answers from a list of medicines. A nurse asks for the dose of a product with a spelling mistake: "Metoprolin". There is no such entry. The search returns the nearest one, "Metoprolol". The model answers with its dose and writes the name as the nurse did. Each step was "helpful".
@end

Nobody had tested what happens if the thing *does not exist*. Now the test set has 100 questions about products, people and rules that do not exist, and the right answer is always: "I cannot find X. Did you mean Y?" In medicine, the name must fit exactly, and that is checked by code.

| What you see | Likely cause | What you do |
|---|---|---|
| Good answers with wrong numbers | The model calculates or remembers them | Numbers only from tools |
| Sources exist, but do not say it | It adds the source after writing | Check each sentence against its source |
| It answers questions about things that do not exist | No such test case | Add them. 10 to 20% of the test set |
| Says "I do not know" too often | The limit is too careful | Look at the curve, choose again |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Facts | From search and tools, not from memory | They can be checked | Common knowledge |
| "I do not know" | Allowed and measured | Else guessing wins | - |
| Measure | Right, wrong, no answer. With a penalty for wrong | Accuracy rewards guessing | - |
| Confidence | Several answers, compared by meaning | Better than asking | It costs too much: a trained small model |

@say
"A model writes what is likely, so for rare facts it writes something that only looks true. And our tests reward guessing. So I give it sources, allow 'I do not know', let it quote, and check each sentence against the source. Numbers come from tools. For uncertainty, I ask several times and compare the meaning, but that shows confidence and not truth. I measure right, wrong and not answered, and the business chooses the point on the curve. It never gets to zero, so the design must survive a mistake."
@end

### Research and sources
@refs
1. Kalai et al., "Why Language Models Hallucinate", 2025. The authors, most of them from OpenAI, argue with mathematics that some mistakes are natural for facts that appear rarely in the training text, and that common tests keep the problem alive, because they give points for guessing and none for honesty. [Paper](https://arxiv.org/abs/2509.04664)
2. Farquhar et al., "Detecting hallucinations in large language models using semantic entropy", Nature 2024. The authors sampled several answers, grouped them by meaning, and could predict wrong answers better than with older methods, on several question sets. [Paper](https://www.nature.com/articles/s41586-024-07421-0)
3. Kadavath et al., "Language Models (Mostly) Know What They Know", 2022. Larger models could estimate quite well if their own answer is right, when they were asked in a good form. For new kinds of questions, this was weaker. [Paper](https://arxiv.org/abs/2207.05221)
4. Gekhman et al., "Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations?", EMNLP 2024. Models learned new facts slowly in fine-tuning, and the more of them they learned, the more they invented elsewhere. [Paper](https://arxiv.org/abs/2405.05904)
@end

## Spot the mistake {must}
@q "We set the temperature to 0, so it is factual now."
It is only the same each time. The most likely answer can be wrong.
@end
@q "Five of five answers agree, so it is true."
The model is confident. A wrong belief is repeated five times too.
@end
@q "The new model has 85% accuracy and the old one 82%, so it invents less."
Not known. The new one may answer everything and be wrong in 15%. The old one may say "I do not know" in 12% and be wrong in only 6%.
@end

## Check yourself {extra}
@q Right gives +1, wrong −3, no answer 0. How sure must the model be to answer?
The gain must be larger than the loss: p x 1 > (1 − p) x 3. So p > 75%.
@end
@q A summary contains a true fact that is not in the document. Is it a mistake?
For a summary, yes. It is not faithful. The reader believes that it stands in the document. For a general chat it could be fine.
@end
@q You checked 200 answers and found no mistake. Can you promise 0%?
No. With 200 answers and no mistake, the real rate can still be up to about 1.5% (3 / 200). To promise less than 0.1%, you would need 3,000 without a mistake.
@end
@q A user writes: "As you said yesterday, the limit is 50,000." The model never said it. What is the danger?
The model often accepts the claim and continues with it. The false fact came from the *question*. Add test cases with false claims, and let the system check numbers in the question against the source as well.
@end
