# Training and systems experiments

These opt-in tools use their own outputs and dependencies. They consume **none of the proposed 750 inference GPU-hours** in the study plan. Running them on rented hardware incurs separate charges. The model, adapters and traces stay local under `runs/`.

## Environment

Use a separate Python 3.12 environment. Install a [PyTorch build](https://pytorch.org/get-started/locally/) compatible with your hardware first. The CPU checks used torch 2.16.0+cpu. Run all commands from the repository root.

```bash
python3 -m pip install -r experiments/requirements.txt
python3 -m experiments.smoke
```

The smoke test constructs a one-layer random Qwen4 MoE, verifies nonzero LoRA gradients and checks router capture. It downloads no weights and does not exercise bitsandbytes quantization. A CPU-only installation may warn about unavailable 4-bit CPU kernels.

## Long-context SFT

```bash
python3 -m experiments.sft
python3 -m experiments.qlora --check-data
python3 -m experiments.sft --records 512 --train 6 --validation 2 --out runs/long
python3 -m experiments.qlora --check-data --data runs/long --max-tokens 32768
```

Each example asks for an exact value and source or a correct abstention. Seeds start at 100000 for training and 200000 for validation. The runner rejects duplicates and overlap with the 480 benchmark seeds. The same template family appears in both splits, so held-out loss does not establish generalization to scientific documents.

The data check loads the [upstream compatibility tokenizer](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/main/tokenizer-compat) and chat template only. This avoids executing custom tokenizer code. Control-token IDs may differ from the reference tokenizer. Keep this choice fixed across comparisons. Use the same pinned `--revision` for checks and training. Check lengths again when changing revisions.

| Local CPU check | Examples | Actual sequence lengths |
|---|---:|---:|
| 128 records | 40 train + 10 validation | 6,167–6,730 |
| 512 records | 6 train + 2 validation | 24,425–26,501 |

These are tokenizer counts, not training timings. The cap rejects oversized rows before model loading. The script never truncates an answer or pads short inputs to the cap.

## QLoRA

```bash
python3 -m experiments.qlora --steps 2 --trace --out runs/adapter
```

This downloads the original [Qwen4 checkpoint](https://huggingface.co/Qwen/Qwen4-35B-A3B), requests NF4 double quantization for eligible modules and freezes base weights. Some expert parameters and embedding tables can remain unquantized. Verify the actual memory footprint on your GPU. Fit on 96 GB is unverified. Begin with a short example and use fresh output directories.

The loop uses rank 8 by default on query and value projections, BF16 autocast, activation checkpointing and one example per optimizer step. It computes shifted cross-entropy only on the assistant continuation, including the template terminator. Only the required trailing logits are requested. Two steps test the code path. Assess quality on independent tasks before reporting improvement.

Inspect `steps.jsonl`, `metrics.json` and the saved `lora/` adapter. Validation loss is the mean of per-example answer losses before and after training. Record the exact model revision, package versions and environment. The GGUF runner does not automatically load the adapter.

## Flash Attention

```bash
python3 -m experiments.attention --device cpu --backend math --length 32 --iters 2
python3 -m experiments.attention --backend math --length 2048
python3 -m experiments.attention --backend flash --length 2048
```

The [SDPA backend selector](https://docs.pytorch.org/docs/stable/generated/torch.nn.attention.sdpa_kernel.html) forces the requested backend. Unsupported combinations fail explicitly. Compare the same GPU, dtype and shape. The program checks up to 256 positions against FP32 math, warms up three times and synchronizes before and after the timed loop. Peak allocation includes live inputs. Dense causal attention is a microbenchmark. Qwen4 also uses specialized attention paths. Do not extrapolate these timings to model latency.

## CUDA kernel optimization

```bash
make rmsnorm ARCH=sm_120
./build/rmsnorm
```

A CUDA Toolkit supporting the selected target is required. The FP32 benchmark compares scalar loads and a shared-memory reduction with aligned float4 loads and warp shuffles on 1,024 rows of width 4,096. Each variant must pass a CPU reference check before reporting CUDA event time over 100 launches. Width is fixed and divisible by four. This standalone kernel is not linked into llama.cpp.

## MoE expert residency

```bash
python3 -m experiments.residency runs/adapter/routes.jsonl --capacity 16 --warmup 128
```

The optional trace pass after training records only layer names and ordered top-k expert IDs from the validation forward pass. Capturing IDs introduces synchronization and storage overhead. Keep tracing disabled for latency measurements.

For each layer, replay first warms an LRU cache and counts expert frequencies. It then compares LRU replacement against pinning the most frequent experts from that prefix. Each token's choices are scored before updating the cache. Rates aggregate expert lookups across layers. A larger hit rate is a hypothesis to test with real transfers. The replay does not move model weights or measure decode speed.

## Validation status

Offline tests cover seed isolation, answer boundaries, overflow rejection, route replay, LoRA gradients on a tiny model and CPU math attention. The CUDA kernel compiled for SM 120. Full-checkpoint NF4 training, CUDA parity, Flash Attention timings and real deployment gains remain unmeasured.
