"""
VLM — vLLM server launcher for Qwen3-VL.

Run this on the L4 GPU node to serve the VLM via OpenAI-compatible API.
Frontend / ariadne modules call http://127.0.0.1:8100/v1/* (see qwen_vlm.py).

vLLM (Apache 2.0) now supports vision models natively.
"""
from __future__ import annotations

import os
import subprocess
import sys


def start_vllm_server(
    model: str = "Qwen/Qwen3-VL-2B-Instruct",
    port: int = 8100,
    gpu_memory_utilisation: float = 0.85,
    max_model_len: int = 4096,
) -> subprocess.Popen:
    """
    Launch vLLM as a background subprocess.
    Model weights are cached to E:/cache/models via HF_HOME env var.
    """
    env = os.environ.copy()
    env["HF_HOME"] = "E:/cache/huggingface"
    env["TRANSFORMERS_CACHE"] = "E:/cache/models"

    cmd = [
        sys.executable, "-m", "vllm.entrypoints.openai.api_server",
        "--model", model,
        "--port", str(port),
        "--host", "127.0.0.1",
        "--gpu-memory-utilization", str(gpu_memory_utilisation),
        "--max-model-len", str(max_model_len),
        "--trust-remote-code",
        "--dtype", "float16",
        "--limit-mm-per-prompt", "image=1",
    ]
    proc = subprocess.Popen(cmd, env=env)
    print(f"vLLM server started (PID {proc.pid}) on port {port}")
    print(f"API: http://127.0.0.1:{port}/v1")
    return proc


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="Qwen/Qwen3-VL-2B-Instruct")
    p.add_argument("--port", type=int, default=8100)
    p.add_argument("--gpu-mem", type=float, default=0.85)
    args = p.parse_args()
    proc = start_vllm_server(args.model, args.port, args.gpu_mem)
    proc.wait()
