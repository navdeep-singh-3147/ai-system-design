# GenAI System Design

Interview-depth system designs for GenAI. All concept pages and all twenty-two designs are ready. Each one is worked through the way a 45-minute interview runs, and the concepts behind it are explained separately, in simple English.

**Read it here: https://navdeep-singh-3147.github.io/ai-system-design/**

## What is ready

| Group | Concept pages |
|---|---|
| Foundations | How LLMs generate text, GPU and capacity math, Latency and cost |
| Inside the model | Tokenizers, The transformer step by step, Positions and long context, Model families |
| How models learn | How a network learns, Pretraining and scaling laws, Fine-tuning and RL, LoRA, RLHF and DPO and GRPO, Reasoning models, Training across many GPUs |
| Using models | Prompting, Hallucination, Machine learning basics |
| Serving | KV cache and batching, Prompt caching, Models across many GPUs, Streaming, Smaller and faster models |
| Retrieval | Embeddings and vector search, Chunking and hybrid search and reranking, Permissions and freshness, Training embedding models, Advanced RAG |
| Agents | Tools and the agent loop, Context and memory, Saving state and recovery, Agent patterns, Multi-agent systems, MCP |
| Quality | Evaluation, RAG metrics, Agent metrics, Safety and prompt injection, Observability, Benchmarks and metrics |
| Systems | Queues and retries and failures, Rate limits and many customers, Releasing and operating |
| Images | Vision-language models, Image generation |
| Safety and research | Alignment and red teaming, Looking inside a model |

| System designs | |
|---|---|
| 1 | LLM inference API with batching |
| 2 | Enterprise RAG with permissions |
| 3 | ChatGPT-style assistant |
| 4 | GPU scheduling platform |
| 5 | Prompt playground |
| 6 | Sending model weights to many GPUs |
| 7 | Coding assistant and code review agent |
| 8 | Agent platform with safe tool use |
| 9 | Evaluation platform and launch gate |
| 10 | AI search and answer engine |
| 11 | Multi-tenant LLM API: limits and billing |
| 12 | Sandboxed code execution |
| 13 | Multimodal assistant |
| 14 | Harmful content detection and guardrails |
| 15 | Customer support agent |
| 16 | Document processing pipeline |
| 17 | Post-training pipeline |
| 18 | Large-scale LLM training |
| 19 | Research agent with citations |
| 20 | Text-to-SQL |
| 21 | Multi-agent system |
| 22 | MCP gateway for a company |

For the other rounds: a question bank with complete answers and follow-ups, ML coding from scratch, debugging a training run, and a page on projects, behaviour and roles. There is also a method for the 45 minutes, a study plan, systems coding practice and a list of technical terms.

Every design has a live interview with weak and strong answers, a clickable architecture, a request followed step by step, deep dives, a flawed design to review, a decision log and follow-up questions.

## Where to start

- **Only the system designs:** open any of them. Each begins with a short list of the concept pages to read before it.
- **New to LLM serving:** How LLMs generate text, then GPU and capacity math.
- **Interview soon:** How to answer in 45 minutes, then design 1.
- **Time for all of it:** the study plan.

## Run it on your computer

The pages are loaded as separate files, so opening `index.html` with a double click does not work. Start a small web server:

```bash
git clone https://github.com/navdeep-singh-3147/ai-system-design.git
cd ai-system-design
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Check the measured numbers

Most examples marked "measured" on the concept pages come from the small programs in `experiments/`. Each program has one topic, explains itself with comments and examples, and prints the table that the page shows. See [experiments/README.md](experiments/README.md) for the list and how to run them.

## Change a page

Edit the file in `src/`, then rebuild:

```bash
pip install markdown numpy torch   # torch only for the programs on the ML coding page
python3 tools/build.py    # src/*.md -> pages/*.html
python3 tools/shell.py    # template + navigation -> index.html
```

| Path | What it is |
|---|---|
| `index.html`, `pages/` | The finished site |
| `src/` | Page sources in Markdown |
| `code/` | The simulations and practice programs. `sick.py`, `swarm.py` and `vectors.py` need `numpy` |
| `tools/` | Build scripts, navigation, simulators and the page template |

`src/glossary.md` is generated from `tools/terms.py`. A new page also needs a line in `tools/nav.js`. Other names for the search stand in `tools/names.py`.

## About the numbers

Hardware figures come from vendor datasheets. Efficiency and prices marked as assumed are planning values, not measurements. Simulation results come from programs in this repo. Incidents and their data are invented for practice. Sources are listed on the pages.

## Corrections

Found a mistake? Open an issue with the page name and the line that looks wrong.

## Credits

Written with the help of Claude.
