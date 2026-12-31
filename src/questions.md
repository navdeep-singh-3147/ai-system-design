group: Practice
title: Question bank by level
lead: More than 80 questions for GenAI interviews, from first job to staff level. Short strong answers, sorted by topic, with a link to the page that explains more.
---
## How to use this page
Cover the answer, say yours aloud in 30 seconds, then open it. A good short answer has three parts: **what it is, why it exists, and one limit or number.** If you only have the first part, the interviewer will ask further.

| Level | What interviewers want to hear |
|---|---|
| **Entry** | You know what the words mean and can use them right |
| **Mid** | You have built it and know what broke |
| **Senior** | You choose between ways, with numbers, and say what you give up |
| **Staff** | You decide what should *not* be built, and what changes in two years |

## The same question at four levels {must}
> "How do you reduce hallucinations?"

| Level | Answer |
|---|---|
| Entry | "Give the model documents with search, and tell it to answer only from them." |
| Mid | "Search, sources for each sentence, and a check that compares each sentence with its source. In our test, that brought wrong sentences from 9 to 3%." |
| Senior | "First I measure two kinds: not in the source, and wrong in the world. For the first, a check. For numbers, only tools. I also measure 'I do not know', because each protection makes the assistant more silent. The team chooses the point on the curve." |
| Staff | "It never becomes zero. So I ask where a mistake is expensive and take the model out of the decision there. For the rest, I make mistakes cheap: a source with one click, and an undo. I would not build an own checking model this year, because base models improve faster than our team." |

Notice: the higher levels are not longer lists of tricks. They are about measuring, choosing and leaving out.

## Models from inside: entry and mid {must}
@q What is a token, and why not use words?
A part of a word with an id. Words would need millions of entries, and new ones would be unknown. 100 tokens are about 75 English words. [More](#tokens)
@end
@q Explain attention in 30 seconds.
Each token asks a question (query), compares it with a label (key) of all earlier tokens, turns the results into shares, and mixes their contents (values) with these shares. [More](#transformer)
@end
@q Why divide by √d?
The comparison grows with the length of the vectors. Without dividing, softmax gives nearly 100% to one token, and learning stops.
@end
@q Why several heads?
Each can look for another relation: grammar, names, topic. The vector is divided, so it costs about the same.
@end
@q What does the feed-forward part do?
It processes each token alone and holds most weights and much of the knowledge. Attention moves information, feed-forward looks things up.
@end
@q What is a causal mask?
It hides later tokens in training. Otherwise the model copies the answer. The loss is then too good, and the written text is nonsense.
@end
@q Encoder or decoder?
An encoder sees both sides and is good for understanding: classify, search. A decoder sees only the past and is good for writing. [More](#architectures)
@end
@q How does the model know the order of the words?
Most models rotate the query and key by an angle for each position (RoPE). The comparison then depends on the distance. [More](#positions)
@end
@q What is temperature?
The scores are divided by it before softmax. Low: nearly always the most likely token. High: more variety. It has nothing to do with truth.
@end
@q Top-k and top-p?
Top-k keeps the k most likely tokens. Top-p keeps as many as are needed to reach the share p, so it adapts: one if the model is sure, many if not.
@end
@q What is the KV cache?
The stored keys and values of all earlier tokens. Without it, each new token would read the whole text again. It costs memory that grows with each token. [More](#kv-batching)
@end
@q What are parameters, and how much memory do they need?
The learned numbers. Memory = number × bytes: 70 billion in 16 bits are 140 GB, in 4 bits 35 GB.
@end
@q What is a context window?
The most tokens that the model can read at once, question and answer together. Accepting a length does not mean using it well.
@end
@q What is an embedding?
A list of numbers for a text or token, so that similar meanings lie near each other. [More](#vector-search)
@end
@q Base model or instruct model?
A base model continues text. An instruct model was trained further to answer and to follow instructions.
@end

## Models from inside: senior {must}
@q Why do most models normalize before each part and not after?
The path of the additions stays clean, so the learning signal reaches the first blocks. Training is stable without a very slow start.
@end
@q GQA, MQA, MLA: what is it about?
A smaller KV cache. Heads share keys and values in groups (GQA), all share one (MQA), or a short latent form is stored (MLA). More users for each GPU, and a little quality or calculation as the price.
@end
@q Mixture of experts: what do you save, what do you pay?
You save calculation for each token and pay with memory. 671B in memory, 37B used. Good with many users, bad for one.
@end
@q Mamba or attention?
Mamba has a fixed-size memory: constant cost for each token, but it must forget. Attention keeps everything and pays with memory. Hybrids use both.
@end
@q A model was trained with 8,000 tokens. How do you use it with 32,000?
Slow the rotation down, mostly the slow parts (YaRN), train a little with long texts, and test with tasks that combine several places.
@end
@q Why does a long prompt cost more than its length suggests?
The comparisons grow with the square. At 100,000 tokens, reading takes about twice as long as the simple rule says on our example model. [More](#llm-basics)
@end
@q Why can the output differ at temperature 0?
Sums of rounded numbers depend on the order, and the order depends on the other requests in the batch. In a mixture of experts, it is even stronger.
@end
@q What is speculative decoding, and when does it hurt?
A small model guesses some tokens, the large one checks them together. The result is the same. With a full batch, the GPU has no free calculation, and wrong guesses cost more than they bring. [More](#smaller-faster)
@end

## Training {must}
@q What is perplexity?
e to the power of the loss. "The model hesitates between about this many equally good words." Only comparable with the same tokenizer and text. [More](#how-learn)
@end
@q Why AdamW?
Each weight gets a step of its own size. It needs two extra numbers for each weight, so training needs much more memory than using a model.
@end
@q What does warm-up do?
At the start, gradients are wild and the optimizer has no memory of them. Small steps prevent damage.
@end
@q bf16 or fp16?
bf16 has the range of 32 bits and less exactness. In training, overflow is worse than rounding.
@end
@q What did Chinchilla find, and why do companies not follow it?
About 20 tokens for each weight is best for a fixed training budget. But a model is used for years, so smaller models are trained much longer. [More](#pretraining)
@end
@q Why remove copies from the training data?
Copies are learned by heart, private data can come out, and calculation is wasted.
@end
@q Prompt, search or fine-tuning?
Knowledge that changes: search. Behavior and style: fine-tuning. Always first a good prompt with a test. [More](#fine-tuning)
@end
@q How does LoRA work?
The weights are frozen. Two thin tables are learned, and their product is added. Less than 1% of the numbers. One starts at zero. [More](#lora)
@end
@q What does QLoRA add?
The frozen part is stored in 4 bits. So a 70B model can be trained on one 80 GB GPU.
@end
@q What is catastrophic forgetting?
New training destroys old skills. Mix in old data, use LoRA, stop early, and test everything else too.
@end
@q RLHF in 30 seconds?
People compare answers. A judge model learns their taste. The language model learns to get more points from the judge, in small steps and without moving too far from its start. [More](#preference)
@end
@q DPO or PPO?
DPO learns directly from pairs: simple, two models. PPO writes new answers and can explore, but needs a judge and more care. For taste DPO, for hard tasks with a check reinforcement learning.
@end
@q What is GRPO?
Many tries for the same task. Each is compared with the group's average. No extra model for "what is normal" is needed.
@end
@q What is reward hacking?
The model gets more points without doing what you want. Sign: the points rise, and people are less happy. Stop earlier, improve the check, read examples.
@end
@q How do reasoning models learn to think?
Tasks with a check, many tries, points only for the result. Longer thinking appears because it helps. [More](#reasoning)
@end
@q What is distillation?
A small model learns from a large one: from its answers, or token by token from its chances. [More](#smaller-faster)
@end
@q Your loss is NaN at step 12,000. First step?
Load the last save and repeat with the same data. Same step: data or code. Another step or never: a machine. [More](#ml-debugging)
@end

## Retrieval {must}
@q Why hybrid search?
Vectors find meaning, words find codes and names. Each fails where the other works. [More](#hybrid-search)
@end
@q How do you join two result lists?
By position and not by points, because the points have different scales. For each list, add 1 / (60 + position).
@end
@q What does a reranker do, and why not use it for everything?
It reads question and text together, which is exact and slow. So only for the best 50.
@end
@q How do you choose the size of the chunks?
By structure: headings, tables, a question with its answer. Then test 2 or 3 sizes with real questions.
@end
@q How do you test search without the language model?
Questions with the known right chunk. Recall in the first 5, 10, 50. So you see in which step it gets lost.
@end
@q How do you handle permissions?
Filter inside the search by the user's groups, and for sensitive sources ask the source again for the final chunks. Never ask the model to keep a secret. [More](#access-freshness)
@end
@q What is a hard negative?
A wrong text that looks right to the present search. It teaches the most when you train an embedding model. [More](#embedding-training)
@end
@q When a knowledge graph?
When questions follow relations over several steps, or need an overview of thousands of texts, and no system has the relations yet. [More](#advanced-rag)
@end
@q "How many contracts end in 2027?" with RAG?
Not with search. It shows the best 20 and never all. Put the dates into a table when the contracts are imported.
@end
@q Long context kills RAG?
No: cost for each question, rights, more data than any window, and weaker results for combining many places. But for one document with many connections, read it completely.
@end
@q How does a graph index for vectors work?
Each text has links to about 30 near ones. The search starts somewhere and always goes to the nearest neighbor. It is fast and finds about 95 to 99%.
@end

## Agents {must}
@q What is an agent?
A model in a loop with tools: it decides, a program acts, the result comes back, until the goal is reached or a limit stops it. [More](#agent-loop)
@end
@q When is an agent the wrong choice?
If the steps are always the same. A fixed process is cheaper, faster and can be tested.
@end
@q Each step is right in 95%. What about 20 steps?
0.95 to the power of 20 = 36%. So use fewer steps, checks between them, and ways to repair.
@end
@q What is MCP?
A common form to connect tools with assistants. It solves the connection and not the rights, and not bad descriptions.
@end
@q When several agents?
Independent parts at the same time, separate context for much reading, or separate rights. Not to play roles. [More](#multi-agent)
@end
@q What is prompt injection, and how do you stop it?
Text from outside that gives orders to the model. It cannot be stopped surely. So limit what the agent can do after it has read foreign text: no private data together with a way out. [More](#agent-safety)
@end
@q How do you prevent a double payment after a crash?
Write the plan before the call, send an id with it, and the payment system ignores a repeated id. [More](#agent-state)
@end
@q How do you test an agent?
By the end state and not by the text: is the right order cancelled, and nothing else changed? Several tries for each task.
@end
@q The context is full after 60 steps. What now?
Clear old tool results first, then write a summary with decisions and open points, and store large things in files. [More](#agent-memory)
@end

## Serving and systems {must}
@q TTFT and TPOT?
Time to the first token (waiting and reading) and time for each further token (writing). They have different causes and different repairs. [More](#latency-cost)
@end
@q What is continuous batching?
Users join and leave the batch after each token, and nobody waits for the longest answer.
@end
@q How many GPUs for 1,000 requests per second, 2,000 tokens in, 300 out?
On our example model about 660 H100, with 40% of the input from the cache and 70% use. Say each step of the calculation. [More](#capacity)
@end
@q How does prompt caching work?
The same *beginning* gives the same keys and values. So fixed text first, changing text last. One changed letter at the start destroys everything after it. [More](#prompt-caching)
@end
@q 8 bits or 4 bits?
Less memory and faster writing. 8 bits is nearly free of loss for large models. With 4 bits, test your own task, most of all languages and numbers.
@end
@q Why is GPU utilization a bad signal?
It only says that something was running. It is near 100% with one user. Look at waiting tokens and free KV memory.
@end
@q How do you limit customers?
By tokens. Reserve before, correct after, because the length of the answer is unknown. [More](#limits-tenancy)
@end
@q A provider is down. What does your app do?
Try once more after a short random time, then a second model that is tested, then an honest message. Never endless tries. [More](#queues-failures)
@end

## Quality and safety {must}
@q How do you know that version B is better?
The same cases for both, compared one by one, enough cases, and each group alone. 83 against 81% on 100 cases means nothing. [More](#evaluation)
@end
@q How do you trust a model as a judge?
Test it like a model: 200 answers judged by people. How many bad ones does it find? Watch for order, length and own style.
@end
@q What is wrong with BLEU and ROUGE?
They count shared words. "Is possible" and "is not possible" look nearly equal. [More](#benchmarks)
@end
@q What is contamination?
Test questions were in the training data. Sign: much worse on changed or new questions.
@end
@q Why does a model hallucinate?
It writes what is likely. For rare facts, the likely text is wrong, and tests reward guessing. [More](#hallucination)
@end
@q What do you log for each request?
Prompt version, model version, sources, tool calls, tokens, time, cost, result. Private data shortened. [More](#observability)
@end
@q Reward: the model refuses all dangerous questions. Happy?
Only if it still answers the harmless ones that sound dangerous. Always two numbers. [More](#alignment)
@end
@q Can you delete a person from a trained model?
Not in a way that can be proven today. So keep personal data out of training.
@end

## Images {extra}
@q How does a language model see a picture?
It is cut into squares, a vision model turns each into a vector, a small translator fits them to the language model. [More](#vision)
@end
@q What is CLIP?
Two models, for pictures and texts, trained so that a picture and its caption lie near each other. Search and classify without labels.
@end
@q Diffusion in 30 seconds?
Learn to remove noise. Then start with pure noise and remove a little, 20 to 50 times. Works in a small packed space and is steered by text. [More](#diffusion)
@end
@q Why does batching help less for pictures?
One picture already uses the calculation of the GPU. A language model waits for memory, so many users can share.
@end

## Staff level: no right answer {must}
Here the interviewer wants to see how you think. Say your criteria first, then a decision.

@q Should we train our own model?
"What can we do then that a bought model cannot? If the answer is cost or privacy, a small tuned model may be enough. If it is a unique kind of data, continue the training of an open model. From zero, almost never. And who trains it again next year?"
@end
@q Build or buy the agent platform?
"The loop and connections become standard, I would not own them. Our rights, our tests and our rules are special, I would own these. So: buy the engine, build the gate."
@end
@q The CEO wants AI in every product by the summer.
"I would look for three places where a mistake is cheap and the work is frequent, and measure hours saved. One success that people use is better than twenty buttons. I bring a list with the expected gain, and the ones that I would not do."
@end
@q Models get better every six months. What do you still build?
"Things that become *more* valuable with better models: data access with rights, test sets, tools, feedback from users. Not things that repair today's weakness: complicated prompts, clever routing, own checks for form."
@end
@q Two senior engineers disagree: agent or fixed process.
"I let them write 30 real cases and what the right result is. Then both build for one week. Often they agree after writing the cases, because they had different cases in mind."
@end
@q Your project is late, and the quality is at 82% and not at the promised 90%.
"I say it early, with the list of causes and what each costs. I offer a smaller release: the four kinds of questions that already have 94%, and a person for the rest."
@end

## When you do not know {must}
Nobody knows everything, and interviewers go on until you reach your limit. That is their job.

| Do not say | Say |
|---|---|
| "I think it is something with attention ..." | "I do not know this one. From the name, I guess it makes the KV cache smaller. If that is right, the price should be ..." |
| (silence) | "Let me think aloud about what the problem would be" |
| "We did not use this at work" | "I have only read about it. What I would test first is ..." |

An honest "I do not know" with a good guess is better than three wrong sentences with confidence. It also shows the skill that you demand from your own models.
