"""Serving throughput / TTFT benchmark against the shared vLLM endpoint."""

from __future__ import annotations

import asyncio
import os
import statistics
import time

import httpx

BASE = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
MODEL = os.environ.get("EVAL_MODEL", "XiaomiMiMo/MiMo-V2.6-Flash")
CONCURRENCY = int(os.environ.get("BENCH_CONCURRENCY", "16"))
REQUESTS = int(os.environ.get("BENCH_REQUESTS", "64"))
PROMPT = "Write a Verilog module for a synchronous FIFO with depth 8 and width 8."


async def one(client: httpx.AsyncClient) -> tuple[float, int]:
    t0 = time.time()
    ttft = None
    tokens = 0
    async with client.stream(
        "POST",
        f"{BASE}/chat/completions",
        json={
            "model": MODEL,
            "stream": True,
            "messages": [{"role": "user", "content": PROMPT}],
            "max_tokens": 1024,
        },
    ) as r:
        async for line in r.aiter_lines():
            if not line.startswith("data: ") or line.endswith("[DONE]"):
                continue
            if ttft is None:
                ttft = time.time() - t0
            tokens += 1
    return ttft or 0.0, tokens


async def main() -> None:
    async with httpx.AsyncClient(timeout=300) as client:
        t0 = time.time()
        results = await asyncio.gather(*(one(client) for _ in range(REQUESTS)))
    wall = time.time() - t0
    ttfts = [t for t, _ in results]
    total = sum(n for _, n in results)
    print(f"requests={REQUESTS} concurrency={CONCURRENCY} wall={wall:.1f}s")
    print(f"output_tok_per_s={total / wall:.1f}")
    print(
        f"ttft_p50={statistics.median(ttfts):.2f}s ttft_p95={sorted(ttfts)[int(0.95 * len(ttfts))]:.2f}s"
    )


if __name__ == "__main__":
    asyncio.run(main())
