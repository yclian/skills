# `llama.cpp` & `llama-swap` Operational Gotchas

Hard-won invariants observed on consumer GPU inference nodes (`8 GB–12 GB` VRAM + `64 GB` System RAM):

1. **`--no-mmap` removed in `llama.cpp b13024+`**:
   - Older configs passing `--no-mmap` fail immediately with `error: invalid argument: --no-mmap` (causing `llama-swap` HTTP 500 `upstream command exited prematurely`).
   - **Fix**: Replace `--no-mmap` with `--load-mode none` for standard GGUFs; omit it (use default `mmap`) for models with large static Engram n-gram tables (like `Qwen4-35B-A3B`) so the Engram shard stays off VRAM.
2. **Never benchmark prefill on `pp128`**:
   - On small 128-token prompts, fixed per-turn CPU$\leftrightarrow$GPU launch overhead (~1s) makes prefill look 3–4× slower than reality (`122 t/s` vs `455 t/s`).
   - Always measure prefill with `-p 512,2048` in `llama-bench`.
3. **Never test thinking models at `temperature <= 0.2`**:
   - Low temperatures (`0.0–0.2`) trigger repetitive `<think>` loops on Qwen3.6/Qwen4 reasoning models, blowing past `240–300s` timeouts.
   - Use Qwen's recommended coding/agentic defaults: `temperature=0.6`, `top_p=0.95`, `top_k=20`, `presence_penalty=0.5`.
4. **Raw `tok/s` != Real Wall-Clock Speed**:
   - A model that decodes at `33 t/s` and finishes in `3,900` tokens (`168s`) beats a model that decodes at `41 t/s` but over-thinks past `300s` (`>7,000` tokens). Always evaluate with an end-to-end timed oracle (`scripts/bench_cs_agent.py`).
5. **Avoid `IQ4_*` for Heavy CPU MoE Offload**:
   - Non-linear `IQ4` lookup tables are fast in GPU shaders but add CPU dequantization overhead when 30+ MoE layers sit in System RAM. Prefer native SIMD `UD-Q4_K_S` / `UD-Q4_K_XL` for hybrid CPU+GPU MoE offload.
6. **Avoid `q4_0` V-Cache (`-ctv q4_0`) for Coding**:
   - Dropping K/V cache below `q8_0` (`-ctk q8_0 -ctv q8_0`) noticeably degrades exact symbol, diff, and line-number recall on long-context code editing.
7. **Always leave `>= 900 MiB` free VRAM**:
   - Tuning `--n-cpu-moe` down to `< 300 MiB` free VRAM looks fast in idle benchmarks, then silently spills over PCIe (`40 t/s` $\rightarrow$ `10–20 t/s`) the moment a desktop compositor or co-resident embedding model allocates a buffer.
8. **Verify Rollback Routes Too**:
   - After any `llama.cpp` binary upgrade, send a real completion through *both* the new primary model and the retained soak-rollback model to catch breaking CLI flag removals before you need the rollback.
