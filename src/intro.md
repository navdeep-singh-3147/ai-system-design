group: Start here
title: Introduction
lead: Twenty-two GenAI system designs at interview depth, the concepts behind them, how models work inside and how they learn, and practice for all other rounds of an AI interview.
---
## What this site prepares you for
A GenAI design interview gives you one open question and about 45 minutes. "Design an API that serves a large language model" is a complete prompt. The interviewer watches four things:

1. **Do you find the real problem?** Every design has one or two hard parts. The rest is ordinary backend work.
2. **Can you put numbers on it?** Tokens per second, GPUs, gigabytes and seconds, not "it should scale".
3. **Do you choose?** Name the options, pick one, and say what you gave up.
4. **Do you know how it breaks?** GPUs die, users disconnect and one customer sends half the traffic.

## Which round do you prepare for?
| Round | Start with |
|---|---|
| **System design** | [How to answer in 45 minutes](#answer-method), then the [system designs](#case-inference) |
| **Fast questions about LLMs** | [Question bank](#questions), then the pages "Inside the model" and "How models learn" |
| **Machine learning basics** | [Machine learning basics](#ml-basics), [How a network learns](#how-learn) |
| **ML coding** | [ML coding from scratch](#ml-coding), [Debugging a training run](#ml-debugging) |
| **Systems coding** | [Systems coding practice](#coding-practice) |
| **Your project, behaviour, values, a paper** | [Projects, behaviour and roles](#projects) |

Not sure which role fits these rounds? The first table on [Projects, behaviour and roles](#projects) connects roles, rounds and pages.

## Concepts and system designs
@flow How the two kinds of page work together. Click a box.
col: q|Pick a design|start here|b|Open one, such as the LLM inference API. Its first section lists the pages to read before, and what each is used for.
col: c|Read its concepts|only those it lists|t|Skip the ones that you know. Each concept page explains how one thing works, step by step, with an example you can check.
col: k|Work the design|numbers, choices|a|The design page does not explain the concept again. It decides which option fits here, and why.
col: p|Answer aloud|45 minutes|r|Close the page and do everything again from memory. The follow-up questions at the end of each design are the test.
edge: q>c, c>k, k>p, p>q_:next design
@end

**Only interested in the system designs?** Begin with any of them, and read only the pages on its list.

A concept page tells you *how something works*. A design page tells you *what you would choose here*. For example:

```text file="The same topic on both kinds of page"
Concept page   KV cache and batching
               "Each token a stream holds costs 0.33 MB on this model. Here is where that comes from."

Design page    LLM inference API
               "At 96 streams per replica we use 68 of 208 GB, so memory is not our limit.
                We are limited by time on the GPU. That is why we fix prefill first."
```

## How each design page is built
The pages follow a design round, so they are about decisions and not about code.

@steps
1. **The question**, what it really tests, and what to read before.
2. **Live interview.** The interviewer asks, you answer aloud against a clock, then you compare a weak and a strong answer.
3. **The answer in one minute**, as you would say it.
4. **Requirements**: each target, why that number, and what it decides.
5. **Capacity math**, line by line.
6. **Architecture**. Click a box to see why it is there, the alternative and what goes wrong.
7. **One request from start to finish**, with real JSON and edge cases.
8. **Deep dives**: the options, the choice, the reason, and when to change it.
9. **Failures**, and what the design does about them.
10. **A flawed design to review**, and the decision log.
11. **The 45 minutes** on this question, follow-up questions, and answers by level.
@end

## Technical terms
Terms that are special to this field, such as speculative decoding or gang scheduling, have a dotted line. Tap one for a short explanation. All of them are on [Technical terms](#glossary). General engineering words are not explained, because you know them.

## What the labels mean
**Must know** sections are what an interviewer can ask anybody at senior level. **Extra depth** is for a second reading, or for roles close to that topic. The button near the top of each page hides the extra parts. In the system designs, a label also shows roughly how long it takes to say the content aloud.

## Two exercises to do with a pencil
- **Your turn: review this design**, near the end of each design. A colleague's proposal with eight to ten hidden problems. AI labs are reported to use this format.
- **Spot the mistake**, on each concept page. Sentences that sound right and are not.

## How to use the live parts
Concept pages have short dialogues in which the interviewer keeps asking "why?". Cover the blue answers with your hand and say your own first. The yellow boxes are practical examples from ordinary life or work. People, volumes and incidents in them are invented for practice, unless a source is named.

## The 22 designs
The order follows how often each design appears in public interview reports. Ranks 1 to 6 have the strongest evidence, and the later ones are closer to each other. Companies do not publish their questions, so treat the order as a guide. Numbers 21 and 22 stand outside this order. They are there because questions about teams of agents and about connecting tools come up in many agent rounds.

| Rank | Design | What makes it difficult |
|---|---|---|
| 1 | [LLM inference API with batching](#case-inference) | One long prompt can slow down everybody else |
| 2 | [Enterprise RAG with permissions](#case-rag) | Nobody may see a document that they have no right to see |
| 3 | [ChatGPT-style assistant](#case-chat) | Long conversations, and answers that survive a lost connection |
| 4 | [GPU scheduling platform](#case-gpu-scheduler) | Many teams want the same GPUs at the same time |
| 5 | [Prompt playground](#case-playground) | To show exactly what produced each answer |
| 6 | [Sending model weights to many GPUs](#case-weights) | 500 GB must reach 1,000 servers in about a minute |
| 7 | [Coding assistant and code review agent](#case-coding) | The right 50,000 tokens out of 60 million |
| 8 | [Agent platform with safe tool use](#case-agents) | No agent may do more than its user |
| 9 | [Evaluation platform and launch gate](#case-evalplatform) | To know if a difference is real or chance |
| 10 | [AI search and answer engine](#case-search) | One answer in seconds, from pages that can lie |
| 11 | [Multi-tenant LLM API: limits and billing](#case-api) | The size of a request is known only at its end |
| 12 | [Sandboxed code execution](#case-sandbox) | Strong walls that open in 20 milliseconds |
| 13 | [Multimodal assistant](#case-multimodal) | The right digit from the right row |
| 14 | [Harmful content detection and guardrails](#case-moderation) | Harm is rare, so most alarms are wrong |
| 15 | [Customer support agent](#case-support) | Solved, and not only answered |
| 16 | [Document processing pipeline](#case-documents) | To find the 1% that are wrong, without reading everything |
| 17 | [Post-training pipeline](#case-posttraining) | Better points can mean a worse model |
| 18 | [Large-scale LLM training](#case-training) | Something breaks every three hours |
| 19 | [Research agent with citations](#case-research) | To notice what is missing |
| 20 | [Text-to-SQL](#case-text2sql) | A wrong number without an error |
| 21 | [Multi-agent system](#case-multiagent) | What happens *between* the agents, and who may write |
| 22 | [MCP gateway for a company](#case-mcp) | To find the right tool, act in the right name, and trust a stranger's text |

## About the numbers
Hardware figures come from vendor datasheets. Figures marked *assumed* are reasonable planning values, not measurements, and you should say so in an interview too. Simulation results in the system designs come from programs that were run. You can read those programs under [Systems coding practice](#coding-practice).
