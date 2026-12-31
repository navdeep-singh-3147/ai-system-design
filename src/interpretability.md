group: Concepts: safety and research
title: Looking inside a model
lead: Probes, features, sparse autoencoders and circuits. What researchers can really see inside a model today, what they cannot, and what an engineer can use.
---
## The question behind this page
A model refuses a loan or writes a strange answer. "Why?" We can see all its billions of numbers and still not read them. The field that tries to read them is called **interpretability**. You need the basics for AI labs. For other companies, one honest answer is enough: what works, and what does not yet.

@html
<div id="lvUI"></div>
@end

## Why it is hard: one number, many meanings {must}
The first idea is simple: look at one place (a **neuron**) and see when it is active. If it is active for dogs, it is the dog neuron.

```text file="A typical neuron in reality"
Active for:   legal texts in French     the number 7     the word "however"     pictures of cars
```
Most neurons are like this. The reason is called **superposition**: the model knows far more things than it has places. So it stores each thing as a *direction*, a mix over many neurons, and uses each neuron for many things.

```text file="How 3 things fit into 2 numbers"
"dog"     = [ 1.0,  0.0]
"legal"   = [-0.5,  0.87]
"music"   = [-0.5, -0.87]
Three directions, 120 degrees apart. They disturb each other a little.
That is fine as long as dog, legal and music rarely appear at the same time.
```
This works because most things are *rare*: a text about dogs is usually not also about law and music. So the task is to find the directions, and not to look at single neurons.

### Measured: a model that squeezes 20 things into 5 places
Superposition sounds like a theory. You can watch it happen. I trained a tiny model that must store **20 things in only 5 numbers** and then give them back. The only thing I changed was how often each thing appears.

```text file="How many of the 20 things are stored? (measured)"
Each thing is present in        Stored
100% of the examples             5 of 20        one place for each. Clean, and 15 things are thrown away
 30%                            10 of 20
 10%                            15 of 20
  3%                            19 of 20
  1%                            20 of 20        all of them, mixed over the 5 places
```
If everything is always there, two things in one place would disturb each other all the time. So the model keeps the 5 most important ones, each in a clean place. If things are *rare*, two of them almost never meet, and the model risks the mix. In language, nearly everything is rare: a certain name, a certain error message, a certain city. **So a language model will always mix.** That is the reason why you cannot read single neurons, and it is not a mistake of the training.

It also explains why the next tools look for directions, and why an SAE needs far more places than the model has numbers.

## Four tools, from simple to deep {must}
| Tool | Question | How | What it proves |
|---|---|---|---|
| **Probe** | Is the information there? | Train a tiny classifier on the inner numbers: "is this sentence true?" | It is *there*. Not that the model uses it |
| **Logit lens** | What would the model say now, if it stopped here? | Take the numbers of block 20 and use the last step on them | How an answer grows from block to block |
| **Patching** | Which part is the *cause*? | Copy the inner numbers of one run into another, and see if the answer changes | Cause and effect. The strongest |
| **Sparse autoencoder (SAE)** | Which things does it know? | Unmix the numbers into many thousand directions, of which only a few are active | Names for directions, with care |

```text file="The logit lens for 'The capital of Maharashtra is' (typical picture)"
After block 10     " the"
After block 20     " a city"
After block 26     " Pune"          near, but wrong
After block 30     " Mumbai"
```

### Patching, step by step
@steps
1. Run A: "The Eiffel Tower is in" → "Paris".
2. Run B: "The Colosseum is in" → "Rome".
3. Run B again, but copy the inner numbers from run A at *one* place: block 15, last word of the name.
4. Does B now say "Paris"? If yes, this place carries the information. If not, try another.
@end

With this method, researchers found that many facts are looked up in the middle blocks, in the feed-forward parts, at the last word of the name. Then they changed single facts there.

@live The interviewer checks your judgment
I: A probe finds "this customer is a woman" inside our credit model with 94%. Does the model use it?
Y: Not proven. The information is *there*. It can be there because names contain it. To know if it is used, I change it: I exchange the direction in the inner numbers, or simpler, I change the first name in the input and compare the decision. If the decision changes, it is used.
I: You need a tool for the bank supervision. Probe, SAE or something simpler?
Y: Something simpler. For a legal decision, I would not explain a large model from inside. I would use a model whose reasons can be calculated, and test with pairs of equal cases that differ in one thing. Interpretability is good for finding problems. It is not yet good enough as a legal proof.
N: "There" is not "used". This difference is the most important one in the field, and it fits every question about it.
@end

### Build a probe yourself, with all traps
You want to know during the writing if an answer will be wrong. With an open model, this is a day of work:

@steps
1. **Data.** 4,000 questions with known answers. Let the model answer, and mark each answer right or wrong.
2. **Collect the inner numbers.** For each answer, take the 4,096 numbers after block 20, at the last token of the *question*, before the first word of the answer.
3. **Train** a logistic regression from 4,096 numbers to "will be wrong". It takes seconds.
4. **Try several blocks.** Early blocks know only words, the last ones only the next token. The middle is usually best.
5. **Test on other topics.** Train with geography and history, test with medicine.
@end

```text file="Results (typical picture, invented numbers)"
Block                                    5       12      20      28
Right, same topics                      58%     74%     83%     79%
Right, new topics                       51%     66%     76%     70%        <- report this line

Simple comparison: length of the question     61%
Simple comparison: chance of the first token  72%
```
Without the last two lines, "76%" sounds great. With them, you see that the probe is only 4 points better than a number that you get for free. **Always compare a look inside with a simple look from outside.** This is the most frequent weakness of such projects.

### A patching result, and how to read it
The question: *where* does the model store the city of the Eiffel Tower on the way through? Copy the inner numbers of run A (Eiffel Tower) into run B (Colosseum), one place at a time, and look how often B now says "Paris":

```text file="'The Colosseum is in the city of'  -  share of 'Paris' after copying one place (typical picture)"
                        "The"    "Colos"   "seum"    "is"    "in"   "the"   "city"   "of"
Block  2                  0%       31%       44%      0%      0%     0%       0%      0%
Block  8                  0%        6%       89%      0%      0%     0%       0%      0%
Block 16                  0%        0%       71%      1%      0%     0%       2%     12%
Block 22                  0%        0%        8%      0%      0%     0%       3%     85%
Block 30                  0%        0%        0%      0%      0%     0%       0%     99%
```
Read it from top to bottom, like a map. In the early blocks, the information is at the *name*. Near block 8, everything is collected at its **last part** ("seum"). Between block 16 and 22, it moves to the last word of the sentence, where the answer will be written. So there are two events: *looking up* the fact at the name, and *carrying* it to the end. The first is done by feed-forward parts, the second by attention.

**Two mistakes that make such a map worthless:** if both sentences do not have the same number of tokens, you copy to the wrong place. And if you replace numbers by zeros and not by numbers of another real run, you break the model in a way that never happens in real life. Then *every* place looks important.

### From the map to a use
Such maps are not only for papers. A team saw that its assistant named the wrong *company* in long contracts. Patching showed that the right name was found in the middle blocks, and that it was lost on the way to the end when a second company name stood near the question. The repair needed no training: the prompt now repeats "Our client is X" directly before the question.

## Unmixing: sparse autoencoders {must}
@flow How an SAE makes readable directions. Click a box.
col: a|Inner numbers|4,096, mixed|bx|Taken from one place in the model, for millions of tokens.
col: b|Make wide|100,000 places|b|Each place should stand for one thing.
col: c|Only a few|about 50 active|r|A penalty forces nearly all places to zero. This makes them clean.
col: d|Rebuild|4,096 again|a|Must be nearly equal to the start. Else something was lost.
col: e|Give names|by examples|t|Look at the texts in which place 31,412 is active. All about the Golden Gate Bridge? Then this is its name.
edge: a>b, b>c, c>d, c>e
@end

In 2024, researchers found millions of such directions in a large commercial model: cities, errors in code, flattery, secrets. If they made the direction for the Golden Gate Bridge very strong, the model spoke about the bridge in every answer. This is called **steering**.

**The critical side.** You should know both:

| What is promising | What is not solved |
|---|---|
| Finds things that nobody looked for | A part of the inner numbers is not explained and is lost in the rebuild |
| Works on large models | A name such as "fraud" is given by people from examples. It can be too narrow or too wide |
| Can be used to watch a model | In some tests, SAEs were not better than simple probes, or than versions with random directions |

So in 2025 and 2026, the field became more careful. A good answer names one success and one doubt.

**Circuits.** The next question is how directions are connected: which one causes which. With such maps, researchers showed for some examples that a model plans the rhyme *before* it writes the line, and that it uses partly the same steps in different languages. But each map covers only a small case and needs much work.

### From an SAE direction to a claim
You find place 31,412, and its 20 strongest examples are all about refunds. May you call it "refund"? Not yet. Four tests make a name trustworthy:

| Test | Question | Example of a failure |
|---|---|---|
| **Weak examples** | What is in the texts where it is only a little active? | "Money back", but also "come back" and "background" |
| **The other direction** | Of 100 new texts about refunds, in how many is it active? | Only in 35. There are other places for the rest |
| **Change it** | If you switch it off, does the model speak less about refunds? | Nothing changes. It was there, but not used |
| **Chance** | Do random directions give equally nice examples? | Yes. People find a pattern in everything |

```text file="How to steer, and its price (typical picture)"
Strength of the direction      What happens
0                              normal
4                              mentions refunds a little more often
10                             speaks about refunds in each answer
20                             broken sentences: "refund the refund of refunds"
```
Between "no effect" and "broken" there is only a small useful area. It is different for each direction and each model. That is why a clear sentence in the prompt is still the better tool for most products.

@live The interviewer asks what you would do with a result
I: You found a direction for "the user is angry" in our support model. What can we do with it?
Y: Three things, from safe to risky. Watch: measure for each day how many users are angry, without a second model. Decide: if it is high for three messages, offer a person. Steer: make the model calmer. I would do the first two.
I: Why not the third?
Y: The direction may hold more than anger, for example "short messages" or "capital letters". If I push against it, the answers may become long or strange. For a calmer tone, I write a sentence in the prompt and test it.
I: How do you check the first use?
Y: 500 messages, judged by people as angry or not, with sarcasm and with Hinglish. And I compare with the simplest idea: a small classifier on the text. If that is as good, I use it, because it also works after we change the model. The direction does not.
N: The last sentence is practical: everything from inside a model is lost with the next model.
@end

## What can an engineer use today? {must}
| Task | What works | Effort |
|---|---|---|
| Notice dangerous or false answers early | **A probe** on the inner numbers, with some thousand examples. Costs almost nothing for each request | Days. Only with open weights |
| Find out why a prompt fails | Change parts of the input and compare. No look inside needed | Hours |
| Change the tone a little | Steering with one direction: the average of friendly texts minus the average of unfriendly ones | Hours. Test side effects |
| Prove that a model is fair | Pairs of equal cases | Days |
| Explain one answer to a customer | Show the *sources* | You have it already |

```text file="A probe as a cheap guard (example)"
Second model that reads each answer         + 200 ms, + 15% cost
Probe on block 20 while the answer is written   + 0.1 ms, nearly free         finds 88% as much
Together: the probe looks at everything, the second model only at the 3% that look suspicious
```

@live The interviewer asks for an experiment
I: You believe that our model notices when it is being tested. How would you examine this?
Y: I collect two groups of prompts: tests, and real work that looks similar. First question: is the difference inside? A probe tells me. But it may only see the *style* of our tests, so I also use tests that were written by other people. Second question: does it use it? I find the direction and remove it from the inner numbers, and then I look if the behavior in tests changes.
I: And if the behavior gets worse without this direction?
Y: Then our test results were too good, because a part of the good behavior came from "this is a test". That would be an important result, and I would first try to break it myself: other blocks, a random direction with the same size as a comparison.
N: A question, two steps (there, used), a comparison with a random direction, and a doubt about the own result. This is what a research interview wants to see.
@end

## What goes wrong {must}
@story An invented incident: the lie detector
A team trains a probe that finds "the model is lying" with 96%. They want to use it as a guard. A colleague tests it with texts in which somebody *speaks about* lies, such as a detective story. The probe is active all the time. It had learned "the topic is lying".
@end

| Mistake | Protection |
|---|---|
| The probe learned the topic or the style | Test data from another source, with the same topic in both groups |
| "This part is active, so it is the cause" | Change it and look at the result |
| You see what you hope to see | Compare with random directions and with an untrained model |
| One beautiful example | Count over hundreds of cases |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Explanation for customers or law | Sources and simple models | Inside views are not exact enough | The methods become proven |
| Cheap guard with open weights | A probe plus a second model | Fast, covers everything | You have only an API |
| Claim about a cause | Only after a change (patching) | "There" is not "used" | - |

@say
"A model stores more things than it has neurons, so each thing is a direction over many neurons. That is why single neurons are hard to read. A probe shows that information is there, and only a change, called patching, shows that it is used. Sparse autoencoders unmix the numbers into many readable directions, and this works on large models, but a part is lost and some tests found simple methods equally good. Today I would use probes as cheap guards and pairs of cases for fairness, and I would not use a look inside as a legal explanation."
@end

### Research and sources
@refs
1. Elhage et al., "Toy Models of Superposition", 2022. Small models that must store more things than they have places put them into overlapping directions, if the things are rare. [Paper](https://arxiv.org/abs/2209.10652)
2. Templeton et al., "Scaling Monosemanticity", Anthropic, 2024. Millions of directions in a large commercial model, with the bridge experiment. The authors also describe what is missing. [Article](https://transformer-circuits.pub/2024/scaling-monosemanticity/)
3. Meng et al., "Locating and Editing Factual Associations in GPT" (ROME), NeurIPS 2022. Patching showed where facts are looked up, and the authors changed single facts. Later work found that the best place to change is not always the place that patching shows. [Paper](https://arxiv.org/abs/2202.05262)
4. Lindsey et al., "On the Biology of a Large Language Model", Anthropic, 2025. Maps of the steps for some examples, such as planning a rhyme. [Article](https://transformer-circuits.pub/2025/attribution-graphs/biology.html)
5. Korznikov et al., "Sanity Checks for Sparse Autoencoders: Do SAEs Beat Random Baselines?", 2026. Simple versions with random parts were nearly as good in several usual tests. What it means for you: always ask what a method is compared with. [Paper](https://arxiv.org/abs/2602.14111)
@end

## Spot the mistake {must}
@q "The attention shows that the model looked at the word 'woman', so it discriminated."
Looking is not using. Change the word and compare the decisions.
@end
@q "We found the honesty neuron."
Probably it does several things. Look at many texts in which it is active, also at the weak ones.
@end
@q "The probe has 96%, so the model knows that it is lying."
Perhaps the probe found the topic, the length or the style. Test with other data.
@end

## Check yourself {extra}
@q A classifier for spam uses the inner numbers of a language model and is excellent. Have you explained the language model?
No. You have shown that information about spam can be read from its numbers. You do not know if the model itself ever uses it.
@end
@q Why must only a few places of an SAE be active at once?
If all may be active, there are many ways to rebuild the numbers, and the places mean nothing. With few, each one must stand for something clear.
@end
@q In my table, why does the model store only 5 things if all are always present?
It has 5 numbers. Each clean direction needs one. A sixth thing would disturb another one in *every* example, and that costs more than leaving it out. So the least important 15 are dropped.
@end
@q A paper says: "We removed the deception feature, and the model became honest: 71% to 88%." Name three questions.
What happens if you remove a *random* direction of the same size? Did other abilities fall (is it only less talkative)? And how was "honest" measured, on the same data that was used to find the direction?
@end
