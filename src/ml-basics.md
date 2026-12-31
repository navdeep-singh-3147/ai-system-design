group: Concepts: using models
title: Machine learning basics for AI interviews
lead: Bias and variance, metrics, trees, leakage, regularization and calibration. The questions that are still asked in GenAI interviews, with one example that runs through the whole page.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [9](#case-evalplatform), [14](#case-moderation), [16](#case-documents).

<!--/use-->

## The question behind this page
You come for a GenAI role and prepare agents and RAG. Then the interviewer asks: "Your fraud model has 99% accuracy. Is that good?" or "When would you use a tree and not an LLM?" At some labs, there is a whole round of fast oral questions about basics. If you fail here, the rest does not count.

One example for the whole page: **find fraud in card payments.** 10,000 payments, 100 of them are fraud.

@html
<div id="lvUI"></div>
@end

## When is an LLM the wrong tool? {must}
| Data | Best first try | Why |
|---|---|---|
| Tables: amounts, dates, categories | **Boosted trees** (XGBoost, LightGBM) | Better or equal, 1,000 times cheaper, fast, gives probabilities |
| Few numbers, must be explained | Logistic regression | Each reason can be calculated |
| Free text, pictures, audio | A pretrained network | The features are difficult to write by hand |
| Text, but always the same 5 classes, millions a day | A small encoder | See [Model families](#architectures) |
| Open tasks: write, plan, explain | LLM | Nothing else can do it |

**Both together** is often best: an LLM reads the free text of a claim and gives five fields, and a tree makes the decision with them and 40 other columns.

@live The interviewer tests if you only know LLMs
I: Predict which customers will leave next month. You have 200 columns and two years of data. Which LLM?
Y: None for the prediction. Boosted trees. The data is a table, I need a probability for each of two million customers each week, and I want to see which columns matter. An LLM would read numbers as text, cost thousands of times more and give no reliable probability.
I: Is there no place for an LLM?
Y: Yes: the support conversations. A model can read each and write fields such as "complained about price: yes" and "mentioned another company: yes". These become new columns for the tree. Then I test if they really improve it.
N: "None" is a brave and right answer. And then a useful place for the LLM, with a test.
@end

## Accuracy lies {must}
```text file="Our fraud model on 10,000 payments"
                      Model says fraud        Model says fine
Really fraud                80                      20            100
Really fine                120                   9,780          9,900

Accuracy     (80 + 9,780) / 10,000   = 98.6%
A model that ALWAYS says "fine"      = 99.0%      better, and useless!
```
| Metric | Question | Here |
|---|---|---|
| **Precision** | If it says fraud, how often is it right? | 80 / 200 = 40% |
| **Recall** | How many of all frauds does it find? | 80 / 100 = 80% |
| **F1** | Both in one number, near the smaller one | 53% |
| **False positive rate** | How many of the good ones are stopped? | 120 / 9,900 = 1.2% |

**Which one is important?** Ask for the costs. A missed fraud costs 5,000 rupees. A wrongly stopped payment costs a call, 50 rupees, and an angry customer. So recall is worth more here, up to the point where customers leave.

### The threshold is a business decision
The model gives a probability. *You* choose from which value it means "fraud".

```text file="The same model, three thresholds"
Stop from     Found (recall)     Right (precision)     Wrongly stopped     Cost: missed + calls
90%                50%                 71%                    20             250,000 + 1,000
50%                80%                 40%                   120             100,000 + 6,000
20%                95%                 14%                   584              25,000 + 29,200   <- lowest
```

**ROC-AUC or PR-AUC?** Both describe a model over *all* thresholds. ROC-AUC looks at the false positive rate. With 9,900 good payments, 120 wrong ones look tiny (1.2%), so the curve looks wonderful. The precision-recall curve shows the 40%. **For rare things, use precision and recall.**

@live The interviewer pushes on rare classes
I: Only 1% is fraud. Your colleague copies the fraud cases until it is 50 to 50. Good idea?
Y: It can help the training, but it has two traps. First, copy only in the *training* part, after the split. If the same case is in training and test, the result is a lie. Second, after that, the probabilities are wrong: the model believes that half of the world is fraud. If I only sort by risk, that does not matter. If I calculate costs, I must correct it.
I: What would you do instead?
Y: Often nothing. Trees can handle 1%. I give the rare cases more weight in the loss, or I simply choose another threshold. And I look for *better columns*, because that brings more than each trick with the balance.
N: Split first, then copy. This order is one of the most frequent traps in interviews and in real life.
@end

## Too simple, too complex {must}
| | Bias (too simple) | Variance (too complex) |
|---|---|---|
| Picture | It cannot learn the pattern | It learns the noise too |
| Training error | High | Low |
| Test error | High | High |
| Repair | Better columns, larger model | More data, regularization, simpler model |

```text file="Read these numbers aloud, and say what you do"
Training 71%   Test 70%      too simple. More data does NOT help. Better columns
Training 99%   Test 78%      too complex. More data helps
Training 85%   Test 84%      good. People reach 86%? Then stop
Training 80%   Test 91%      something is wrong: leakage, or the test is easier
```

### Regularization
It makes large weights expensive.

| Way | Effect | When |
|---|---|---|
| **L1** (sum of absolute values) | Many weights become exactly 0. It chooses columns | 500 columns, few are useful |
| **L2** (sum of squares) | All weights become small, none exactly 0 | Usual choice |
| **Stop early** | Stops when the test error rises | Networks, boosted trees |

**Why does L1 give zeros and L2 not?** With L2, the pull becomes weaker when the weight is near 0: the square of 0.01 is almost nothing. With L1, the pull has the same strength down to 0, so it arrives there.

## Trees, forests and boosting {must}
| | One tree | Random forest | Boosting |
|---|---|---|---|
| Idea | Questions: "Amount > 20,000? At night?" | 500 trees, each with other data and columns, and an average | Trees one after another, each repairs the mistakes of the ones before |
| Repairs | - | Variance | Bias |
| Danger | Learns by heart | Large, slow | Too many trees learn noise. Stop early |

**Why does the average of 500 bad trees help?** If their mistakes are *different*, they cancel out. So the forest gives each tree another random part of the columns. If all trees were equal, the average would bring nothing.

## Split the data without lying {must}
@steps
1. **Three parts:** training to learn, validation to choose, test to report. The test is used *once*.
2. **Split by time, if you predict the future.** Train on January to October, test on November. A random split lets the model see the future.
3. **Split by person.** If the same customer is in both parts, the model recognizes the customer and not the fraud.
4. **All preparation after the split.** Average, scaling, choice of columns: calculated only on the training part.
@end

**Leakage** is the most frequent reason for results that are too good. A column "blocked = yes" is written *after* the fraud was found. Question for each column: "Do I know this in the second when the payment happens?"

**Cross-validation:** cut the data into 5 parts, train 5 times, each time another part is the test. Good for small data. Not for time series without care.

## Is a probability really a probability? {must}
If the model says 80% for 1,000 payments, are 800 of them fraud? If yes, it is **calibrated**. Trees and networks are often not. You need it when you calculate with the number (costs, combining with other models). If you only sort, you do not.

Repair: take a separate part of the data, compare "said" and "real" in ten groups, and learn a small correction. The order of the cases does not change, only the numbers.

## Ten short answers {must}
Say each in two sentences. This is the form of the fast oral round.

| Question | Answer |
|---|---|
| Why scale the columns? | Distances and gradients are dominated by large numbers otherwise. Trees do not need it |
| What is the kernel trick? | Compare points as if they had many more dimensions, without calculating these dimensions |
| PCA in one sentence? | New axes along which the data differs most. Keep the first ones |
| Why ReLU and not sigmoid inside? | The slope of the sigmoid is nearly 0 at both ends, so deep layers learn nothing |
| Generative or discriminative? | Learn how the data looks, or only where the border is |
| Bagging or boosting? | At the same time against variance, one after another against bias |
| Curse of dimensionality? | With many dimensions, all points are about equally far away, so "near" loses its meaning |
| Parameter or hyperparameter? | Learned from data, or chosen by you before |
| Online and offline test? | Offline: old data, cheap. Online: real users, the truth. They can disagree |
| Correlation and cause? | Only an experiment, or very careful analysis, shows the cause |

## What goes wrong in production {must}
@story An invented incident: the model that stopped finding fraud
A fraud model works very well for four months, then recall falls from 80 to 45%. The reason: it *blocked* payments that it thought were fraud. So nobody could find out if they really were. The new training data contained only payments that had passed, and the model learned that its own blocked patterns do not exist any more.
@end

This is a **feedback loop**: the model changes the data from which it learns. Now 1% of the suspicious payments are let through by chance and checked by people. It costs money, and it is the only honest data. The same happens with recommendations, and with LLMs that learn from the thumbs of their users.

| What you see | Likely cause | What you do |
|---|---|---|
| Test 95%, production 70% | Leakage, or columns are calculated differently | Log the real inputs, compare with training |
| Slowly worse | The world has changed (drift) | Compare the columns by month, train again |
| Good on average, bad for one group | Few examples of this group | Look at each group, collect data |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Table data | Boosted trees first | Hard to beat | Text or pictures inside |
| Metric for rare things | Precision, recall, costs | Accuracy lies | - |
| Split | By time and by person | Honest | No time in the data |
| Before a complicated model | A simple rule as a comparison | "Amount > 50,000 at night" may be enough | - |

@say
"I begin with the costs of the two kinds of mistakes and a simple rule for comparison. For tables, I use boosted trees, and an LLM only to turn free text into columns. With rare events I look at precision and recall and choose the threshold by cost. I split by time and by customer, and prepare the data after the split. If the training is much better than the test, I need more data or less complexity. If both are bad, I need better information. And if a result is too good, I look for leakage first."
@end

### Research and sources
@refs
1. Grinsztajn et al., "Why do tree-based models still outperform deep learning on typical tabular data?", NeurIPS 2022. On 45 data sets of medium size, trees were better than networks, also after much tuning. [Paper](https://arxiv.org/abs/2207.08815)
2. Guo et al., "On Calibration of Modern Neural Networks", ICML 2017. Large networks were too confident, and a correction with a single number repaired most of it. [Paper](https://arxiv.org/abs/1706.04599)
3. Kapoor and Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science", Patterns 2023. The authors found leakage in studies from 17 fields. In one field, the advantage of complicated models disappeared after the repair. [Paper](https://www.cell.com/patterns/fulltext/S2666-3899(23)00159-9)
@end

## Spot the mistake {must}
@q "AUC is 0.98, so we can start."
With 1% fraud, precision can still be bad. Look at the numbers at *your* threshold.
@end
@q "Training and test are both 71%. We need more data."
More data repairs variance. Here the model is too simple, or the information is not in the columns.
@end
@q "We scaled all the data and then divided it into training and test."
The average contains the test data. Usually a small leak, but the habit leads to large ones.
@end

## Check yourself {extra}
@q Precision 90%, recall 30%. Describe this model to a manager.
"If it raises an alarm, believe it. But it misses seven of ten cases." You can lower the threshold: more is found, with more false alarms.
@end
@q A colleague tried 200 settings and reports the best result on the test set. What is wrong?
With 200 tries, one is good by luck. The test set was used to choose. The real result will be lower. A new, unused test set is needed.
@end
