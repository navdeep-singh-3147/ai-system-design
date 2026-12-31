group: Reference
title: Technical terms
lead: The terms that are special to LLM serving and GPU scheduling, each in one or two plain sentences. On the other pages you can also tap a word with a dotted line.
---
## All words
| Word | In plain language |
|---|---|
| **activation checkpointing** | Results between the layers are thrown away and calculated again later. Less memory, more calculation. |
| **AdamW** | The usual optimizer. It gives each weight a step of its own size and pulls all weights a little to zero. |
| **all-reduce** | All GPUs add up their partial results, and each one receives the total. |
| **backfill** | Small jobs may use reserved servers, if they will finish before the reservation starts. |
| **best of two** | Pick two workers at random and use the less busy one. Also known as "power of two choices". |
| **BM25** | The usual method for keyword search. Rare words count more, and long texts do not win only because they are long. |
| **BPE** | Byte pair encoding: a way to learn a list of word parts by always joining the most frequent pair. |
| **calibrated** | "80% sure" is right in 80% of the cases. |
| **causal mask** | Hides all later tokens in training, so that the model cannot copy the answer. |
| **chain of thought** | The model writes its steps before the answer. |
| **chunked prefill** | A long prompt is read in pieces, one piece per step, so that other users keep getting their tokens. |
| **circuit breaker** | A switch that stops calls to a service for some time after many errors. |
| **classifier-free guidance** | The drawing network runs with and without the text, and the difference is made stronger. |
| **compaction** | The old part of a long context is replaced by a short summary. |
| **constrained decoding** | Before each token, only tokens that fit the required format are allowed. The form is then always correct. |
| **context precision** | Are the useful chunks at the top of the list? From 0 to 1. |
| **context recall** | Of the facts that the right answer needs, the share that is in the chunks that were found. Needs a right answer. |
| **continuous batching** | The batch is decided again after every token. A finished request leaves at once and a waiting one takes its place. |
| **contrastive learning** | Training that pulls right pairs together and pushes wrong pairs apart. |
| **copy-on-write** | Two requests share a memory page until one of them changes it. Only then is the page copied. |
| **cross-entropy** | The usual loss: minus the logarithm of the chance that the model gave to the right answer. |
| **decode** | The model writes the output, one token per step. Each step reads all the weights, so it is limited by memory speed. |
| **disaggregation** | Prefill and decode run on separate groups of GPUs, and the KV cache is sent from one to the other. |
| **double descent** | The error on new data falls, rises and falls again when a model gets larger. |
| **DPO** | Direct Preference Optimization: training from pairs of a better and a worse answer, without a separate judge. |
| **draft model** | The small model that guesses the next tokens in speculative decoding. |
| **dry run** | The system checks an action and estimates its cost, without really doing it. |
| **embedding** | A list of numbers that stands for the meaning of a text. Similar meanings have similar numbers. |
| **epoch** | Not a training epoch. Here it is a number that rises with each start of a job, so an old copy can be recognized. |
| **faithfulness** | The share of claims in the answer that the found chunks support. It does not say that the chunks are right. |
| **fan-out** | A join that repeats rows. One order with three deliveries appears three times, so its value is added up three times. |
| **fencing token** | A rising number that is sent with each write. The storage rejects writes with an older number. |
| **fragmentation** | Free GPUs that cannot be used, because they are scattered over many servers. |
| **gang scheduling** | A job gets all its GPUs in one step, or none. |
| **golden set** | Real questions with right answers that people have checked. Each change is tested against it. |
| **goodput** | Requests per second that meet all latency targets. Late answers do not count. |
| **gradients** | Numbers that say how much each weight should change after a training step. |
| **grouped-query attention** | Several attention heads share one set of keys and values. The KV cache gets much smaller, with little loss of quality. |
| **GRPO** | A reinforcement learning method that compares several tries of the same task with each other. |
| **hard negative** | A wrong text that looks right to the present search. It teaches the most. |
| **hedged request** | The same call is sent to a second server if the first one is late. The faster answer is used. |
| **HNSW** | A search index in which each text is linked to its nearest neighbours. The search jumps from neighbour to neighbour. |
| **hybrid search** | Search by meaning and by exact words together. |
| **idempotent** | Doing it twice has the same effect as doing it once. |
| **in-context learning** | The model follows examples in the prompt. No weight changes. |
| **ITL** | Inter-token latency: the time between two output tokens. |
| **KL divergence** | A number for how different two models are in their chances for the next token. 0 means equal. |
| **KV cache** | The stored keys and values of all earlier tokens. It saves reading them again at each step, and it grows with the text. |
| **latent attention** | The model stores a short summary and calculates the keys and values from it when they are needed. |
| **leakage** | The training data contains something that is not known at the moment of the decision. |
| **Little's law** | Number inside the system = arrival rate x time each one stays. |
| **LoRA** | A small set of extra weights that changes a model's behaviour. Many of them can share one base model. |
| **MCP** | Model Context Protocol: an open standard for connecting tools to assistants. |
| **microVM** | A very small virtual computer with its own operating system core. It starts in a fraction of a second. |
| **MIG** | Multi-Instance GPU: the hardware splits one GPU into up to seven parts, each with its own memory. |
| **mixing weights** | The average of two versions of the same model. It often keeps skills of both. |
| **mixture of experts** | A model with many specialist parts, of which only a few are used for each token. All must still be in memory. |
| **nDCG** | A number for the order of search results, from 0 to 1. A right result at the top counts more than one further down. |
| **OCR** | A program that finds the letters in a picture of a page. |
| **on-policy distillation** | A small model writes, and a strong model says for each token how likely it would have been. |
| **PagedAttention** | The KV cache is stored in small pages, given out as the text grows. This avoids reserved but unused memory. |
| **pass^k** | The share of tasks that work in ALL k tries, and not only in one. |
| **perplexity** | e to the power of the loss. The model hesitates between about this many equally good words. |
| **pipeline parallelism** | The layers are divided between servers: the first ones on one server, the rest on the next. |
| **PPO** | A reinforcement learning method in which a separate judge gives points to new answers. |
| **preemption** | Stopping a running job to give its GPUs to a job with more right to them. |
| **prefill** | The model reads the whole prompt in one pass, before the first output token. Limited by calculation speed. |
| **prompt injection** | A text that the model reads, such as a web page or an email, contains hidden instructions, and the model follows them. |
| **quantization** | Storing the weights with fewer bits, such as 8 and not 16. Less memory to read, with a possible small quality loss. |
| **rarest first** | Each server asks first for the piece that the fewest others have, so everybody always has something to share. |
| **recall** | Of everything that should be found, the share that is found. |
| **reciprocal rank fusion** | Combines several result lists by position: each text gets 1 / (60 + position) from each list. |
| **reranker** | A model that reads the question and one text together and says how well the text answers it. |
| **residual stream** | The list of numbers that goes through all blocks of a transformer. Each block adds something to it and overwrites nothing. |
| **reward hacking** | The model learns to get points from the judge without really getting better. |
| **reward model** | A model that gives points to answers. It learns from comparisons made by people. |
| **RoPE** | Rotary position embedding: queries and keys are turned by an angle for each position, so that their comparison depends on the distance. |
| **saga** | A long process of small steps, where each step has an action that takes it back. |
| **sandbox** | A small, closed computer that lives for one task, so that code cannot do harm outside. |
| **self-consistency** | Ask many times and take the most frequent result. |
| **semantic cache** | Returns a stored answer for a similar question. Different from prompt caching, which only skips repeated reading. |
| **semantic entropy** | Ask several times and count how many different meanings come back. Many meanings: the model is unsure. |
| **semantic layer** | A list of company numbers, such as revenue, each with one fixed formula and an owner. The model chooses from it and does not write the formula. |
| **silent data corruption** | A GPU calculates a wrong result without reporting an error. |
| **softmax** | Turns a list of scores into shares that are positive and add up to 100%. Large scores get much more than small ones. |
| **sparse autoencoder** | A small network that unmixes the inner numbers of a model into many directions, of which only a few are active. |
| **speculative decoding** | A small model guesses a few tokens ahead, and the large model checks all of them in one pass. |
| **superposition** | A model stores more things than it has places, as overlapping directions. |
| **supervised fine-tuning** | Training a model further with examples of questions and good answers. |
| **sycophancy** | The model agrees with the user because people like it, also when the user is wrong. |
| **tensor parallelism** | Every layer is split over several GPUs. They must combine their results twice per layer. |
| **thrashing** | The system is busy repeating work that it had to throw away, so little gets finished. |
| **token bucket** | A limit that fills up slowly and evenly. Each request takes something out. |
| **TTFT** | Time to first token: from sending the request to seeing the first word. |
| **weighted fair queueing** | The next turn goes to the user with the lowest usage, where usage is divided by the user's weight. |
| **Young's formula** | Best time between two saves = square root of (2 x time to save x time between failures). |
| **ZeRO / FSDP** | The copies of a model in training divide the memory that they need, and do not all store the same. |
