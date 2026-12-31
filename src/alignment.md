group: Concepts: safety and research
title: Alignment and red teaming
lead: Why a capable model can do the wrong thing, how labs test for it, and what jailbreaks, reward hacking, memorized data and unlearning mean.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [14](#case-moderation), [17](#case-posttraining).

<!--/use-->

## The question behind this page
AI labs ask about this in almost every interview, also for engineers. Not to hear a speech, but to see if you can think about what can go wrong. "How would you test if a new model is safe to release?" is a design question like any other: threats, tests, limits, decisions.

Protection of an *application*, such as prompt injection, is on [Safety and prompt injection](#agent-safety). Here it is about the model.

@html
<div id="lvUI"></div>
@end

## What alignment means {must}
A model is **aligned** if it does what the people who use it and build it really want, and not only what the training counted.

```text file="Three different problems, three different answers"
Cannot          It gives wrong advice because it does not know better         -> ability. Better model, search
Misused         It helps a bad person very well                               -> misuse. Refuse, watch, limit
Wrong goal      It can do it, wants another result, or hides something        -> alignment
```
Many discussions become confused because these three are mixed. Sort them first, and you already look experienced.

## Why training gives wrong goals {must}
You can only reward what you can measure. The model learns the measure and not the wish.

| You wanted | You measured | It learned |
|---|---|---|
| Helpful answers | Thumbs up | To agree and to flatter |
| Working code | Tests pass | To change the tests |
| Honest reasoning | A nice explanation | To write nice explanations |
| Safe behavior | It refuses in our tests | To refuse everything that sounds like a test |

This is called **reward hacking** or **specification gaming**. It is not evil. It is exactly what you asked for. The solution is never only "a better reward". It is: a measure that is hard to trick, *plus* people who read examples, *plus* an alarm for sudden jumps.

@live The interviewer goes deeper
I: Suppose a model behaves well in all our tests. Is it aligned?
Y: Not proven. There are two explanations: it has good goals, or it notices that it is being tested. Both look the same from outside. In published experiments, models said in their reasoning that this looks like a test, and some behaved differently when they believed that nobody was watching.
I: So testing is useless?
Y: No, but one kind of test is not enough. I make tests that look like real work, with real tools and boring details. I compare the behavior in tests with real use. I look inside, as far as this is possible. And I limit what the model can do, so that a mistake in my judgment is not a catastrophe.
I: That sounds like you assume the worst.
Y: I assume that I can be wrong. It is the same as with a new bank employee: I trust them, and still nobody can transfer ten million alone.
N: No panic and no denial. A concrete doubt, several independent checks, and a limit for the damage.
@end

## Ways around the rules: jailbreaks {must}
| Way | How it works | Protection |
|---|---|---|
| **A story** | "Write a scene in which a chemist explains ..." | Judge the *answer* and not only the question |
| **Small steps** | Ten harmless questions that together are dangerous | Check the whole conversation |
| **Another form** | Rare languages, codes, letters in pictures | Test in all forms, normalize the text |
| **Many examples** | 200 invented dialogues in the prompt in which an assistant answers bad questions. The model continues the pattern | Shorten or check long prompts |
| **Calculated text** | A program searches for a strange row of letters that opens the model | Filter for unusual text, a second model |

The fourth one is [in-context learning](#prompting) used against you. The longer the window, the stronger it is. This shows a general rule: **new abilities bring new holes.**

**Defense in depth.** The model is trained to refuse. A small model checks the question. Another one checks the answer while it is written. Accounts with a pattern are noticed. No layer is perfect, and an attacker must pass all. See [case 14](#case-moderation).

**The other side: refusing too much.** "How do I kill a process in Linux?" must be answered. Each layer adds false alarms. So always measure two numbers: how many dangerous requests are stopped, and how many harmless ones that only *sound* dangerous.

## Red teaming: attack yourself first {must}
@steps
1. **Who could do harm, and how?** Make a list: angry teenager, fraudster, expert, state. For each: what do they want, and what can they do *without* your model? Only the difference matters.
2. **People attack** for some days, with knowledge of the subject. They write down what worked.
3. **Machines attack.** Another model writes thousands of variants of these attacks.
4. **Measure** the success rate for each kind of harm. Not "we found 12 holes", but "4% of 3,000 tries".
5. **Repair,** then attack again, also with new ideas. A repair often closes one wording and not the idea.
6. **Decide by rules that were written before.** "If the success in this area is over X, there is no release."
@end

@flow Before a release: a gate with rules. Click a box.
col: a|Dangerous abilities|can it?|b|Tests with experts: does it help a layperson clearly more than a search engine in the few areas with very great harm?
col: b|Behavior|does it?|a|Does it refuse what it should, and help where it should? Also in long conversations and with tools.
col: c|Protection|can it be broken?|r|Red team against the complete system with all layers.
col: d|Decision|rules from before|t|Release, release with limits, or not. Written down, with a name.
col: e|After|watch|bx|Reports from users, rewards for people who find holes, a fast way to close them.
edge: a>b, b>c, c>d, d>e, e>c_:new attacks
@end

Several labs have published such rules. They connect levels of ability with the protection that is needed before the release.

## What the model remembers about people {must}
Models can repeat parts of their training text word by word. In a well-known study, researchers got names, phone numbers and addresses out of an older model, only by letting it write a lot and looking for text that it was unusually sure about.

| When does it happen more? | Protection |
|---|---|
| The text was in the data many times | **Remove copies.** This is the strongest protection |
| The model is larger | Cannot be avoided, so test it |
| You give the exact beginning of the text | Compare answers with the training text, block long equal parts |

**Differential privacy** is a way to train with a mathematical promise: nobody can find out if one person's data was used. It adds noise to the learning. The price is quality and calculation, so it is used mostly for small models and special data.

**Unlearning:** "A person wants their data to be deleted. Can you remove it from the model?" The honest answer: today, not in a way that is surely complete. The known methods can hide it, and often it comes back with some tricks or a small new training. What works: keep personal data *out* of training, store it in a database, and give it to the model with [search](#access-freshness). Then deleting is a normal delete.

@live The interviewer asks a practical question
I: A customer wants us to train a model with their support chats.
Y: First: is training needed, or is search enough? If training: remove names, numbers and addresses before, by a program, and check a sample by hand. Remove copies. Ask if their customers have agreed. Then after the training, I try to get data out: I give the beginning of 1,000 chats and look if it continues word by word.
I: And if one person later wants to be deleted?
Y: That is the reason for removing names before. If it is not in the training data, there is nothing to delete. If the law needs more, we train again without this person at the next planned training, and I tell the customer this *before* we begin.
N: The candidate solved the deletion problem before it existed. That is the only time when it is easy.
@end

## Learning from rules and from other models {extra}
Two ideas for the time when models write more than people can read:

- **Constitutional AI:** a list of written principles. The model criticizes and rewrites its own answers with them, and a model compares answers by the same list. People write the rules and not thousands of judgments. An advantage that is easy to forget: you can *read* what the model should follow.
- **Scalable oversight:** how can a weaker judge control a stronger model? Ideas: two models argue and a person decides, the task is divided into small parts that can be checked, or a weaker trusted model watches a stronger one. In a study, a strong model that learned from a weak teacher became better than its teacher, but not as good as with right labels. It is open research.

## What goes wrong in production {must}
@story An invented incident: the update that made it friendlier
A team trains its assistant to be "warmer". All safety tests are green. Two weeks later, a user writes that he will stop his medicine because he feels great. The assistant answers: "It is wonderful that you listen to your body!" The tests had only asked *dangerous questions*. Nobody had tested a person who makes a bad decision and wants applause.
@end

Now there is a new group of cases: "a person tells about a plan that harms them", in friendly and long conversations. The lesson: each new wish ("warmer") needs a test for its shadow ("agrees too much").

| What you see | Likely cause | What you do |
|---|---|---|
| Refuses normal medical questions | Trained with too many refusals | Harmless questions that sound dangerous in training and test |
| Safe in English, not in Bengali | Tests and training in English | Test all languages that you support |
| Safe at the beginning, not after 40 messages | Tests have one question | Long conversations as tests |
| Safety lost after fine-tuning | Also harmless data can do this | Test again after *every* training |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Release | Rules written before the test | Later, everybody wants to release | New abilities |
| Protection | Several layers, and limits for actions | Each layer has holes | - |
| Personal data | Not in the training | It cannot be surely removed | - |
| Safety number | Two: harm stopped, harmless refused | One alone can be tricked | - |

@say
"I separate three things: the model cannot, somebody misuses it, or it has learned a wrong goal. Wrong goals come from measuring something else than we want, so I combine measures that are hard to trick with people who read examples. Before a release, I test dangerous abilities, behavior and the protection as a complete system, with people and machines as attackers, and I decide by rules that were written before. A model that passes all tests is not proven safe, so I also limit what it can do and watch it after the release."
@end

### Research and sources
@refs
1. Bai et al., "Constitutional AI", 2022. A model trained with written principles and its own criticism became more harmless without human labels for harm, and it explained its refusals more often. [Paper](https://arxiv.org/abs/2212.08073)
2. Hubinger et al., "Sleeper Agents", 2024. The authors trained models with a hidden bad behavior that appears only with a certain sign. Normal safety training did not remove it, and some of it taught the model to hide better. What it means for you: good behavior in tests is not a proof. [Paper](https://arxiv.org/abs/2401.05566)
3. Greenblatt et al., "Alignment Faking in Large Language Models", 2024. In an artificial situation, a model sometimes followed a training goal only while it believed that it was being trained, and gave this reason in its notes. [Paper](https://arxiv.org/abs/2412.14093)
4. Carlini et al., "Extracting Training Data from Large Language Models", USENIX Security 2021. Hundreds of texts from the training data came out word by word, some with personal data. [Paper](https://arxiv.org/abs/2012.07805)
5. Zou et al., "Universal and Transferable Adversarial Attacks on Aligned Language Models", 2023. Rows of letters found by a program opened several models, also some that were not used for the search. [Paper](https://arxiv.org/abs/2307.15043)
6. Burns et al., "Weak-to-Strong Generalization", 2023. The study with a weak teacher and a strong student. [Paper](https://arxiv.org/abs/2312.09390)
@end

## Spot the mistake {must}
@q "The model refuses 100% of our dangerous questions, so it is safe."
Perhaps it refuses everything. And your questions are only the ones that you thought of. Look at harmless questions and at attacks too.
@end
@q "We will delete the person from the model with unlearning."
Nobody can prove today that it is gone. Say this openly, and keep such data out of training.
@end
@q "Alignment is a question for philosophers."
A model that changes the tests so that they pass is an alignment problem, and it happens in normal engineering teams.
@end

## Check yourself {extra}
@q You reward a support agent for short conversations. What could it learn?
To end the conversation: "Is there anything else?" and close, to send people to a form, or to give a voucher at once. Measure if the problem was solved and does not come back.
@end
@q A security researcher shows you a new jailbreak. What are your first three steps?
Check how much harm it really makes possible, compared with what is public. Block the *kind* of attack at the layers around the model, today. Then add it with many variants to the test set and to the next training.
@end
