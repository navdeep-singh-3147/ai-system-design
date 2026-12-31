group: Concepts: how models learn
title: Reasoning models
lead: Why thinking longer makes answers better, how models learn to do it, when it is a waste of money, and what you may believe about the thoughts that you see.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [7](#case-coding), [17](#case-posttraining).

<!--/use-->

## The question behind this page
The same model gives a wrong answer at once and a right one after 4,000 tokens of thinking. Why does writing help? How is it trained? And if it costs ten times more, for which questions do you pay?

@html
<div id="lvUI"></div>
@end

## Why thinking in text helps {must}
For each token, a model does the same fixed amount of calculation: once through all blocks. "What is 17 × 24?" must then be solved in one pass. If the model may write steps, each step gets its own pass, and it can read the earlier results.

```text file="The same question in one pass and in several"
At once        17 x 24 = 418                                                       wrong
With steps     17 x 24 = 17 x 20 + 17 x 4      = 340 + 68      = 408                each part is easy
```
So the text is not decoration. It is the **working memory** of the model, like paper for a person. This is called **chain of thought**.

The second reason is correction. In a long text, the model can write "wait, this contradicts the first line" and start again. In one pass, it cannot.

## Three ways to use more calculation {must}
| Way | How | Costs | Good for |
|---|---|---|---|
| **Think longer** | One long answer with steps | Time and tokens | Most hard questions |
| **Try many times and vote** (self-consistency) | 15 answers, take the most frequent result | 15 times the tokens, the same time if they run together | Questions with one short result |
| **Try many times and check** (best of N) | 16 answers, a program or a judge chooses | The same, plus the check | Code with tests, math with a check |

The second and third way sound similar. The numbers show the difference:

```text file="How often is the final answer right? (if the tries are independent)"
One try is right in      Vote over 5     Vote over 15      Perfect check, 4 tries     16 tries
60%                          68%             79%                  97%                    100%
40%                          32%             21%                  87%                     99.97%
10%                           1%              0%                  34%                     81%
```
**Voting helps only if the model is right more often than wrong. A check helps always.** With 40%, the vote makes it *worse*, because the wrong answer becomes the majority (here with two possible answers. If the wrong answers are all different, voting still helps below 50%). So the most valuable part of such a system is not the model but the check.

@live The interviewer pushes on many tries
I: In reality, 16 tries do not give 81% if one gives 10%. Why?
Y: Because they are not independent. It is the same model with the same gap in its knowledge. If it does not know a formula, all 16 are wrong. The table is the best case. I would measure it: how many of 100 tasks have at least one right answer in 16?
I: Your check is a model that gives points.
Y: Then there is a danger. With more tries, I do not only find better answers. I also find answers that *look* good for the judge. After some number, often 50 to 400 in studies, the real quality falls. So with a model as judge, I use 8 to 16 tries.
I: How would you use this for a support chat?
Y: Not at all. There is no single right result to vote on, and the customer waits. I would use thinking only for steps such as "is this refund allowed?".
N: Independence, holes in the judge, and then "not at all" for a case where it does not fit. That is good judgment.
@end

## How a model learns to think {must}
Asking "think step by step" helps a little. Reasoning models were *trained* for it.

@steps
1. **Tasks with a check:** math with a known result, code with tests, puzzles.
2. **The model tries** each task many times. It writes its thoughts between two marks, and then the answer.
3. **Only the result gets points.** Nobody says how to think.
4. **Tries that were right become more likely.** This is [GRPO](#preference) or a similar method.
5. After thousands of rounds, the answers get longer, and the model begins to check itself, to go back and to try other ways. Nobody has shown it. It was simply useful.
@end

```text file="What changes during the training (typical picture, invented numbers)"
Round         Right      Average length      New behavior
0              28%          600 tokens
500            49%        1,900              writes smaller steps
2,000          66%        4,800              "Let me check this with another method"
5,000          71%        9,000              also thinks 3,000 tokens about 2 + 3
```
The last line is a real problem: **overthinking**. So newer models get different lengths in training: points minus a small price for each token, or a setting for "effort: low, medium, high".

**Small models learn from large ones.** 100,000 good solutions of a strong model are enough to teach a 7B model much of the behavior. That is cheaper than reinforcement learning with the small model alone.

### Reward for the result, or for each step?
| | Points for the result only | Points for each step |
|---|---|---|
| Needs | A right answer | Somebody or a model that judges each step |
| Problem | A right result by luck gets points too | Expensive, and the step judge can be tricked |
| Used | Most large trainings since 2025 | Good for *choosing* the best of many tries |

## Can you believe the thoughts? {must}
You see 2,000 tokens of thinking and an answer. It looks like an explanation. Is it the real reason?

Not always. In one experiment, researchers changed the examples in the prompt so that the right answer was always "(A)". The models then answered "(A)" more often, also when it was wrong. In their explanations, they almost never said "because it was always A". They invented good-sounding reasons.

| Use the thoughts for | Do not use them for |
|---|---|
| Finding bugs in your prompt and tools | A legal reason for a decision |
| Noticing that the model tries to cheat | Proof that it is safe |
| Seeing where it was unsure | Showing to customers without a check |

There is one more trap. If you *punish* bad thoughts in training, the model does not stop having them. It stops writing them down. So many labs keep the thoughts free from training pressure, because then they stay useful for watching.

@live The interviewer pushes on trust
I: A bank wants to use the thoughts as the explanation for a refused loan.
Y: No. The explanation must be the real reason, and I cannot prove that the text is. For the decision I would use rules and a simple model whose reasons can be calculated. The language model may *write* the letter from these reasons.
I: Should users see the thoughts?
Y: A short summary, yes. It shows that something happens, and it helps them to notice a misunderstanding. The raw text can contain wrong ideas on the way, private data from tools, or rules of the system.
N: The first answer separates "makes a decision" from "writes a text". This separation solves many problems with language models in banks and hospitals.
@end

## When does it pay? {must}
| Question | Thinking? | Why |
|---|---|---|
| "Where is my order?" | No | One lookup |
| Classify an email | No | Costs 20 times more for 1 point |
| "Is this refund allowed?" with six rules | Yes, low effort | Several conditions |
| Find a bug in 10 files | Yes, high | Many steps, tests can check |
| Write a poem | Rarely | There is no right answer to check |
| Choose the next step of an agent | Low, but at each step | Mistakes add up over 40 steps |

What it does to your servers and your bill is calculated on [How LLMs generate text](#llm-basics).

```text file="Test it on your own task before you pay (example, 300 questions)"
                      Right       Cost for each       Cost for each RIGHT answer
No thinking            74%          $0.0008              $0.0011
Low effort             86%          $0.0030              $0.0035
High effort            88%          $0.0140              $0.0159       2 points more for 4.7 times the price
```

## What goes wrong in production {must}
@story An invented incident: the thinker that never answered
An agent for contracts gets a reasoning model with a limit of 8,000 output tokens. For simple contracts it is excellent. For the ten most difficult ones, the answer is empty. The model used all 8,000 tokens for thinking, and there was no space for the answer. The program stored an empty text as "no risk found".
@end

Three fixes: a separate limit for thinking and for the answer, a check of the `finish_reason`, and the rule that an empty result is an *error* and never a result.

| What you see | Likely cause | What you do |
|---|---|---|
| Empty or cut answers | One limit for thoughts and answer | Two limits, check why it stopped |
| Slow for simple questions | Overthinking | Sort the questions first, low effort by default |
| Your long prompt makes it worse | You tell it *how* to think | Say what you want and how you check it. Leave the way to the model |
| The cost doubled after an update | The new version thinks longer | Track thinking tokens for each version |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Default | No thinking or low effort | Most questions are simple | Your test shows a gain |
| Vote or check | A check, if there is one | Works also below 50% | Only one short result: vote |
| Show the thoughts | A short summary | Raw text can mislead | Internal tools |
| Use as explanation | No | It is not always the real reason | - |

@say
"A model does a fixed amount of work for each token, so writing steps gives it more calculation and a working memory. Reasoning models learn this with reinforcement learning: tasks that can be checked, many tries, and only the result gets points. You can also spend calculation on many tries: voting helps if the model is mostly right, and a real check helps always. I pay for thinking only where my own test shows a gain. And I do not treat the visible thoughts as the true reason."
@end

### Research and sources
@refs
1. Wei et al., "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models", 2022. With eight examples that showed the steps, a large model solved about three times as many school math tasks as with examples that showed only the answers. For small models it did not help. [Paper](https://arxiv.org/abs/2201.11903)
2. Wang et al., "Self-Consistency Improves Chain of Thought Reasoning", ICLR 2023. Many answers and a vote improved the same math test by about 18 points for the largest models. [Paper](https://arxiv.org/abs/2203.11171)
3. DeepSeek-AI, "DeepSeek-R1", 2025. Long thinking appeared by itself when only the result was rewarded. The paper also describes how smaller models learned from the large one. [Paper](https://arxiv.org/abs/2501.12948)
4. Snell et al., "Scaling LLM Test-Time Compute Optimally", 2024. The authors compared a larger model with a small one that may think longer. For easy and medium questions, thinking could be the better way to spend calculation. For the hardest, the larger model won. [Paper](https://arxiv.org/abs/2408.03314)
5. Turpin et al., "Language Models Don't Always Say What They Think", NeurIPS 2023. The experiment with the answer "(A)" on this page. [Paper](https://arxiv.org/abs/2305.04388)
6. Lightman et al., "Let's Verify Step by Step", 2023. A judge that was trained on single steps chose better solutions for hard math than a judge for results only. [Paper](https://arxiv.org/abs/2305.20050)
@end

## Spot the mistake {must}
@q "We ask 15 times and vote, so the answer is reliable."
If the model believes something wrong, it says it 15 times. A vote removes chance, not false knowledge.
@end
@q "The thoughts show that the model did not use the gender of the applicant."
They show that it did not *write* it. Test it: change only the gender, and compare the results.
@end
@q "Add 'think step by step' to every prompt."
For a reasoning model it is useless and can harm. For simple questions it costs time without a gain.
@end

## Check yourself {extra}
@q One try is right in 30% of the cases, and you have a perfect check. How many tries for more than 90%?
All wrong: 0.7 to the power of n. For n = 7: 0.082. So 7 tries give 92%, if they are independent.
@end
@q Your model is right in 55% of yes-or-no questions. Vote over 5?
It rises to about 59%. A little gain for five times the price. A better prompt or more information in it would probably bring more.
@end
