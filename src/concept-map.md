group: Start here
title: Which concepts does a case need?
lead: You can work on all twenty cases without reading a single concept page. Here is the short version of what each case needs, and where to read more if something is new.
---
## Only interested in the cases?
@flow The short way. Click a box.
col: a|Open a case|any of the 20|b|You do not need an order. Rank 1 to 6 are reported most often.
col: b|Read its table|2 minutes|a|"Before you start", in the first section. One to four topics, each in some sentences.
col: c|All clear?|yes: go on|t|Do the live interview, then read the case. Terms with a dotted line are explained when you tap them. ;; d|Something new?|open that page|bx|Only this one page, with "Must know only". About 10 to 15 minutes.
edge: a>b, b>c, b>d
@end

In words: the case comes first, and a concept page is only opened when a line in the table is new for you. The concept pages are for people who want to know *how* things work, or who have interview rounds with questions about models.

## What each case needs
**Needed** means: the case uses it all the time. The case itself has the short version. **Helpful** means: only for follow-up questions.

| Case | Needed | Helpful |
|---|---|---|
| [1 · LLM inference API](#case-inference) | [How LLMs generate text](#llm-basics), [GPU and capacity math](#capacity), [KV cache and batching](#kv-batching), [Prompt caching](#prompt-caching) | [Latency and cost](#latency-cost), [Smaller and faster models](#smaller-faster), [Streaming](#streaming), [Models across many GPUs](#multi-gpu) |
| [2 · Enterprise RAG](#case-rag) | [Embeddings and vector search](#vector-search), [Chunking, hybrid search and reranking](#hybrid-search), [Permissions and freshness](#access-freshness) | [Advanced RAG and its alternatives](#advanced-rag), [Hallucination and uncertainty](#hallucination), [Training embedding models](#embedding-training), [Evaluation](#evaluation) |
| [3 · ChatGPT-style assistant](#case-chat) | [Streaming](#streaming), [Prompt caching](#prompt-caching), [Context and memory](#agent-memory) | [How LLMs generate text](#llm-basics), [GPU and capacity math](#capacity), [Releasing and operating](#llmops) |
| [4 · GPU scheduling](#case-gpu-scheduler) | [Models across many GPUs](#multi-gpu) | [GPU and capacity math](#capacity), [Training across many GPUs](#training-scale), [Queues, retries and failures](#queues-failures) |
| [5 · Prompt playground](#case-playground) | [Streaming](#streaming), [Evaluation](#evaluation) | [Prompting and in-context learning](#prompting), [How LLMs generate text](#llm-basics), [Releasing and operating](#llmops) |
| [6 · Weights to many GPUs](#case-weights) | Nothing | [GPU and capacity math](#capacity), [Queues, retries and failures](#queues-failures) |
| [7 · Coding and review agent](#case-coding) | [Tools and the agent loop](#agent-loop), [Context and memory](#agent-memory), [Safety and prompt injection](#agent-safety) | [Agent patterns](#agent-patterns), [Reasoning models](#reasoning), [Latency and cost](#latency-cost), [Benchmarks and metrics](#benchmarks) |
| [8 · Agent platform](#case-agents) | [Tools and the agent loop](#agent-loop), [Saving state and recovery](#agent-state), [Safety and prompt injection](#agent-safety) | [Agent patterns](#agent-patterns), [Observability](#observability), [Rate limits and many customers](#limits-tenancy) |
| [9 · Evaluation platform](#case-evalplatform) | [Evaluation](#evaluation) | [Benchmarks and metrics](#benchmarks), [Releasing and operating](#llmops), [Machine learning basics for AI interviews](#ml-basics) |
| [10 · AI search](#case-search) | [Chunking, hybrid search and reranking](#hybrid-search), [Latency and cost](#latency-cost) | [Smaller and faster models](#smaller-faster), [Hallucination and uncertainty](#hallucination), [Advanced RAG and its alternatives](#advanced-rag), [Safety and prompt injection](#agent-safety) |
| [11 · Multi-tenant LLM API](#case-api) | [Rate limits and many customers](#limits-tenancy), [Queues, retries and failures](#queues-failures) | [Latency and cost](#latency-cost), [GPU and capacity math](#capacity), [Observability](#observability) |
| [12 · Sandbox](#case-sandbox) | [Safety and prompt injection](#agent-safety) | [Tools and the agent loop](#agent-loop) |
| [13 · Images and files](#case-multimodal) | [GPU and capacity math](#capacity), [Prompt caching](#prompt-caching) | [Vision-language models](#vision), [Chunking, hybrid search and reranking](#hybrid-search), [Safety and prompt injection](#agent-safety) |
| [14 · Harmful content](#case-moderation) | [Evaluation](#evaluation) | [Machine learning basics for AI interviews](#ml-basics), [Alignment and red teaming](#alignment), [Safety and prompt injection](#agent-safety) |
| [15 · Customer support](#case-support) | [Tools and the agent loop](#agent-loop), [Chunking, hybrid search and reranking](#hybrid-search), [Safety and prompt injection](#agent-safety) | [Hallucination and uncertainty](#hallucination), [Saving state and recovery](#agent-state), [Evaluation](#evaluation) |
| [16 · Document processing](#case-documents) | [Queues, retries and failures](#queues-failures), [Evaluation](#evaluation) | [Vision-language models](#vision), [Hallucination and uncertainty](#hallucination), [Machine learning basics for AI interviews](#ml-basics) |
| [17 · Post-training](#case-posttraining) | [Fine-tuning and reinforcement learning](#fine-tuning), [Evaluation](#evaluation) | [RLHF, DPO and GRPO](#preference), [Reasoning models](#reasoning), [LoRA and other small additions](#lora), [Alignment and red teaming](#alignment) |
| [18 · Large-scale training](#case-training) | [Training across many GPUs](#training-scale) | [How a network learns](#how-learn), [Pretraining, data and scaling laws](#pretraining), [Models across many GPUs](#multi-gpu), [Debugging a training run](#ml-debugging) |
| [19 · Research agent](#case-research) | [Tools and the agent loop](#agent-loop), [Context and memory](#agent-memory) | [Agent patterns](#agent-patterns), [Saving state and recovery](#agent-state), [Hallucination and uncertainty](#hallucination), [Advanced RAG and its alternatives](#advanced-rag) |
| [20 · Text-to-SQL](#case-text2sql) | [Chunking, hybrid search and reranking](#hybrid-search), [Evaluation](#evaluation) | [Prompting and in-context learning](#prompting), [Permissions and freshness](#access-freshness), [Hallucination and uncertainty](#hallucination) |

Cases 4 and 6 are the best start if language models are new to you. Case 6 needs no concept, and case 4 only one.

## If you want to read only a few pages
These six pages are used by the most cases:

| Page | Cases that need it |
|---|---|
| [Evaluation](#evaluation) | [5](#case-playground), [9](#case-evalplatform), [14](#case-moderation), [16](#case-documents), [17](#case-posttraining), [20](#case-text2sql) |
| [Chunking, hybrid search and reranking](#hybrid-search) | [2](#case-rag), [10](#case-search), [15](#case-support), [20](#case-text2sql) |
| [Tools and the agent loop](#agent-loop) | [7](#case-coding), [8](#case-agents), [15](#case-support), [19](#case-research) |
| [Safety and prompt injection](#agent-safety) | [7](#case-coding), [8](#case-agents), [12](#case-sandbox), [15](#case-support) |
| [Prompt caching](#prompt-caching) | [1](#case-inference), [3](#case-chat), [13](#case-multimodal) |
| [Context and memory](#agent-memory) | [3](#case-chat), [7](#case-coding), [19](#case-research) |

With these six, everything that is needed is covered for 8 of the 20 cases: [6](#case-weights), [7](#case-coding), [9](#case-evalplatform), [12](#case-sandbox), [14](#case-moderation), [15](#case-support), [19](#case-research), [20](#case-text2sql).

## Everything you must know, on one page
All topics that are needed by at least one case, in the short version. If all lines are clear to you, start with any case.

| Topic | What you must know | Cases |
|---|---|---|
| [How LLMs generate text](#llm-basics) | A model reads the whole prompt at once (**prefill**), then writes one token at a time (**decode**). Its notes about the text so far are the **KV cache**. Nobody knows before how long an answer will be. | [1](#case-inference) |
| [GPU and capacity math](#capacity) | Count tokens and not requests. Our example copy of a 70B model (a **replica**, 4 GPUs) reads 22,600 tokens a second and writes 4,770. Plan with 70% use. | [1](#case-inference), [13](#case-multimodal) |
| [Latency and cost](#latency-cost) | The time to the first word and the speed of the text have different causes. Look at **p95** (95 of 100 are faster) and not at the average. Above about 80% use, waiting explodes. | [10](#case-search) |
| [Fine-tuning and reinforcement learning](#fine-tuning) | A model learns from good examples, from comparisons ("A is better than B"), or from tasks that a program can check. If it finds a trick to get points, the points rise and the quality falls. | [17](#case-posttraining) |
| [Training across many GPUs](#training-scale) | Many copies of a model read different text and exchange what they learned after each step. All wait for the slowest. Something breaks every few hours, so the state is saved all the time. | [18](#case-training) |
| [KV cache and batching](#kv-batching) | Many users share a GPU and join or leave after each token. Two things limit how many: the memory for their KV cache, and the time that each step may take. | [1](#case-inference) |
| [Prompt caching](#prompt-caching) | If two prompts have exactly the same *beginning*, that part is not calculated again. So fixed text stands first, and one changed letter at the start destroys the gain. | [1](#case-inference), [3](#case-chat), [13](#case-multimodal) |
| [Models across many GPUs](#multi-gpu) | A model that is too large for one GPU is cut. GPUs that work on one model must talk after each step, so they should be near each other. If one fails, the whole group stops. | [4](#case-gpu-scheduler) |
| [Streaming](#streaming) | Tokens go to the user one by one over an open connection. Give each a number and keep them for some minutes, so that a user can come back and continue. | [3](#case-chat), [5](#case-playground) |
| [Embeddings and vector search](#vector-search) | An **embedding** is a list of numbers for a text. Similar meanings lie near each other, so a question finds texts with other words. The search is fast and nearly exact. | [2](#case-rag) |
| [Chunking, hybrid search and reranking](#hybrid-search) | Cut documents at headings, search by meaning *and* by words, join both lists, then let a slower model (**reranker**) choose the best few. | [2](#case-rag), [10](#case-search), [15](#case-support), [20](#case-text2sql) |
| [Permissions and freshness](#access-freshness) | Filter by the user's groups inside the search, and ask the source again before showing a text. The model must never see what the user may not see. | [2](#case-rag) |
| [Tools and the agent loop](#agent-loop) | An agent is a model in a loop: it chooses a tool, a program runs it, the result comes back. With 95% per step, 20 steps work only in 36% of the cases, so it needs checks and limits. | [7](#case-coding), [8](#case-agents), [15](#case-support), [19](#case-research) |
| [Context and memory](#agent-memory) | The model remembers nothing between calls. You choose each time what it sees: clear old results, write summaries, keep important facts outside. | [3](#case-chat), [7](#case-coding), [19](#case-research) |
| [Saving state and recovery](#agent-state) | Write each step into a database, before and after it. Then another server can continue after a crash. An id for each action prevents that it happens twice. | [8](#case-agents) |
| [Evaluation](#evaluation) | Test with real cases, compare two versions case by case, and look at each group. A model can be the judge, if you have tested the judge against people. | [5](#case-playground), [9](#case-evalplatform), [14](#case-moderation), [16](#case-documents), [17](#case-posttraining), [20](#case-text2sql) |
| [Safety and prompt injection](#agent-safety) | Text from outside can contain orders for the model (**prompt injection**). No filter stops this surely, so code must limit what the model can do after reading it. | [7](#case-coding), [8](#case-agents), [12](#case-sandbox), [15](#case-support) |
| [Queues, retries and failures](#queues-failures) | A queue takes a short peak, but not too much work for hours. Try again only a few times, with a random pause, and only if doing it twice is harmless. | [11](#case-api), [16](#case-documents) |
| [Rate limits and many customers](#limits-tenancy) | Limit customers by tokens. Reserve before the answer and correct after it. If many wait, take the next one from the customer who has received the least. | [11](#case-api) |

## Concept pages that no case requires
Read them for rounds with questions about models, training or machine learning, or out of interest.

| Topic | Pages |
|---|---|
| Inside the model | [Tokenizers](#tokens), [The transformer, step by step](#transformer), [Positions and long context](#positions), [Model families](#architectures) |
| How models learn | [How a network learns](#how-learn), [Pretraining, data and scaling laws](#pretraining), [LoRA and other small additions](#lora), [RLHF, DPO and GRPO](#preference), [Reasoning models](#reasoning) |
| Using models | [Prompting and in-context learning](#prompting), [Hallucination and uncertainty](#hallucination), [Machine learning basics for AI interviews](#ml-basics) |
| Serving | [Smaller and faster models](#smaller-faster) |
| Retrieval | [Training embedding models](#embedding-training), [Advanced RAG and its alternatives](#advanced-rag) |
| Agents | [Agent patterns](#agent-patterns) |
| Quality | [Observability](#observability), [Benchmarks and metrics](#benchmarks) |
| Systems | [Releasing and operating](#llmops) |
| Images | [Vision-language models](#vision), [Image generation](#diffusion) |
| Safety and research | [Alignment and red teaming](#alignment), [Looking inside a model](#interpretability) |
