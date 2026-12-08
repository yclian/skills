#!/usr/bin/env python3
"""
Portable llama.cpp hardware sweeper:
  1. Runs llama-bench (-p 512,2048 -n 128) at the first --ncmoe value (or --bench-ncmoe).
  2. Sweeps live llama-server at production --ctx across --ncmoe values, reporting
     exact nvidia-smi VRAM (used/free) and warm prompt/decode tok/s.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request


def get_vram():
    try:
        return subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader"],
            text=True,
        ).strip()
    except Exception as e:
        return f"n/a ({e})"


def run_llama_bench(llama_dir, model, ncmoe, load_mode):
    bench_exe = os.path.join(llama_dir, "llama-bench.exe" if os.name == "nt" else "llama-bench")
    if not os.path.exists(bench_exe):
        print(f"[SKIP] llama-bench not found at {bench_exe}", flush=True)
        return
    cmd = [
        bench_exe,
        "-m", model,
        "-ngl", "99",
        "-ncmoe", str(ncmoe),
        "-fa", "1",
        "-ctk", "q8_0",
        "-ctv", "q8_0",
        "-p", "512,2048",
        "-n", "128",
        "-r", "1",
    ]
    if load_mode == "none":
        cmd += ["-mmp", "0"]
    print(f"\n=== llama-bench (ncmoe={ncmoe}) ===", flush=True)
    subprocess.run(cmd, check=False)


def sweep_server(llama_dir, model, ncmoe_list, ctx, port, load_mode, chat_template):
    server_exe = os.path.join(llama_dir, "llama-server.exe" if os.name == "nt" else "llama-server")
    print(f"\n=== Live llama-server VRAM & tok/s Sweep (ctx={ctx}) ===", flush=True)
    for ncmoe in ncmoe_list:
        cmd = [
            server_exe,
            "-m", model,
            "--host", "127.0.0.1",
            "--port", str(port),
            "-ngl", "99",
            "--n-cpu-moe", str(ncmoe),
            "-c", str(ctx),
            "-fa", "on",
            "--cache-type-k", "q8_0",
            "--cache-type-v", "q8_0",
            "--jinja",
            "--parallel", "1",
        ]
        if load_mode:
            cmd += ["--load-mode", load_mode]
        if chat_template:
            cmd += ["--chat-template-file", chat_template]

        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ready = False
        for _ in range(120):
            time.sleep(1)
            if proc.poll() is not None:
                print(f"  ncmoe={ncmoe}: exited early (code={proc.returncode})", flush=True)
                break
            try:
                if urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1).status == 200:
                    ready = True
                    break
            except Exception:
                pass

        if ready:
            vram = get_vram()
            for run_idx in range(2):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/chat/completions",
                    data=json.dumps({
                        "model": "bench",
                        "messages": [{"role": "user", "content": "Write a Python binary search function and state its time complexity."}],
                        "max_tokens": 160,
                        "temperature": 0.6,
                    }).encode(),
                    headers={"Content-Type": "application/json"},
                )
                res = json.loads(urllib.request.urlopen(req, timeout=90).read())
                timings = res.get("timings", {})
                if run_idx == 1:
                    pp = timings.get("prompt_per_second", 0)
                    tg = timings.get("predicted_per_second", 0)
                    print(f"  ncmoe={ncmoe:2d} | VRAM (used, free) = {vram:20s} | pp={pp:6.1f} t/s | tg={tg:5.2f} t/s", flush=True)

        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        time.sleep(4)


def main():
    p = argparse.ArgumentParser(description="Sweep --n-cpu-moe VRAM and throughput on llama.cpp")
    p.add_argument("--llama-dir", required=True, help="Directory containing llama-server and llama-bench")
    p.add_argument("--model", required=True, help="Path to GGUF model (shard 1 if split)")
    p.add_argument("--ncmoe", type=int, nargs="+", required=True, help="List of --n-cpu-moe values to test")
    p.add_argument("--ctx", type=int, default=40960, help="Context size for live server sweep (default: 40960)")
    p.add_argument("--port", type=int, default=19936, help="Temporary localhost port (default: 19936)")
    p.add_argument("--load-mode", default="", choices=["", "mmap", "none"], help="Optional --load-mode override")
    p.add_argument("--chat-template", default="", help="Optional --chat-template-file path")
    p.add_argument("--skip-bench", action="store_true", help="Skip llama-bench and run only live server sweep")
    args = p.parse_args()

    if not args.skip_bench:
        run_llama_bench(args.llama_dir, args.model, args.ncmoe[0], args.load_mode)
    sweep_server(args.llama_dir, args.model, args.ncmoe, args.ctx, args.port, args.load_mode, args.chat_template)


if __name__ == "__main__":
    main()
