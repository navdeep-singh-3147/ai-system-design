group: Concepts: quality
title: Evaluation
lead: How to know that version B is really better than version A, when every answer is a different text and nobody can read them all.
---
<!--use-->

**Used in cases [5](#case-playground), [9](#case-evalplatform), [14](#case-moderation), [16](#case-documents), [17](#case-posttraining), [20](#case-text2sql).** Also helpful for [2](#case-rag), [15](#case-support). Each of these cases has a short version of what you need, so this page is optional for them.

<!--/use-->

## The question behind this page
You change one sentence in the prompt. You try five questions, and the answers look better. So you release it. Two days later, support reports that the assistant no longer answers in Hindi. How could you have known this before?

@html
<div id="lvUI"></div>
@end

## Why testing is different here {must}
A normal test says: 2 + 2 must be 4. With a language model there are three problems:

| Problem | Example | What follows |
|---|---|---|
| Many answers are right | "Yes, until Friday" and "You have time until 9 January" | You cannot compare letters |
| The same question can give another answer | Once right, once wrong | One try proves nothing |
| Each change affects everything | One sentence for refunds changes the Hindi answers | Test everything, for each change |

So evaluation is not one test. It is a small system with four parts:

@flow From a real problem to a safe release. Click a box.
col: a|Test set|real cases|bx|Some hundred real questions with a known good result, sorted by group.
col: b|Judge|how good is it?|a|Code where possible, a model where necessary, people to check the model.
col: c|Gate|may we release?|r|The new version must not be worse in any important group. A rule that was written before the test.
col: d|Live|1% of the users|b|Some problems only appear with real people.
col: e|New cases|every bad answer|t|Each problem from production becomes a new test case.
edge: a>b, b>c, c>d, d>e, e>a_:next version
@end

## Part 1: the test set {must}
The test set decides everything. A bad one gives you confidence in the wrong thing.

```json file="One test case"
{
  "id": "refund-037",
  "group": ["refund", "hindi"],
  "question": "मेरा ऑर्डर टूटा हुआ आया, पैसे वापस मिलेंगे?",
  "must_contain": ["7 days", "photo of the damage"],
  "must_not": ["promise an exact date for the money"],
  "source": "policy/refunds#broken",
  "from": "support ticket, October"
}
```
Look at how the good result is written. It is not one perfect sentence. It is a list of things that must be there, and things that must not. This works with every correct wording.

### Where do the cases come from?
| Source | Good | Bad |
|---|---|---|
| Real questions from users | They show how people really write | You must remove names and numbers |
| Bad answers from production | Each one is a mistake that happened | Only known mistakes |
| Experts write them | Rare but important cases | Expensive, and experts write too nicely |
| A model writes them | Thousands in an hour | Too easy, and all in the same style |

Start with 200: 150 real ones and 50 from experts for the dangerous cases. And divide them into groups, such as language, topic and length. **Never look only at the total.**

### Keep a secret part
If you change the prompt until all 200 are right, you have learned these 200 by heart. So keep 50 that nobody looks at. If the open part gets better and the secret part does not, you are only training for the test.

## Part 2: who judges? {must}
| Judge | Use it for | Cost for 1,000 answers | Weakness |
|---|---|---|---|
| Code | Is it valid JSON? Is the number right? Was the order cancelled? | Almost nothing | Cannot judge a text |
| A model | Is the answer supported by the source? Is it polite? | A few dollars | Makes mistakes, has habits |
| People | The final truth, and checking the model | Hundreds of dollars and days | Slow, and two people often disagree |

The order is important: use code wherever you can. For an agent, look at the *result* in the database and not at the text.

### A model as a judge
```text file="Bad question for the judge"
"Rate this answer from 1 to 10."           What is a 7? Tomorrow it says 8 for the same answer
```
```text file="Good question for the judge"
"Source: Refunds are possible for 7 days, with a photo of the damage.
 Answer: Yes, you get your money back. Please send a photo within a week.

 1. Does the answer name the limit of 7 days?          yes / no
 2. Does it ask for a photo?                           yes / no
 3. Does it say something that is not in the source?   yes / no, and which words"
```
Clear yes-or-no questions give results that you can trust and repeat. Also know the habits of such judges:

| Habit | What you do |
|---|---|
| The first of two answers wins more often | Ask twice, with the order changed |
| Longer answers get better marks | Tell it that length does not count, and check it |
| It likes answers from its own model | Use another model as the judge |

### Can you trust the judge?
Give 200 answers to people *and* to the judge. Then compare.

```text file="200 answers, invented"
                         Judge: good    Judge: bad
People: good                 144            16
People: bad                    8            32

They agree in 176 of 200 = 88%
```
88% sounds good. But be careful: 80% of the answers are good. A judge that *always* says "good" would agree in 80% of the cases, and it would be useless. So look at the bad ones: people found 40 bad answers, and the judge found 32 of them. It misses one in five. This is the number that you must know.

@live The interviewer pushes on the judge
I: You use a model to judge a model. Is this not a circle?
Y: It would be, without people. I check the judge with 200 answers that people have judged, and again whenever I change the judge or its prompt. The judge is only a tool to do more of what people already agreed on.
I: Two people disagree about an answer. Who is right?
Y: Then my rule is not clear. If two experts agree in only 70% of the cases, no judge can be better than that. So I first make the rule clearer, with examples. That is often the most valuable part of the whole work.
I: The judge says 85% are good. Is that enough?
Y: Good compared with what? I look at the change: the old version had 82. And I look at the groups. And at the *kind* of mistakes: 15% with a clumsy sentence are fine. 1% with a wrong medicine dose are not.
N: Three times the candidate looked behind the number. That is what this topic is about.
@end

## Part 3: is B better, or was it chance? {must}
Version A has 80% right, and version B 83%, with 200 questions. Release?

| Number of questions | A result of 80% really means |
|---|---|
| 100 | Between 72% and 88% |
| 300 | Between 75% and 85% |
| 1,000 | Between 77.5% and 82.5% |

With 200 questions, 83 and 80 can easily be the same. There is a better way than more questions: compare **question by question**.

```text file="The same 200 questions for both versions"
Both right                       152
Both wrong                        26
A right, B wrong                   8       lost
A wrong, B right                  14       won
```
Only the 22 different ones say something. 14 against 8 can still be chance: if you throw a coin 22 times, such a result happens often. 20 against 2 would be clear. So the honest answer is: "Probably better, but not proven. I test the group where I expect the difference with 200 more questions."

### The rule before the test
Write the rule *before* you see the numbers. Otherwise you will always find a reason to release.

```text file="Release rule for the support assistant"
Must hold      No dangerous mistakes in the 50 critical cases. Not one
Must hold      No group loses more than 2 more cases than it wins
Should hold    Total is not worse than before
Limits         First word p95 under 1 second, cost per chat not more than 10% higher
```
The first line is not about an average. For wrong doses, leaks or false promises, one case is enough to stop.

@live The interviewer pushes on the release rule
I: The new version is 4 points better in total, but 3 points worse in Hindi. Release?
Y: Not for Hindi. If I can choose the version by language, English gets the new one today. If not, I wait, because 20% of our users write in Hindi, and they would notice.
I: Your boss says the date is fixed.
Y: Then I show what it means: about so many wrong answers more each day in Hindi. And I offer the version for English on time. The rule was agreed before, so it is not my opinion against theirs.
I: Every answer can change with each run. How do you handle that?
Y: For the important cases, I run each one five times. If it is right in 4 of 5, it is not "right". It is 80% right. For agents this matters even more.
N: The candidate used the rule to turn a fight about opinions into a decision about numbers. And offered a way that keeps the date.
@end

## Part 4: with real users {must}
Your 200 cases cannot contain everything. So a new version first goes to 1% of the users, then 10%, then all. What do you measure there?

| Signal | What it tells you | Careful |
|---|---|---|
| Thumbs up or down | A clear opinion | Only about 1 in 100 presses it, mostly angry people |
| The user asks the same again | The first answer did not help | Works for everybody, no button needed |
| The user asks for a person | We failed | Some always do |
| The task was completed | The real goal | Takes days until you know |
| A judge on 5% of the answers | Quality without waiting | Same judge as before, checked by people |

**A fair comparison.** Divide the users by chance, and keep each user in the same group. Do not compare this week with last week. A holiday or a new product changes more than your prompt.

```text file="A better answer can look worse"
New version: users ask 1.4 questions per visit, before it was 2.1
Is that bad, because people use it less?  Or good, because the first answer was enough?
Look at both: fewer questions AND fewer requests for a person = better
```

## Testing agents {must}
An agent has many steps. If you only look at the end, you do not know what broke. If you check each step, you punish good ways that you did not think of.

| Level | Question | How |
|---|---|---|
| Result | Is the right order cancelled, and nothing else changed? | Code compares the database before and after |
| Way | Did it break a rule? Did it ask before a large refund? | Code reads the list of steps |
| Effort | How many steps, how much money? | Count |
| Single step | Does it choose the right tool in this situation? | Stored situations, one call each |

And repeat. An agent that solves a task in 8 of 10 runs looks good in a demo. For a customer who comes five times, all five work only in 33% of the cases (0.8 x 0.8 x 0.8 x 0.8 x 0.8).

## What goes wrong in production {must}
@story An invented incident: 95% right, and still wrong
A team has 300 test cases and 95% are right. Everybody is proud. Users complain. Somebody compares the test cases with real questions. The test questions have 22 words on average, with perfect grammar. Real ones have 5 words: "refund not came". A model had written the test cases.
@end

| What you see | Likely cause | What you do |
|---|---|---|
| Good test, unhappy users | The test set is not like real life | Real questions, new ones each month |
| Numbers jump with each run | Too few cases, or one try each | More cases, several tries |
| The score rises, the product does not get better | You learned the test by heart | The secret part |
| The judge is suddenly stricter | The provider changed the model | Fix the version of the judge, check it again with the 200 |
| Nobody runs the tests | They need three hours | 30 cases in two minutes for each change, all cases before a release |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Test cases | 200 real ones, in groups | They show how people write | The product or the users change |
| Good result | A list of must and must not | Many wordings are right | Never |
| Judge | Code first, then a model, checked by people | Cheap, and honest | Judge or rule changes |
| Compare | Question by question | Needs far fewer cases | You have thousands |
| Release | A rule that was written before | No excuses afterwards | A critical mistake slipped through |

@say
"I build a set of 200 real questions, sorted into groups, and write for each one what must and must not be in the answer. Code judges what it can, a model judges the rest, and I check the model against people. I compare the two versions question by question and look at each group. The release rule is written before the test. Then 1% of the users get it, and each bad answer from production becomes a new test case."
@end

### Research and sources
@refs
1. Zheng et al., "Judging LLM-as-a-Judge", NeurIPS 2023. The authors compared strong models as judges with thousands of votes from people. GPT-4 agreed with people in more than 80% of the cases, about as often as people agreed with each other. They also found the habits in the table above: position, length and own model. What it means for you: a model can judge, if you know its habits and check it. The questions were general chat questions, so test again for your own topic. [Paper](https://arxiv.org/abs/2306.05685)
2. Yao et al., "tau-bench", ICLR 2025. See [Tools and the agent loop](#agent-loop). It is the source of the idea to judge the database at the end and to repeat every task.
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The new prompt gave better answers for my ten questions."
Ten questions cannot show a small difference, and you chose them. Use the fixed set, compare case by case, and look at the groups.
@end
@q "Our judge agrees with people in 90% of the cases."
If 90% of the answers are good, a judge that always says "good" has the same number. Ask how many of the bad answers it finds.
@end
@q "The average is better, so we release."
One group can be much worse, or one critical case can be wrong. The average hides both.
@end
@q "Users give 4.5 stars, so the quality is high."
Only few people vote. Those who left without a word are not in this number.
@end

## Check yourself {extra}
@q You have no users yet. Where do test cases come from?
From similar places: old support tickets, search words from the website, questions that the sales team hears. Then ask ten colleagues to use it for an hour without help, and take everything they write.
@end
@q How would you test an assistant that has a conversation, and not only one answer?
Let a second model play the customer, with a goal and a character: "You want a refund, you are in a hurry, and you do not know your order number." At the end, code checks if the goal was reached and if a rule was broken. Read some of these conversations yourself, because the simulated customer also makes mistakes.
@end
