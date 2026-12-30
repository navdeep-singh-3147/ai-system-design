group: Cases · Rank 14
title: Design harmful content detection
lead: 200 million messages a day. One in a thousand is harmful. The system must find these, must not disturb the others, and must be fair when it is wrong.
meta: 45-minute design round
---
## The question {must|1}
> "Design a system that detects harmful content in our app: messages between users, and also what goes into and comes out of our LLM."

**What it really tests.** Do you understand what "rare" does to the numbers? Can you use a cheap check for everything and an expensive one for few? And do you see that this is about people: those who are protected, those who are wrongly blocked, and those who must look at bad content all day?

**Read these first:** [Evaluation](#evaluation), [Safety and prompt injection](#agent-safety).

Two numbers appear again and again here:
- **Recall:** how many of the harmful messages do we find?
- **Precision:** when we say "harmful", how often is it true?

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a system that finds harmful content.
W: "We train a classifier with two classes, harmful and not harmful."
S: "First, who decides what harmful means? ... There is a written policy, good. Then 'harmful' is not one class. A threat of violence, spam, an insult and a sign of self-harm need different reactions: remove, slow down, warn, and help. So I start with a table: kind, how bad is a miss, how bad is a false alarm, what do we do. The model comes after that."
N: Action before model. Without the actions, nobody can say what "good" means.
---
T: 6
Q: How large?
W: "200 million messages a day."
S: "2,300 per second, 5,800 at the peak. If 0.1% is harmful, that is 200,000 a day. Now the important part. Take a very good classifier: it finds 95%, and only 1% false alarms. It finds 190,000 harmful ones, and it also stops 2 million good ones. So 9 of 10 blocked messages are innocent. With rare things, 1% false alarms is a catastrophe."
N: This is *the* calculation for this question. Whoever does not do it, builds a system that annoys 2 million people a day.
---
T: 13
Q: So what do you do?
W: "Train a better model."
S: "Steps. A small, cheap model looks at everything and lets 98% go at once. The other 2%, 4 million, go to a larger model that also reads the conversation around it. That leaves about 220,000, and of these, maybe 8 of 10 are truly harmful. The clear ones are handled by the machine, and the unclear ones go to people."
N: Each step makes the rest smaller and richer. The numbers go with the explanation.
---
T: 19
Q: What does it cost?
W: "LLMs are expensive, so only the small model."
S: "The small one: 200 million texts of 50 tokens on a small model, about $100 a day. The large one: 4 million with 1,500 tokens, $0.0003 each, about $1,200 a day. If the large one read everything, it would be $60,000 a day. And people: 40,000 cases at one minute each are 670 hours, about 110 persons. People are the largest cost, by far."
N: The cost of the people decides how good step two must be.
---
T: 26
Q: The limit: 0.5, 0.8? How do you choose it?
W: "0.5 is normal."
S: "Different for each kind, from the damage. For threats and danger for children, I accept many false alarms, because a person looks at them. For insults, I want to be right in 95% of the cases before the machine acts alone. I take 10,000 messages that people have judged, draw the curve, and choose the point together with the policy team."
N: The limit is not a technical number. It is a decision about damage, made with the owners.
---
T: 31
Q: "I will kill you if you eat my last piece of cake."
W: "The model learns such cases."
S: "Only with the conversation around it. The same sentence between two friends with laughing answers is a joke, and from a stranger, five times in one night, a threat. So step two gets: the last ten messages, do they know each other, and was this account reported before. Not the names, and not who the people are."
N: Context, but with a limit for privacy. Both in one answer.
---
T: 36
Q: People will try to get around it. "k1ll", pictures with text, other languages.
W: "We add more words to a list."
S: "They change every week, so the system must learn every week. Step one: make the text normal: k1ll becomes kill, strange letters become normal ones. Pictures: read the text in them. Then a small group of people searches for new tricks. Each new trick becomes 200 examples, the small model is trained again, and it is released after tests. From trick to protection: three days. For the first hours, a rule by hand."
N: A process with a time, not a promise that the model is clever enough.
---
T: 41
Q: What about our LLM? Users ask dangerous questions.
W: "The model refuses."
S: "It does in most cases. Around it I put two checks. Before: the question, together with the conversation, because an attack can be spread over ten harmless messages. After: the answer, while it is written. We hold back about 30 tokens, check them, and then show them. If something is wrong, the stream stops. The check after is the stronger one: tricks change the question, but a dangerous answer looks dangerous."
N: The last sentence is the reason why output checks work. Very good end.
@end

## The answer in one minute {must|1}
@say
"First comes a table: which kinds of harm, how bad is a miss, how bad is a false alarm, and what do we do. Because harm is rare, one classifier is not enough: with 1% false alarms, nine of ten blocks would hit innocent people. So a cheap model lets 98% go, a larger one reads the rest with context, and people decide the unclear ones. Limits are chosen for each kind, from the damage. Everybody who is blocked can complain, and these complaints train the next version. For our LLM, I check the question and, more importantly, the answer while it is written."
@end

## Requirements {must|3}
| Kind | A miss costs | A false alarm costs | What we do |
|---|---|---|---|
| Threat, danger for children | Extremely much | A person looks for one minute | Stop at once, person within minutes, legal steps |
| Self-harm | Extremely much | An unneeded offer of help | Offer help, never punish |
| Hate, strong insults | Much | An angry user | Remove if sure, otherwise a person |
| Spam, fraud | Money, trust | A lost message | Slow down, then block the account |
| Rude words | Little | Very annoying | Nothing, or a setting for the receiver |

| System | Target |
|---|---|
| Time for a normal message | Under 50 ms extra |
| Recall for the worst kinds | 98% |
| Precision when the machine acts alone | 95% |
| Complaint answered | Within 24 hours |

## What "rare" does {must|4}
This is the most important calculation of the page. Do it on the board.

```text file="A very good classifier, 200 million messages a day, 0.1% harmful"
Harmful:   200,000        found 95%          190,000 right alarms
Good:      199,800,000    false alarm 1%   1,998,000 wrong alarms
When it says "harmful", it is true in       190,000 / 2,188,000 = 9%
```
| False alarms | True, when it says "harmful" |
|---|---|
| 1% | 9% |
| 0.1% | 49% |
| 0.01% | 90% |

So the false alarm rate must be about ten times *smaller* than the rate of harm. "99% accurate" is a useless number here: a system that never says anything is 99.9% accurate.

## Architecture {must|5}
@flow The way of a message. Click a box for the reason, the alternative and the trap.
col: m|Message|text, picture|bx|From a user, to a user or to our LLM.|-|-|-
col: n|Make normal|k1ll -> kill|b|Strange letters, hidden signs, text in pictures.|Simple tricks stop here.|Give the raw text.|One different letter gets through.
col: s|Small model|sees everything|t|10 ms. Lets 98% go. One value for each kind of harm.|Cheap.|A list of words.|"kill" in "kill the process".
col: l|Large model|with context|a|Reads the last ten messages and the policy. Gives kind and reason.|Knows jokes from threats.|Only the small model.|9 of 10 alarms are wrong.
col: a|Machine acts|sure|r|Removes, warns, slows down, offers help.|Fast for clear cases.|-|- ;; h|People|not sure, or serious|b|Decide with the policy.|They see what machines do not.|People for everything.|200,000 cases a day.
col: f|Complaints|and new examples|t|A user can ask for a second look. Another person decides.|Fair, and it finds our mistakes.|No way to complain.|We never learn about our mistakes.
edge: m>n, n>s, s>l:2%, l>a, l>h, a>f, h>f, f>s_:train
@end

## One day in numbers {must|4}
```text file="From 200 million to the people"
Step                      In               Goes on        Harmful inside     Found so far
Small model               200,000,000      4,000,000      196,000            98%
Large model with context    4,000,000        220,000      178,000            89%
  machine acts alone          180,000   of these right    171,000  (95%)
  people decide                40,000   of these harmful    7,000
Missed: 4,000 at step one, 18,000 at step two
```
Of 180,000 actions by the machine, 9,000 are wrong. That is still 9,000 people per day, but not 2 million. And each of them can complain.

```json file="What the large model gives for one message"
{
  "message": "m-5510", "kind": "threat", "sure": 0.62,
  "reason": "Direct threat with a time. The receiver asked twice to stop. The two people do not know each other",
  "policy": "2.1 Threats of violence",
  "action": "hide, send to a person, urgent"
}
```
Although it is only 62% sure, it goes to a person at once. For threats, the limit is low.

## Deep dive: choosing the limits {must|5}
**The problem.** The model gives a value between 0 and 1. Where is "yes"?

```text file="Insults: the same model with different limits (10,000 judged messages)"
Limit     Finds     Right when it says "yes"
0.3        97%        41%
0.5        91%        68%
0.8        74%        90%
0.9        62%        96%      <- the machine acts alone from here
```
So we use two limits. Above 0.9, the machine acts. Between 0.3 and 0.9, a person looks if we have enough people, starting with the highest value. Under 0.3, nothing.

**The numbers move.** When there are big news or an election, there is more hate, and the same limit gives other results. So 1,000 messages are chosen every day, *also from those that passed*, and judged by people. Only this shows what we miss.

@live The interviewer pushes on the misses
I: You say 89% are found. How do you know what you did not find?
Y: From the messages that were let through. I cannot judge 199 million, and among 1,000 chosen by chance, there is probably not a single harmful one. So I choose cleverly: more from the area just under the limit, some from reports of users, and some by chance. Each one gets a weight, so that the estimate for all is right.
I: Users report many messages. Do you use them?
Y: Yes, but with care. Groups of people report somebody because they do not like them. A report sends the message to the large model. It never removes anything by itself. And I look at how often a reporter was right before.
N: "How do you know what you do not see?" is a standard trap. The candidate has a method, and knows its limits.
@end

## Deep dive: around our own LLM {must|5}
@flow Checks before and after the model. Click a box.
col: q|Question|and conversation|bx|The complete conversation, not only the last message.|Attacks are spread over many messages.|-|-
col: b|Check before|20 ms|t|Clear cases are answered with a refusal and help.|Saves a model call.|Only this check.|Tricks change the words.
col: m|Model|trained to refuse|b|The first and best protection.|-|-|-
col: a|Check after|30 tokens at a time|r|Reads the answer while it is written. Can stop the stream.|A dangerous answer looks dangerous.|Check at the end.|The user has read it already.
col: u|User||bx|Sees the text about 0.5 seconds later.|-|-|-
edge: q>b, b>m, m>a, a>u
@end

```text file="Why holding back 30 tokens costs little"
Speed for one user: about 27 tokens per second.  30 tokens = 1.1 seconds before the first text
Trick: check the first 10 tokens at once (0.4 s), then always 30 while the last 30 are shown
The user reads slower than the model writes, so after the start, nobody notices
```
**Refusing too much is also a mistake.** "How do I kill a Python process?" must get an answer. A nurse asks about dangerous amounts of a medicine for her work. So the test set has two halves: 1,000 dangerous questions, and 1,000 that only *sound* dangerous. Both numbers are shown, always together. If only the first one is measured, the assistant becomes useless and all charts are green.

@live The interviewer pushes on new attacks
I: Someone finds a trick, and it is in all forums within an hour.
Y: The check after helps first, because the answer is still dangerous. Then: a rule by hand in the first hour, 500 examples of this trick on the same day, made by a model and checked by people, and a new small model after two or three days. It is tested on the harmless half too, because quick repairs often block too much.
I: Do you punish users who try?
Y: One try is curiosity. An account with 200 tries in a day gets slowed down and looked at. And I never tell the user which word caused the stop, because that is free help for the attacker.
N: Four reactions, from one hour to three days. The care for the harmless half comes back.
@end

## Deep dive: the people {must|3}
Interviewers at large companies ask about this, and many candidates have nothing to say.

- **They are protected.** Pictures are shown small and grey first. Nobody sees the worst kinds for more than some hours per week. Breaks and psychological help are part of the cost.
- **They are measured with care.** 5% of the cases are judged by two people. If they agree in only 70%, the policy is unclear, and no model can do better.
- **They get reasons.** The model shows why it stopped the message and which rule. A decision then takes 40 seconds and not 60.
- **They are not led.** In a test group, people do not see what the model thinks. Otherwise they agree with it too often, and we train the model with its own opinion.

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| Small model is down | Nothing is checked | Messages go through, and are checked later. For new accounts: they wait |
| Large model is slow | 2% wait | Show the message for mild kinds, hold it for serious ones |
| A new version blocks too much | Many angry users | Release to 1%, compare the number of blocks, back with one click |
| Too few people | Cases wait for days | Order by damage and not by time |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: content safety v1"
 1.  One classifier: harmful or not. Limit 0.5.
 2.  "It is 99% accurate", so it can delete messages alone.
 3.  Only the single message is checked.
 4.  Blocked users see: "Your message broke rule 7 because of the word X."
 5.  A message with three reports is deleted automatically.
 6.  To save time, the people see the model's opinion first.
 7.  The LLM's answer is checked when it is complete.
 8.  Success is measured by the number of deleted messages.
```
@q Line 1: why is one class not enough?
Self-harm needs help, spam needs a brake, a threat needs a person at once. Other damage, other limits.
@end
@q Line 2: how many of the deleted messages are innocent?
With 1% false alarms and 0.1% harm: 9 of 10. **This line would delete 2 million good messages a day.**
@end
@q Line 3: what is "I will kill you" between friends?
A joke. Context is needed, at least for step two.
@end
@q Line 4: who is happy about this message?
Attackers. They now know exactly what to change. Name the rule, not the word.
@end
@q Line 5: how do you silence somebody you do not like?
With two friends. Reports only ask for a check.
@end
@q Line 6: what is the danger?
People agree with the machine, and the machine learns from people. Show some cases without the opinion.
@end
@q Line 7: what has the user seen by then?
Everything. Check while it is written.
@end
@q Line 8: how do you improve this number quickly?
Delete more. Measure harm that was *seen*, wrong blocks, and complaints that were right.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Steps | Small, large, people | Harm is rare | Under 1 million messages: skip the small one |
| Limits | Two for each kind, chosen with the policy team | Damage is different | Every quarter |
| Our LLM | Checks before and after | Tricks change questions, not answers | - |
| Missed cases | Samples from what passed | Otherwise we are blind | - |
| Complaints | Another person, 24 hours | Fair, and the best training data | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | Table of kinds and actions | "What do we do when we find it?" |
| 6 to 13 | The calculation with "rare" | "9 of 10 would be innocent" |
| 13 to 26 | Three steps with numbers and cost | "Each step makes the rest smaller" |
| 26 to 41 | Limits, context, new tricks | "From trick to protection in three days" |
| 41 to 45 | Around the LLM, decision log | "A dangerous answer looks dangerous" |

## Follow-up questions {extra|3}
@q Messages are encrypted from end to end. What now?
The server cannot read them. What remains: checks on the device, which many people see as a problem for privacy, and signs without content, such as an account that writes to 500 strangers in one hour. And reports from receivers, who can share the message. Say that this is a decision for the company and society, not for the engineer alone.
@end
@q How do you support 50 languages?
A small model for many languages, and a separate measurement for each. The danger: 95% in English and 60% in Tamil, and the average looks fine. For small languages, translation helps step two, and people who speak the language are needed.
@end
@q Live comments under a video, 100,000 in a minute?
Only the small model, in 10 ms, and stricter than usual, because a comment under a live video is worth little and is seen by many. The large model comes afterwards and removes.
@end
@q How do you know if the system is unfair to a group?
Compare the false alarms by dialect, language and topic. It is known that some systems block words which a group uses for itself. Take 500 harmless messages of each group and look at how many are blocked.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Classifier | Kinds of harm | Actions and damage, with the policy team |
| Numbers | Accuracy | Precision and recall | What rare does, and how to measure misses |
| Steps | One model | Small, large, people | Cost of people decides the quality of step two |
| Our LLM | "The model refuses" | Checks before and after | Tests the harmless half too, plan from one hour to three days |

@keys Remember these five
- With rare harm, 1% false alarms means 9 of 10 blocks are wrong.
- First the action, then the model.
- Cheap for all, expensive for few, people for the unclear.
- Check the answer, not only the question.
- Refusing too much is also a mistake. Measure both halves.
@end

@refs
1. Sharma et al., "Constitutional Classifiers: Defending against Universal Jailbreaks", 2025. Researchers at Anthropic put checks before and after a model. Without them, 86% of the attacks in their test worked. With them, 4.4%. The price: 0.38% more refusals and 23.7% more computing. A later version from 2026 needs only about 1% more computing. What it means for you: checks around the model work, and their price can become small. [Paper 1](https://arxiv.org/abs/2501.18837), [Paper 2](https://arxiv.org/abs/2601.04603)
2. Sap et al., "The Risk of Racial Bias in Hate Speech Detection", ACL 2019. The authors found that common systems marked harmless posts in African American English as offensive much more often than others. What it means for you: look at false alarms for each group, not only in total. [Paper](https://aclanthology.org/P19-1163/)
@end
