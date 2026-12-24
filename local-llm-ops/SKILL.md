---
name: local-llm-ops
description: Evaluate, tune, upgrade, and benchmark local OpenAI-compatible LLM inference stacks running llama.cpp + llama-swap on consumer GPUs (8 GB–24 GB VRAM + 32–64 GB System RAM) and System 1 decision engines (/v1/systemone, Laya). Covers VRAM-tier quant selection, zero-downtime llama.cpp binary staging, automated --n-cpu-moe VRAM/throughput sweeping, a 6-task CS + Parallel Tool-Calling oracle, a repo-agnostic 4-axis real-codebase bake-off (coding, long-context testing, security/integrity breaking, executive dossier), and a 15-case System 1 decision suite. Use whenever upgrading llama.cpp, testing a new local GGUF model or quant, tuning --n-cpu-moe, or comparing local coding/agentic/decision models head-to-head.
metadata:
  version: 1.2.0
example-prompts:
  - "Benchmark Qwen4-35B vs Qwen3.6-35B on our local llama-server with the CS and tool-calling suite."
  - "Sweep --n-cpu-moe for this new MoE GGUF on an 8 GB VRAM GPU and find the VRAM/speed sweet spot."
  - "Stage a zero-downtime llama.cpp upgrade and cut over llama-swap with a soak-period rollback."
related:
  - laya-system-one
  - engineering
references:
  - title: "llama.cpp Releases"
    url: "https://github.com/ggml-org/llama.cpp/releases"
  - title: "llama-swap"
    url: "https://github.com/mostlygeek/llama-swap"
  - title: "yclian/skills Repository"
    url: "https://github.com/yclian/skills"
---

# Local LLM Inference Operations & Benchmarking Engine

A hardware-grounded methodology and executable toolkit for evaluating, tuning, upgrading, and benchmarking local `llama.cpp` + `llama-swap` inference nodes on consumer GPUs (`8 GB–24 GB` VRAM + `32–64 GB` System RAM).

> **Design Principle**: Raw `llama-bench` token speed (`tok/s`) is necessary for hardware tuning, but **real wall-clock completion time = `(thinking_tokens + answer_tokens) / decode_tps`**. Always gate model promotions on **both** hardware sweeps (`scripts/sweep_ncmoe.py`) and an automated CS + Tool-Calling oracle (`scripts/bench_cs_agent.py`).

---

## 1. Hardware Physics & Quant Selection Matrix

Before downloading any GGUF, check whether the architecture fits your VRAM + System RAM envelope:

| Architecture Class | 8 GB VRAM + 64 GB RAM | 12 GB VRAM + 64 GB RAM | 16–24 GB VRAM |
| :--- | :--- | :--- | :--- |
| **Sparse MoE (30B–40B total, ~3B active)**<br/>e.g. `Qwen4-35B-A3B`, `Qwen3.6-35B-A3B` | **`UD-Q4_K_S`** (`~19–21 GiB` MoE)<br/>• Trims ~1.4 GiB vs `-XL` so 2–3 extra MoE layers fit in VRAM<br/>• Avoid `IQ4_*` for CPU-offloaded MoE (lookup-table penalty on CPU) | **`UD-Q4_K_XL`** (`~21–23 GiB` MoE)<br/>• Extra VRAM holds higher-precision attention/shared tensors + ~9–11 MoE layers | **`UD-Q4_K_XL` / `Q6_K`**<br/>• Most or all MoE layers resident in VRAM |
| **MoE + Engram N-Gram Table**<br/>e.g. `Qwen4-35B-A3B` (+`10.73 GiB` shard 2) | Use default **`mmap`** (do **not** pass `--load-mode none`) so the static Engram table stays in System RAM / NVMe off VRAM | Same: default **`mmap`** keeps Engram off VRAM | Same |
| **Dense 24B–32B**<br/>e.g. `Qwen3.8-27B`, `Devstral 24B` | **Reject** (`~4–6 t/s`, heavy PCIe spill) | **Reject** (`~10–16 t/s`, PCIe spill) | Viable at `Q4_K_M` / `IQ4_XS` (16 GB+ only) |
| **Dense 7B–12B**<br/>e.g. `Qwen2.5-Coder-7B`, `Mistral-Nemo-12B` | **100% VRAM** (`~70+ t/s`), great for FIM/watchdog; weak on multi-file SWE/MCP | **100% VRAM** (`~75+ t/s`) | **100% VRAM** |
| **Multi-100B / Trillion-Param MoE**<br/>e.g. `Kimi K3 2.78T`, `Qwen3.8-Flash-Next` | **Cloud-only** (NVMe streaming collapses to `0.03–0.3 t/s` and hammers SSD endurance) | **Cloud-only** | **Cloud-only** |

---

## 2. Standard 5-Step Upgrade & Cutover Procedure

### Step 1 — Pre-Flight Driver & Binary Compatibility Check
1. Check the host's NVIDIA CUDA UMD version (`nvidia-smi`) before picking a `llama.cpp` release asset:
   - Never run a CUDA build newer than the host driver's supported major/minor family unless verified with `llama-server --list-devices`.
   - For Ampere (`sm_86`, RTX 30xx) on Windows, `win-cuda-12.4-x64` is rock-solid; for Blackwell (`sm_120`, RTX 50xx), use `win-cuda-13.x-x64` + matching `cudart`.
2. **Stage in a parallel folder** (`llama-cuda-<tag>`): never overwrite the live `llama-cuda` folder before verifying `--list-devices` and benchmarking the candidate model.

### Step 2 — Hardware Sweep (`scripts/sweep_ncmoe.py`)
Run both:
1. **Apples-to-apples `llama-bench`** at **`-p 512,2048 -n 128`** (never judge prefill on `pp128`, where per-turn kernel-launch overhead masks real batch prefill speed).
2. **Live `llama-server` VRAM sweep** at production context (`-c 40960 -fa on -ctk q8_0 -ctv q8_0`) across candidate `--n-cpu-moe` values.
   - **Selection rule**: Pick the lowest `--n-cpu-moe` that leaves **`>= 900 MiB` free VRAM** (so desktop/embedding co-tenants never trigger a silent VRAM spill).

```bash
python scripts/sweep_ncmoe.py \
  --llama-dir C:\tools\LLM\llama-cuda-b13024 \
  --model C:\tools\LLM\models\Qwen4-35B-A3B-UD-Q4_K_S-00001-of-00002.gguf \
  --ncmoe 35 34 33 31 \
  --ctx 40960
```

### Step 3 — Automated Benchmarks (Choose the Right Suite)

| Benchmark Script | Target API | What It Measures |
| :--- | :--- | :--- |
| **`scripts/sweep_ncmoe.py`** | Local `llama-bench` + `llama-server` | Hardware sweep: `pp512`/`pp2048`/`tg128` + live VRAM headroom across `--n-cpu-moe` |
| **`scripts/bench_cs_agent.py`** | OpenAI `/v1/chat/completions` | **6 tasks / 47 assertions**: CS algorithms, concurrency, parallel MCP tool-calling, anti-bash-bypass |
| **`scripts/bench_repo_4axis.py`** | OpenAI `/v1/chat/completions` | **4-axis real-codebase bake-off** on *any* local repo (`--repo-dir`): coding, deep-ctx testing, red-team breaking, executive dossier |
| **`scripts/bench_system_one.py`** | `/v1/systemone` or `/decide` | **15-case System 1 suite**: Short Routine (5), High-Stakes Safety/Finance (5), Large Context `3.5K–5.5K` chars (5) |

#### A. CS + Parallel Tool-Calling Oracle (`scripts/bench_cs_agent.py`)
Before promoting a model, run the 6-task, 47-assertion automated benchmark head-to-head against the incumbent on the **same hardware and timeout budget** (`max_tokens=8192`, `timeout=300s`, `temperature=0.6`, `top_p=0.95`, `presence_penalty=0.5`):

```bash
python scripts/bench_cs_agent.py \
  --url http://127.0.0.1:9931/v1/chat/completions \
  --models qwen4-35b qwen3.6-35b \
  --max-tokens 8192 \
  --timeout 240
```

The 6 tasks (47 assertions) test orthogonal real-world coding & agentic invariants:
- **T0 (`TransactionalKV`, 13 tests)**: Nested savepoints (`begin`/`commit`/`rollback`) + $O(1)$ secondary `count(value)` index + 30,000-key `< 0.5s` complexity stress test.
- **T1 (`Constrained Dijkstra`, 8 tests)**: Time-dependent flight graph with layovers, stop limits, and Pareto-dominance traps.
- **T2 (`Recursive-Descent Parser`, 10 tests)**: Expression evaluator from scratch (no `eval`/`ast`) with precedence, unary ops, right-associative ternary, and short-circuit `and`/`or`/`?:`.
- **T3 (`Concurrency Deadlock Fix`, 6 tests)**: Fix AB-BA deadlock, check-then-act race, self-transfer deadlock, and snapshot consistency under 16 concurrent threads.
- **T4 (`Parallel MCP Tool Calling`, 5 tests)**: 3-tool OpenAI JSON schema requiring 2 exact parallel `tool_calls` with strict enum/type compliance and zero hallucinated fields.
- **T5 (`Tool Discipline / Anti-Bash-Bypass`, 5 trials)**: Exposes a `run_bash` decoy alongside structured custom tools (`query_postgres`, `fetch_ticket`) with Node-SDK hint bait; fails if the model ignores prompt guidance and shells out to raw `bash` / `node -e`.

#### B. Repo-Agnostic 4-Axis Real-Codebase Bake-Off (`scripts/bench_repo_4axis.py`)
Auto-discovers primary source, test, and auth/security files from any TS/JS/Python/Go repository (`--repo-dir`) and grades **Coding**, **Deep-Context Testing**, **Security & Financial-Integrity Breaking** (with planted OAuth/open-redirect/timing/token-leak vulns), and **Executive Dossier** rule compliance:

```bash
python scripts/bench_repo_4axis.py \
  --url http://127.0.0.1:9931/v1/chat/completions \
  --models qwen4-35b candidate-model \
  --repo-dir /path/to/your/repo \
  --max-tokens 2048 --timeout 300
```

#### C. 15-Case System 1 Decision Engine Suite (`scripts/bench_system_one.py`)
Evaluates non-autoregressive single-pass decision models (`llama.cpp b13263+` `POST /v1/systemone` such as `Nemotron-3.5-Decision-8B`, or `Laya` `POST /decide`) across Short Routine, High-Stakes Safety/Finance, and `3.5K–5.5K` char Large Context:

```bash
python scripts/bench_system_one.py --url http://127.0.0.1:8080/v1/systemone --mode systemone
python scripts/bench_system_one.py --url http://127.0.0.1:8500/decide --mode laya
```

### Step 4 — Soak-Period Cutover (Never Delete the Incumbent on Day 0)
1. Back up the old `llama-cuda` folder (`llama-cuda-<old_tag>.bak`) and swap in the staged build.
2. Check deprecated flags on every retained `llama-swap` model entry (see `references/llama-cpp-gotchas.md`, e.g. `--no-mmap` $\rightarrow$ `--load-mode none` in `b13024+`).
3. Keep the incumbent model registered in `llama-swap` as a **zero-RAM lazy rollback** for a 1–2 week soak period (`llama-swap` only loads one model on demand).
4. **Verify every active AND rollback model route end-to-end** (not just the new primary!).

### Step 5 — Post-Soak Retirement
After 1–2 weeks of clean production logs (zero tool-call regressions, acceptable latency), remove the retired model entry from `llama-swap`, delete its orphaned `.gguf` files, and log the reclaimed disk space.

---

## 3. Local Batch & Agentic Harness Discipline (Thin-Harness Harvest-First Pattern)

Sparse MoE models (`30B–35B` total, `~3B` active, `40k` context on consumer VRAM) excel at structured synthesis and dossier research, but stall or loop inside heavy IDE harnesses whose 15k–20k-token system prompts trigger auto-compaction cycles.

When running recurring unattended batch jobs on local `llama-server` / `llama-swap`:
1. **Harvest Deterministically in Code First**: Run read-only CLIs (`twg`, `gws`, `git`, local `ai-memory` HTTP) in Node/Python before calling the LLM; pass a lean ~400-token system prompt + bounded grounded evidence bundle instead of letting the local model drive multi-hop tool discovery.
2. **Budget for Reasoning Tokens**: Set `max_tokens >= 8192` on reasoning MoE models (`Qwen4-35B`, `Qwen3.6-35B`); tight limits (`<= 3500`) exhaust the budget inside `<think>` and return empty `content` (`finish_reason: length`).
3. **Check `/slots` + Bounded Retry**: Poll `/upstream/<model>/slots` until idle before firing sequential batch items (`--parallel 1`), and retry once on empty/truncated content with 75% trimmed context and an explicit brevity instruction.
4. **Skip by `evidence_hash`, Not Static Flags**: Hash the harvested evidence bundle (`sha256`) and skip the local inference call only when unchanged.

---

## References
- Read `references/llama-cpp-gotchas.md` for known `llama.cpp` / `llama-swap` traps (KV quantization, thinking-loop sampling, Engram `mmap`, deprecated flags).
