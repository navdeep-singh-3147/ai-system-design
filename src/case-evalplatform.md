group: Cases · Rank 9
title: Design an evaluation platform and a launch gate
lead: 200 teams change prompts and models every day. One platform must tell them, within minutes, if the new version is better, and must stop a bad one before users see it.
meta: 45-minute design round
---
## The question {must|1}
> "Design a system that evaluates our LLM applications before each release, and decides if a version may go live."

**What it really tests.** Do you know why normal tests are not enough? Can you say when a difference is real and not chance? And can you build something that teams use every day, and do not avoid because it is slow?

**Read this first:** [Evaluation](#evaluation). It explains test sets, judges and chance. This page builds the platform around it.

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design an evaluation platform for all our LLM applications.
W: "We run benchmarks like MMLU on each model."
S: "Public benchmarks say little about *our* support assistant. So each team needs its own cases. The platform gives them four things: a place for test sets with versions, a fast way to run them, judges that can be trusted, and a gate with a clear yes or no. Who uses it? ... Prompt engineers 20 times a day, and release managers once a week. So I need a fast small run and a complete big one."
N: Two users with two rhythms. This one question shapes the whole design.
---
T: 5
Q: How much work is this?
W: "Not much, it is only testing."
S: "200 teams, 500 complete runs a day, 2,000 cases each, three tries: 3 million answers a day, plus 3 million judge calls. With our token prices, that is about $1,600 for the answers and $1,300 for the judges, so $2,900 a day. And it all comes in the morning. So I need three things: a cache for answers that did not change, a queue with the batch price for big runs, and a small set for quick checks."
N: Evaluation is not free. The number leads directly to three parts of the design.
---
T: 11
Q: A developer changes one word in the prompt. What happens?
W: "All tests run."
S: "First the quick set: 50 cases, chosen so that they cover all groups, in under two minutes. They run on the fast queue. The result is a comparison with the version that is live now: won 3, lost 1, and the lost one is shown with both answers. Before the release, the complete set runs, 2,000 cases, three tries, in about 20 minutes."
N: Showing the lost case with both answers is worth more than any score. Developers learn from examples.
---
T: 17
Q: The new version has 83%, the old one 81%. Release?
W: "Yes, it is better."
S: "I look at each case, not at the two averages. Of 2,000 cases, 1,830 have the same result. 105 are won, 65 are lost. That is clearly more than chance: I would expect about 85 to 85, and a difference of 40 is about three times the normal swing. So it is better. But 30 of the 65 lost ones are in Hindi. So the total is better and Hindi is worse. The gate says no, or yes without Hindi."
N: First chance, then groups. In this order.
---
T: 24
Q: Your judge is a model. Why should I believe it?
W: "It is a very good model."
S: "Because I measure it. Each judge has its own test: 200 answers that two people have judged. The platform shows how many of the bad answers it finds, and how often it accuses a good one. A judge below the limit cannot be used for the gate. And the version of the judge is part of every result, so a new judge can never quietly change the numbers."
N: The judge is treated like every other part: with a version and a test. That is the core of a serious platform.
---
T: 30
Q: Teams say the gate blocks them for nothing.
W: "They must follow the rules."
S: "Then I look at the blocks of the last month. If the same version passes at the second try, the gate measures noise. That destroys trust faster than anything. So: more tries for unstable cases, a clear minimum difference, and each block shows the three worst cases. There is also a way around it: a named person can release anyway, with a reason, and it is written down. If a team uses it every week, the rule is wrong."
N: The way around is part of the design. Without one, people build a secret one.
---
T: 36
Q: All tests are green, and in production the users are unhappy.
W: "Then the tests are bad."
S: "Yes, the test set no longer looks like real life. So the platform takes 200 real conversations each week, without names, and compares: length, language, topics. If 30% of the real questions are about a topic with only 2% of the cases, there is a warning. And each bad answer from production can become a test case with one click."
N: A test set gets old. The candidate has a way to see it.
@end

## The answer in one minute {must|1}
@say
"Each team has its own test sets, with versions and groups. A change runs 50 cases in two minutes, a release runs 2,000 with three tries. Results are compared case by case with the live version, and each group is looked at alone. Judges are models that have their own tests against people. The gate has a rule that was written before, and a named person can go around it with a reason. Real conversations flow back into the test sets, because old tests are the most frequent reason for green lights and unhappy users."
@end

## Requirements {must|3}
| Requirement | Target | What it decides |
|---|---|---|
| Quick check | 50 cases in 2 minutes | A fast queue with reserved capacity |
| Release check | 2,000 cases, 3 tries, 20 minutes | Many calls at the same time, cache |
| Same input, same result | A run can be repeated after a year | Versions of everything |
| Trust | A version that passed does not fail at the second try | Enough cases, clear minimum difference |
| Private data | Test cases can contain real texts | Names removed, rights per team |
| Cost | Under $3,000 a day | Cache, batch price |

## How big is it? {must|3}
```text file="Work and cost, with the token prices from Latency and cost"
Answers     500 runs x 2,000 cases x 3 tries  = 3 million a day,  1,500 in + 300 out     $1,560
Judge       3 million a day,                                     2,000 in + 100 out     $1,330
Together                                                                                about $2,900 a day
If 60% of the answers come from the cache (prompt changed only for one part)            about $1,200
```
```text file="Can 2,000 cases be ready in 20 minutes?"
6,000 answers of about 11 seconds, 100 at the same time     = 11 minutes
6,000 judge calls of about 4 seconds, 100 at the same time  = 4 minutes, and they start while answers still run
```

## Architecture {must|5}
@flow From a change to a decision. Click a box for the reason, the alternative and the trap.
col: c|Change|prompt, model, code|bx|A new version of the application, with a clear name.|Everything that changes the answer is part of the version.|Only the prompt has a version.|The index changed, and nobody knows it.
col: p|Planner|which cases?|b|Takes the quick or the full set. Leaves out what is already in the cache.|Speed and money.|Always run everything.|Teams stop using it.
col: r|Runners|many at the same time|t|Send the cases to the real application, in a test area.|Test the complete system and not only the prompt.|Call the model directly.|Search and tools are not tested.
col: j|Judges|code, model, people|a|Each criterion has its own judge.|Code is cheap and exact.|One model for everything.|Expensive, and wrong for numbers.
col: g|Gate|compare and decide|r|Case by case with the live version, per group, with the written rule.|A clear yes or no.|A dashboard and an opinion.|The date always wins.
col: m|Live|1%, then all|b|Watches the same criteria with real users.|Tests never cover everything.|Release to all.|Users are the test.
edge: c>p, p>r, r>j, j>g, g>m, m>p_:new cases
@end

## One run, start to finish {must|3}
The support team changes prompt v31 to v32: shorter answers.

```json file="One case in the result"
{
  "case": "refund-037", "group": ["refund", "hindi"],
  "live_version": {"passed": [true, true, true], "answer": "जी हाँ, 7 दिनों के भीतर ..."},
  "new_version":  {"passed": [false, true, false], "answer": "Yes, within 7 days ..."},
  "why": "Answered in English to a question in Hindi",
  "result": "lost"
}
```
```text file="What the team sees"
Version v32 against live v31                 2,000 cases, 3 tries
Won 105    Lost 65    Same 1,830             better: yes, this is not chance
By group         won    lost
  English         88      24                 better
  Hindi           11      30                 WORSE
  Tools            6      11                 unclear, more cases needed
Critical cases   50 of 50 passed
Cost per answer  -22%     First word  same
GATE: NO. Reason: group "Hindi" loses 19 more than it wins (allowed: 5)
```
The developer adds two words to the prompt, "in the user's language", and runs again. Now Hindi is 12 won, 10 lost. The gate says yes.

## Deep dive: is it real or chance? {must|5}
**The problem.** Every run gives slightly different numbers. If the gate reacts to noise, nobody believes it.

@steps
1. **Compare the same cases.** Only cases with a different result count. Here 105 + 65 = 170.
2. **How far from the middle?** If nothing had changed, about half would be won: 85. The normal swing is about half of the square root of 170, so 6.5. We have 105, which is 20 more, three times the swing. That is real.
3. **Minimum difference.** Even a real difference can be too small to matter. Rule: at least 1 point, or no release *because of quality*.
4. **Groups need enough cases.** With 17 different ones in "Tools", 6 against 11 says nothing. The platform says "unclear", and never "worse".
@end

| Won / lost | Swing | Distance from the middle | Meaning |
|---|---|---|---|
| 105 / 65 | 6.5 | 3.1 times | Real |
| 11 / 30 (Hindi) | 3.2 | 3.0 times | Real |
| 6 / 11 (Tools) | 2.1 | 1.2 times | Unclear |

@live The interviewer pushes on many groups
I: You look at 20 groups. By chance, one of them will always look bad.
Y: Right. With 20 groups and a limit of two swings, about one of them looks bad for no reason in each run. So for groups, I take three swings. And a group that is only a little bad gets an automatic second run with new tries, before the gate says no.
I: A case passes sometimes and fails sometimes. What is it worth?
Y: I count how often: 2 of 3 is 0.67. Very unstable cases get ten tries. If a case is unstable in the *live* version too, it tells us little about the change, but a lot about the product. I show these cases in a separate list.
N: "By chance, one of 20 looks bad" is a classic trap. The candidate knew it, and had two answers.
@end

## Deep dive: judges as products {must|4}
```text file="The card of one judge"
Name            supported-by-source, version 4
Asks            "Does the source contain every fact of the answer? List the ones that are missing."
Tested against  200 answers, each judged by two people. The two people agree in 91%
Finds           36 of 40 bad answers (90%)
Accuses         6 of 160 good answers (4%)
May be used for the gate: yes (limit: finds 85%, accuses 5%)
Next check      1 April, or when the model changes
```
Three rules keep judges honest:

- **One question for each judge.** "Is it good?" is five questions. If one number falls, you must know which one.
- **A new judge is a new number.** Old results are judged again with the new version before anybody compares.
- **People stay in the loop.** Each week, 50 answers go to people, most of them where two judges disagree.

## Deep dive: test sets that stay alive {must|4}
| Danger | How the platform sees it | What it does |
|---|---|---|
| Real life has changed | Topics and length of real questions, compared each week | Warning with ten real examples |
| Learned by heart | The secret part gets no better, the open part does | Shows both numbers side by side |
| Wrong expected answer | A case that all versions fail | List: "Is this case wrong?" |
| The policy changed | A case names a source, and the source has a new version | Marks all its cases for a check |
| Private data | Search for names and numbers at import | Replaces them, a person looks at a sample |

The fourth row is easy to forget. In January, the refund time changes from 7 to 10 days. The new, correct answers now fail 40 old cases. Without the link to the source, the team would look for a mistake in the prompt.

@live The interviewer pushes on the owner
I: Who keeps 200 test sets clean? Nobody wants this job.
Y: Each set has an owner in the team, and the platform makes the work small: every week, ten suggestions. Five new cases from bad real answers, and five old ones that look wrong. One click each, ten minutes together. A set that nobody has touched for three months loses the right to open the gate.
N: The candidate designed for lazy people, which means for normal people.
@end

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| The platform is down | Nobody can release | An emergency way with a named person. Never an open gate |
| The judge model has a limit | Runs take hours | Reserved capacity for quick checks, the rest waits |
| The test area differs from production | Green tests, bad reality | Same configuration, compared every night |
| A tool in the test sends real emails | Real customers get mail | Only copies of tools in the test area |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: evaluation v1"
 1.  A model writes 5,000 test questions for each team.
 2.  The judge gives a grade from 1 to 10. The gate opens at an average of 8.
 3.  Each case runs once.
 4.  Only the prompt has a version number.
 5.  The judge always uses the newest model.
 6.  All results are shown as one number for each application.
 7.  If the gate is closed, developers can press "run again" until it opens.
 8.  Test cases are never changed, so that results can be compared.
```
@q Line 1: what do you get?
Questions in perfect sentences that use the words of the documents. The test is too easy. Use real questions.
@end
@q Line 2: why 8, and what does it mean?
Nobody knows. Grades move from day to day. Use yes-or-no questions and compare with the live version.
@end
@q Line 3: what does one try tell you?
Little. The same version can fail and pass. Three tries, and more for unstable cases.
@end
@q Line 4: the numbers fall, and the prompt is the same. Why?
The model, the search index or a tool changed. Everything that changes the answer needs a version.
@end
@q Line 5: what happens on the day of a new model?
All numbers move, and no team has changed anything. Fix the version, and test the judge again before a change.
@end
@q Line 6: which mistake becomes invisible?
A group that gets much worse, such as Hindi. Show groups, and the lost cases.
@end
@q Line 7: what does this button do to your statistics?
If you try ten times, chance opens the gate. **This is the line that makes everything else worthless.** A second run must add to the first one, not replace it.
@end
@q Line 8: what happens after a year?
The rules and the users have changed, and correct answers fail. Change cases with a new version of the set, and run the live version again for the comparison.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Two speeds | 50 cases quickly, 2,000 before a release | People use what is fast | - |
| Compare | Case by case with the live version | Shows real differences with fewer cases | First version: then a fixed limit |
| Judges | One question each, with a card | You know which number to trust | - |
| Gate | Written rule, per group, named way around | Clear, and nobody builds a secret way | Too many or too few blocks |
| Test sets | An owner, ten suggestions a week | Old tests are the main danger | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Two users, two rhythms | "20 times a day, and once a week" |
| 5 to 10 | 6 million calls, $2,900 a day | "So: cache, queue, quick set" |
| 10 to 24 | One change through the system | "Won 105, lost 65, but Hindi" |
| 24 to 36 | Judges with cards, trust in the gate | "If it passes at the second try, it measures noise" |
| 36 to 45 | Living test sets, decision log | "Green tests and unhappy users" |

## Follow-up questions {extra|3}
@q How do you evaluate an agent on this platform?
The case contains a start state: a small test database. The agent runs in a closed area. At the end, code compares the database with the expected state and checks the list of steps for broken rules. Agents need more tries, five to ten, because they are less stable.
@end
@q A team has only 30 test cases.
Then the gate cannot say much about quality, only about critical mistakes. The platform says so openly: "30 cases: only large differences can be seen." And it offers 20 real conversations to turn into cases.
@end
@q How do you compare the results of offline tests with real users?
For each release, store both: the difference in the test and the difference with 1% of the users. After 30 releases, you can see if they go in the same direction. If a judge does not predict real life, change the judge.
@end
@q Should the same platform test safety?
Yes, with other rules. For safety, there is no "won against lost". Each serious failure is a no. And these cases are visible only to few people, so that nobody trains for them.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Public benchmarks | Own cases, two speeds | Asks who uses it, and designs for daily use |
| Comparison | Two averages | Case by case, groups | Chance with many groups, unstable cases |
| Judges | A strong model | Checked against people | A card with limits, versions, a plan for changes |
| Gate | A number | A written rule | Trust, a named way around, and what blocks teach |

@keys Remember these five
- Compare case by case with the live version, never two averages.
- Look at the groups. The total hides the damage.
- A judge has a version and its own test.
- If a version passes at the second try, your gate measures noise.
- Test sets get old. Feed them from real life every week.
@end

@refs
1. The sources for model judges and repeated tests are on the page [Evaluation](#evaluation).
2. Dror et al., "The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing", ACL 2018. The authors looked at many published comparisons of language systems and found that a large part did not check if the difference could be chance. They explain which test fits which measure. What it means for you: comparing case by case, as on this page, is the standard advice. [Paper](https://aclanthology.org/P18-1128/)
@end
