group: Practice
title: Projects, behaviour and roles
lead: The rounds that candidates prepare least and that decide most often: telling your own project, talking about failure and values, discussing a paper, and knowing which role you are applying for.
---
## Which role is it? {must}
The same title means different things. Look at the first three tasks in the job description.

| Role | Daily work | Rounds that decide | Pages for you |
|---|---|---|---|
| **AI engineer, applied AI** | Build products with finished models: search, agents, tests | Coding, LLM system design, project | Retrieval, agents, quality, designs 2, 7, 8, 9, 15 |
| **ML engineer** | Train, deploy, operate models | ML basics, ML design, coding | [ML basics](#ml-basics), [Fine-tuning](#fine-tuning), [Releasing](#llmops) |
| **Inference, platform engineer** | Make models fast and cheap | Systems, performance, coding | Serving pages, designs 1, 4, 6, 11 |
| **Research engineer** | Experiments, large trainings | ML coding from scratch, debugging, basics | "Inside the model", "How models learn", [ML coding](#ml-coding), [Debugging](#ml-debugging) |
| **Research scientist** | New ideas | Own research, paper discussion, mathematics | All research sources on this site |
| **Forward deployed, solutions** | Build at the customer's place | Take a vague problem apart, a presentation, coding | Designs 2, 15, 16, 20, and this page |

**What candidates report about AI labs** (from public reports, not confirmed by the companies, and it changes): a timed coding test at the start, ML coding or debugging of a small transformer, a deep talk about one project, and at some labs an own round about values. At one lab, fast oral questions on basics. Rules for using AI tools in the interview differ from round to round. **Ask the recruiter for the format of each round.** This is normal, and they will tell you.

## Tell one project in depth {must}
"Tell me about a project you are proud of." Then 45 minutes of questions. Choose one that *you* know to the last detail, and not the most impressive one.

@steps
1. **The problem, in one sentence with a number.** "Support agents needed 9 minutes to find the right rule."
2. **Your part.** Say "I" for what you did and "we" for the rest. Interviewers listen for this.
3. **The first simple version,** and what was wrong with it.
4. **The hardest decision.** Two ways, why this one, what you gave up.
5. **What broke.** Every real project has a bad day. A project without one was not real, or you were not there.
6. **The result, measured.** Before, after, and how you know that your work was the reason.
7. **What you would do differently today.**
@end

```text file="Weak and strong, the same project"
Weak     "We built a RAG chatbot with LangChain, a vector database and GPT. It has 95% accuracy."

Strong   "Support agents searched 9 minutes for a rule. I built the search part. The first version found the right
          rule in 61% of the cases. I read 100 failures: half of them were tables that we had cut in the middle.
          I changed the cutting first, not the model: 61 to 82%. Then I added word search for product codes: 88%.
          The hardest decision was to leave out old documents. Two departments were against it. I showed them
          14 wrong answers that came from old pages. Time fell from 9 to 3 minutes, measured with 20 agents over
          four weeks. Today I would write the test set in week one and not in week five."
```

@live The interviewer digs into your project
I: 88%. How did you measure this?
Y: 200 real questions from the log. For each, a support agent marked the right rule. I counted how often it was in the first five results.
I: Is 200 enough to say that 88 is better than 82?
Y: Barely, if I only compare two averages. But I compared case by case: 15 questions were won and 3 lost. That is clear.
I: What was the biggest mistake that you made?
Y: I switched on the new index for everybody at once. One group had no rights for a folder, and for two hours they got empty answers. After that, we released to 5% first. It was my decision, and I had been warned.
I: If I called your colleague, what would she say about you?
Y: That I read failures before I change something. And that I sometimes work on a detail for too long. She stopped me twice.
N: Real numbers, the doubt about the numbers, a mistake with "I", and a weakness that sounds true. This cannot be invented in an interview.
@end

### Prepare your own project: fill this in
| Question they will ask | Your answer in two sentences |
|---|---|
| Why not a simpler solution? | |
| How many users, requests, documents? What did it cost each month? | |
| How did you know that it was good? | |
| What was the largest failure in production? | |
| What did you decide against others? What did they decide against you? | |
| What would break first at ten times the size? | |
| What was *not* your work? | |

**Company secrets:** do not tell them. Say "about 10 million documents" and "a large client". An interviewer who hears secrets of your present company knows what you will do with theirs.

## Behaviour questions {must}
They ask for *one* real situation. Four parts, two minutes: the situation, your task, what you did, what came out. Most people talk too long about the situation. Give it 20 seconds.

| Question | What they want to know | Good material |
|---|---|---|
| "A conflict with a colleague?" | Can you disagree without damage? | A technical difference, solved with a test |
| "A time when you failed?" | Do you take responsibility and learn? | A real failure with a change in how you work |
| "You had to decide with little information?" | Can you act and limit the damage? | A decision that could be undone, with a limit |
| "You were asked to do something you thought was wrong?" | Values, and courage | You said it early, with reasons, and offered another way |
| "Why us?" | Do you know what we do? | One product or paper, and one honest question about it |

```text file="A failure, told well"
"In March, I released a prompt change without the full test, because it was 'only one word'. For four hours, the
assistant answered in the wrong format, and an import failed for 3,000 orders. I went back in ten minutes after I
knew, but I noticed it only because a customer called. I repaired the orders with the operations team, wrote down
what happened, and added a rule: every prompt change runs the 50 quick cases. The rule has stopped two mistakes
since then. One of them was mine."
```

## The values round at AI labs {must}
Some labs ask how you think about the risks of AI. They do not test if you share an opinion. They look for honesty and careful thinking.

| Question | A weak answer | A better way |
|---|---|---|
| "What worries you about AI?" | "Nothing, people exaggerate" or "Everything" | One concrete risk, why it is hard, and what would convince you that you are wrong |
| "Would you delay a release for safety?" | "Yes, always" | "It depends on what can happen. I would write the limits before. If one is passed, I would delay, even if I am alone with this opinion. If not, I would release with less access" |
| "When did you change your mind?" | A small thing | Something that you had really believed, and the fact that changed it |

Read before: what the company has published about its rules for releases. And think about what you really believe. Learned answers sound learned.

## Discuss a paper {must}
In research rounds, you get a paper some days before, or you choose one. Prepare five answers:

@steps
1. **The claim in one sentence,** in your own words.
2. **The one experiment** that carries the claim. With what is it compared? Is this comparison fair?
3. **The weakest place.** Few cases? An old model? Did they tune their own method more than the other one?
4. **What you would do next.** One experiment, what you expect, and which result would prove you wrong.
5. **What it means in practice.** Would you use it on Monday?
@end

```text file="Example: DPO"
Claim          You can learn from comparisons without a separate judge model.
Experiment     Summaries and dialogues, compared with PPO. A model was the judge.
Weak place     Small models. And PPO is difficult to set up: was the comparison fair? A later paper says no.
Next           Same data, PPO tuned with the same effort, tasks with a check and not only taste.
Practice       Yes for style, because it is simple. For code I would test both.
```

## Take a vague problem apart {must}
In rounds for applied roles you hear: "A hospital wants to use AI. What do you do?" It is a test of your *questions*.

@steps
1. **Who has the pain, and how do they work today?** "Doctors write reports for two hours in the evening."
2. **What is a good day worth?** Hours, money, mistakes.
3. **What must never happen?** A wrong medicine in a report.
4. **What data exists, and who may see it?**
5. **The smallest useful version in two weeks.** "A draft for one kind of report. The doctor signs."
6. **How will you know that it works?** "Minutes for each report, and corrections for each report."
7. **What comes next, if it works?**
@end

@live A customer round
I: I am the head of a bank. I want an AI agent that talks to all our customers.
Y: What do customers call about most, and what does a call cost you today?
I: Lost cards, balance, loans. About 90 rupees for each call. 200,000 calls a month.
Y: Then I would begin with lost cards. It is urgent for the customer, the steps are always the same, and a mistake can be undone: a blocked card can be opened again. Loans I would leave to people, because there the wrong sentence is expensive. If half of the 40,000 calls about cards are solved by the assistant, that is 1.8 million rupees a month.
I: My competitor has announced an agent for everything.
Y: You can say something stronger: "Lost card? Blocked in 40 seconds, at any time, in 9 languages." In three months we know from real numbers which topic comes next. I would like to hear 20 real calls this week, before I write any code.
N: Two questions, then a choice with a reason and a number. And the wish of the customer was not refused. It was made smaller and better.
@end

## Your questions at the end {must}
"Do you have questions for us?" is a part of the test. Good ones show how you would work there:

- "What is the most important thing that broke in the last three months?"
- "How do you decide that a model or prompt is good enough to release?"
- "What would a very good first half-year of this person look like?"
- "What have you stopped doing, because models became better?"

## Two weeks before the interview {must}
| Days | What |
|---|---|
| 1 | Ask the recruiter for all rounds, times, tools and rules |
| 2 to 3 | Write your project with the seven steps. Say it aloud, 5 minutes |
| 4 to 8 | Each day: one ML program with a timer, 15 questions from the [question bank](#questions), one concept page |
| 9 to 11 | Three designs of this site that fit the role, 45 minutes each, recorded |
| 12 | A friend asks you about your project for 30 minutes and tries to find holes |
| 13 | Read what the company published in the last months. Prepare two questions |
| 14 | Nothing new. Sleep |

@say
"I can tell you about one project in depth. The problem was X, with this number. I was responsible for Y. The first simple version reached Z, and I found the reason by reading the failures. The hardest decision was between A and B. I chose B because of this measurement, and we gave up C. This broke in production, and this is what we changed. The result was measured in this way. Today I would begin with the test set."
@end

### Research and sources
@refs
1. S. Teki, "OpenAI vs Anthropic vs DeepMind Interviews (2026)". A career coach collects reports from his clients and from public posts, more than 500 rounds. What it means for you: useful as a picture of the formats, but it is one person's collection, and the companies have not confirmed it. [Article](https://www.sundeepteki.org/advice/openai-vs-anthropic-vs-deepmind-interviews-2026)
@end

## Spot the mistake {must}
@q "We used the newest agent framework with five agents and a vector database."
This is a list of tools. What was the problem, what did you decide, and how do you know that it worked?
@end
@q "My weakness is that I am a perfectionist."
Everybody says this. Name something real, and what you do about it.
@end
@q "I never had a conflict at work."
Then you did not decide anything important, or you do not notice it. Both sound bad.
@end
