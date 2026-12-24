# `local-llm-ops` — Local LLM Benchmarking & Operations Toolkit

A hardware-grounded, repo-agnostic toolkit for tuning, upgrading, and benchmarking local OpenAI-compatible LLMs (`llama.cpp` + `llama-swap` on 8 GB–24 GB consumer GPUs) and non-autoregressive System 1 decision engines (`/v1/systemone`, Laya).

> **Core Thesis:** Raw `llama-bench` speed (`tok/s`) is only half the story. Real-world wall-clock completion is `(thinking_tokens + answer_tokens) / decode_tps`, and a 35B MoE that spills 200 MiB over VRAM into Windows WDDM shared RAM will silently collapse from `35 t/s` to `5 t/s`. Gate every model promotion on **hardware physics + automated task oracles**.

---

## Supported Benchmark Suites (4 Types)

| # | Benchmark Type | Script | Target Endpoint | What It Measures |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Hardware & VRAM Sweep** | [`scripts/sweep_ncmoe.py`](scripts/sweep_ncmoe.py) | Local `llama-bench` + `llama-server` | `pp512` / `pp2048` / `tg128` throughput + live VRAM headroom across `--n-cpu-moe` splits at production context (`-c 40960`) |
| **2** | **CS + Agentic Tool-Calling Oracle** | [`scripts/bench_cs_agent.py`](scripts/bench_cs_agent.py) | Any OpenAI `/v1/chat/completions` | **6 tasks / 47 automated assertions**: `TransactionalKV` (30k-key $O(1)$ stress), Constrained Dijkstra, Recursive-Descent Parser, 16-Thread Concurrency Deadlock Fix, Parallel MCP Tool Calling, and Anti-Bash-Bypass Discipline |
| **3** | **4-Axis Real-Codebase Bake-Off** | [`scripts/bench_repo_4axis.py`](scripts/bench_repo_4axis.py) | Any OpenAI `/v1/chat/completions` | Auto-discovers files from **your own repo** (`--repo-dir`) to score **Coding**, **Deep-Context Testing**, **Red-Team Breaking** (planted OAuth/open-redirect/timing/token-leak vulns + race/integrity audit), and **Executive Dossier** rule compliance |
| **4** | **System 1 Decision Engine Suite** | [`scripts/bench_system_one.py`](scripts/bench_system_one.py) | `/v1/systemone` or `/decide` | **15 single-forward-pass cases**: Short Routine (5), High-Stakes Safety & Finance (5), and Large Context `3.5K–5.5K` chars (5) with latency & confidence calibration |

---

## Architecture & Methodology Diagrams

### 1. Model Promotion & Kill-Switch Pipeline
How a candidate GGUF earns a production slot (or gets purged cleanly):

```mermaid
flowchart LR
    A["Candidate GGUF\n(Sparse MoE / Dense / Decision)"] --> B["Stage 1: Hardware Sweep\nsweep_ncmoe.py\n(>= 900 MiB VRAM free)"]
    B -->|"Spills VRAM or\n< 12 t/s"| X["Reject / Purge GGUF"]
    B -->|"Clean VRAM fit"| C["Stage 2: CS + Tool Oracle\nbench_cs_agent.py\n(6 tasks / 47 assertions)"]
    C -->|"Fails tool schema or\ntimeout loop"| X
    C -->|"Passes oracle"| D["Stage 3: 4-Axis Repo Bake-Off\nbench_repo_4axis.py\n(Coding, Test, Break, Dossier)"]
    D -->|"Loses to incumbent"| X
    D -->|"Wins or matches"| E["Stage 4: Soak Cutover\n(Keep incumbent lazy in\nllama-swap 1-2 weeks)"]
```

### 2. Hybrid GPU + CPU MoE Offload Physics (8–12 GB Consumer VRAM)
Why Sparse MoE (`30B–35B`, ~3B active) outperforms Dense (`24B–32B`) on laptop/consumer GPUs:

```mermaid
flowchart TD
    subgraph VRAM["GPU VRAM (8-12 GB)"]
        V1["Attention + KV Cache (q8_0, -fa on)"]
        V2["Hot MoE Layers + Shared Experts"]
        V3["Reserved Headroom (>= 900 MiB)\nPrevents WDDM / Desktop Spill"]
    end
    subgraph RAM["System DDR4/DDR5 RAM (32-64 GB)"]
        R1["Offloaded MoE Experts (--n-cpu-moe N)\nOnly ~3B active params streamed/token"]
        R2["Static Tables via mmap (e.g. Engram)"]
    end
    VRAM <-->|"Fast PCIe + AVX2/AVX-512\n(~25-35 t/s on 8-12 GB)"| RAM
    DENSE["Dense 24B-32B Model"] -.->|"Streams 15-20 GB every token\nCollapses to 4-15 t/s"| RAM
```

### 3. Dual-Layer Inference: System 1 Reflexes vs. System 2 Reasoning
Where `bench_system_one.py` sits relative to `bench_cs_agent.py` and `bench_repo_4axis.py`:

```mermaid
flowchart LR
    IN["Incoming Event / Prompt / Diff"] --> S1["System 1 Decision Engine\n(Single Forward Pass, 0 output tokens)\nbench_system_one.py"]
    S1 -->|"Short Routine / Safe\n(~40-100 ms)"| ACT["Auto-Execute / Route"]
    S1 -->|"High-Stakes / Complex / Long Ctx"| S2["System 2 Autoregressive LLM\n(Local MoE or Cloud Escalation)\nbench_cs_agent.py + bench_repo_4axis.py"]
    S2 --> OUT["Code, Review, Red-Team PoC, or Dossier"]
```

---

## Quick Start

```bash
# 1. Find the optimal --n-cpu-moe VRAM/speed sweet spot on your GPU
python scripts/sweep_ncmoe.py \
  --llama-dir /path/to/llama-cuda \
  --model /path/to/Model-Q4_K_XL.gguf \
  --ncmoe 35 34 33 31 --ctx 40960

# 2. Run the 6-task (47-assertion) CS + MCP tool-calling benchmark
python scripts/bench_cs_agent.py \
  --url http://127.0.0.1:9931/v1/chat/completions \
  --models candidate-model incumbent-model \
  --max-tokens 8192 --timeout 240

# 3. Run the 4-axis real-codebase bake-off against ANY local repository
python scripts/bench_repo_4axis.py \
  --url http://127.0.0.1:9931/v1/chat/completions \
  --models candidate-model incumbent-model \
  --repo-dir /path/to/your/repo \
  --max-tokens 2048 --timeout 300

# 4. Benchmark a System 1 decision engine (llama.cpp b13263+ /v1/systemone or Laya /decide)
python scripts/bench_system_one.py \
  --url http://127.0.0.1:8080/v1/systemone --mode systemone
```

See [`SKILL.md`](SKILL.md) for the full 5-step upgrade procedure and [`references/llama-cpp-gotchas.md`](references/llama-cpp-gotchas.md) for known `llama.cpp` / `llama-swap` traps.
