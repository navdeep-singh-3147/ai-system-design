group: Start here
title: Study plan
lead: Eight weeks for the pages that are ready now, about one hour a day. If you have less time, look at the short plan at the end. Each day ends with something you do, not something you read.
---
## How to read a page
@steps
1. **First time:** press "Must know only". Answer the interviewer's questions before you read the blue answers.
2. **Same day:** close the page and write down the three things you would say about it.
3. **Three days later:** do only the exercise, "Spot the mistake" or the live interview.
4. **"Everything"** comes when the rest is easy.
@end

## Weeks 1 and 2: concepts
| Day | Read | Then do this |
|---|---|---|
| 1 | [How to answer](#answer-method) | Say the 45-minute plan from memory |
| 2 | [How LLMs generate text](#llm-basics) | Explain prefill and decode aloud in one minute |
| 3 | [GPU and capacity math](#capacity), up to "How wrong can the answer be?" | Size a service for 200 requests per second, 4,000 tokens in, 500 out |
| 4 | GPU and capacity math, the rest | Compare H100 and H200 for a service with 500 tokens in and 1,000 out |
| 5 | [KV cache and batching](#kv-batching) | Work out both limits for 6,000 tokens per user |
| 6 | [Latency and cost](#latency-cost) | Tell the story of the growing queue, with numbers |
| 7 | Nothing new | "Spot the mistake" on the first five pages |
| 8 | [Prompt caching](#prompt-caching), up to "Keeping more than fits" | Take a prompt from your own work and put it in the best order |
| 9 | Prompt caching, the rest | Calculate how long the cache remembers with half the traffic |
| 10 | [Models across many GPUs](#multi-gpu) | Do the 405B example again with 100 requests per second |
| 11 | [Streaming](#streaming) | Draw the way of a token and the way of a stop |
| 12 | [Smaller and faster models](#smaller-faster), tricks 1 and 2 | Explain why 4 bits can need more GPUs than 8 |
| 13 | Smaller and faster models, tricks 3 and 4 | Write a format for one of your own tasks, with "unknown" in it |
| 14 | Nothing new | "Spot the mistake" on the last four pages |

## Week 3: the inference API, then GPU scheduling
| Day | Read | Then do this |
|---|---|---|
| 15 | [Case 1](#case-inference), only the live interview | Mark honestly what you missed |
| 16 | Case 1, up to "One request, start to finish" | Draw the architecture from memory |
| 17 | Case 1, the deep dives | Tell the cricket evening minute by minute |
| 18 | Case 1, the design review | Give the review aloud in two minutes |
| 19 | [Case 4](#case-gpu-scheduler), live interview, then up to "All or nothing" | Explain who pays for a reservation |
| 20 | Case 4, the rest | Its design review |
| 21 | Nothing new | Case 1 in 45 minutes with a timer. Record yourself |

## Week 4: model weights, then full rounds
| Day | Read | Then do this |
|---|---|---|
| 22 | [Case 6](#case-weights), live interview, then up to "Architecture" | Work out the 40 seconds, and the 83 minutes |
| 23 | Case 6, the rest | Its design review |
| 24 | [Coding round practice](#coding-practice), only if you have a coding round | Write the batcher in 35 minutes |
| 25 | Extra depth in your weakest case | The follow-up questions of that case |
| 26 | - | Case 4 in 45 minutes |
| 27 | - | Case 6 in 45 minutes |
| 28 | - | All three: ten minutes each, only the math and the hardest deep dive |

## Weeks 5 and 6: retrieval and agents
| Day | Read | Then do this |
|---|---|---|
| 29 | [Embeddings and vector search](#vector-search) | Work out the memory for 200 million texts |
| 30 | [Chunking, hybrid search and reranking](#hybrid-search) | Take a document from your work and cut it well |
| 31 | [Permissions and freshness](#access-freshness) | List all places where a deleted document can still live |
| 32 | [Case 2](#case-rag), only the live interview | Mark honestly what you missed |
| 33 | Case 2, up to the first deep dive | Draw both paths from memory |
| 34 | Case 2, the rest | Its design review, aloud |
| 35 | Nothing new | Case 2 in 45 minutes with a timer |
| 36 | [Tools and the agent loop](#agent-loop) | Turn five small tools of a system you know into two good ones |
| 37 | [Context and memory](#agent-memory) | Write the summary of your last long task in the form on the page |
| 38 | [Saving state and recovery](#agent-state) | Explain the four crash places without looking |
| 39 | [Safety and prompt injection](#agent-safety) | Check an assistant that you use for the three dangerous things |
| 40 to 42 | Nothing new | "Spot the mistake" on the seven pages. Case 2 again |

## Weeks 7 and 8: quality, systems and training
| Day | Read | Then do this |
|---|---|---|
| 43 | [Evaluation](#evaluation) | Write ten test cases with must and must not |
| 44 | [Observability](#observability) | Draw the trace of one request in a system you know |
| 45 | [Queues, retries and failures](#queues-failures) | Explain why a healthy service does not recover |
| 46 | [Rate limits and many customers](#limits-tenancy) | Calculate the bucket example with other numbers |
| 47 | [Fine-tuning and reinforcement learning](#fine-tuning) | Say for three wishes of your team: prompt, search or training? |
| 48 | [Training across many GPUs](#training-scale) | Work out the time for a 13B model with 3 trillion tokens |
| 49 to 56 | Nothing new | One case each day with a timer, and "Spot the mistake" on the weak pages |

## Short plan: ten days
| Day | Read |
|---|---|
| 1 and 2 | How to answer, How LLMs generate text, GPU and capacity math |
| 3 and 4 | KV cache and batching, Prompt caching, then Case 1 |
| 5 and 6 | The three retrieval pages, then Case 2 |
| 7 | Tools and the agent loop, Safety and prompt injection |
| 8 | Evaluation, Queues, retries and failures |
| 9 and 10 | Case 1 and Case 2 with a timer |

Use "Must know only" on each page.

## How to know that you are ready
- You can start any of the four cases without notes and reach the first deep dive within 18 minutes.
- For each choice you can say what you gave up.
- You can answer "why?" three times in a row on batching, routing and failure.
- When you do not know a number, you say how you would measure it.
