"""Force PyTorch SDPA backends on identical causal inputs."""

import argparse
import json


def benchmark(length, heads, dim, iters, backend, device):
    import time

    import torch
    from torch.nn.attention import SDPBackend, sdpa_kernel
    from torch.nn.functional import scaled_dot_product_attention as sdpa

    if min(length, heads, dim, iters) < 1:
        raise ValueError("Positive shapes required")
    if backend == "flash" and device != "cuda":
        raise ValueError("Flash needs CUDA")
    torch.manual_seed(42)
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    inputs = [
        torch.randn(1, heads, length, dim, dtype=dtype, device=device) for _ in range(3)
    ]

    def apply(kind, batch):
        with sdpa_kernel(kind):
            return sdpa(*batch, is_causal=True)

    kind = SDPBackend.FLASH_ATTENTION if backend == "flash" else SDPBackend.MATH
    short = [x[:, :, : min(length, 256)] for x in inputs]
    ref = apply(SDPBackend.MATH, [x.float() for x in short])
    result = apply(kind, short).float()
    torch.testing.assert_close(result, ref, atol=0.035, rtol=0.035)
    for _ in range(3):
        apply(kind, inputs)
    if device == "cuda":
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    for _ in range(iters):
        apply(kind, inputs)
    if device == "cuda":
        torch.cuda.synchronize()
    return dict(
        backend=backend,
        length=length,
        heads=heads,
        head_dim=dim,
        iterations=iters,
        ms_per_forward=(time.perf_counter() - start) * 1000 / iters,
        peak_allocated_bytes=torch.cuda.max_memory_allocated()
        if device == "cuda"
        else None,
        prefix_max_abs_error=(ref - result).abs().max().item(),
        dtype=str(dtype),
        torch_version=torch.__version__,
        device=torch.cuda.get_device_name() if device == "cuda" else "cpu",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", choices=["math", "flash"], default="flash")
    p.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
    p.add_argument("--length", type=int, default=2048)
    p.add_argument("--heads", type=int, default=8)
    p.add_argument("--dim", type=int, default=128)
    p.add_argument("--iters", type=int, default=20)
    print(json.dumps(benchmark(**vars(p.parse_args())), indent=2))
