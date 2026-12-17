<div align="center">
  <img src="docs/assets/logo.png" width="112" alt="ContextLab mark">
  <h1>Qwen4 ContextLab</h1>
  <p><strong>What does a correct, cited answer cost on a single GPU?</strong></p>
  <p><a href="https://cwrising.github.io/Qwen4-ContextLab/">Interactive lab</a> · <a href="#quickstart">Quickstart</a> · <a href="plans/5090.json">Experiment matrix</a> · <a href="guides/budget.md">Compute plan</a></p>
  <img alt="Status" src="https://img.shields.io/badge/study-pre--pilot-534ad7">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-2563eb">
  <img alt="Model format" src="https://img.shields.io/badge/GGUF-llama.cpp-007d7b">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-182442"></a>
</div>

A model reads a thousand records. It returns the right number and cites the wrong station. A conventional answer check gives it full credit. **ContextLab gives it zero verified answers** and still charges the full run time.

[![Interactive ContextLab homepage with an illustrated stack of research records](assets/site.png)](https://cwrising.github.io/Qwen4-ContextLab/)

**OpenScholar-1M** is our long-term research track for affordable, auditable document search. We want a small research group to be able to choose a memory configuration based on how often it retrieves usable evidence. The first experiment isolates one narrow skill, finding an exact value and its supporting record among similar English or Chinese entries.

> **Pre-pilot** · The software generates cases, issues local requests and scores responses. The website uses hand-authored examples. No Qwen4 GPU measurements or sponsorships are claimed. A million-token evaluation is future work.

## Quickstart

Use Python 3.10+ from the repository root. The core CLI has no third-party Python dependencies.

```bash
git clone https://github.com/cwRising/Qwen4-ContextLab.git
cd Qwen4-ContextLab
python3 -m contextlab demo
python3 -m contextlab demo --response '{"answer":"985440","citation":"S000001"}'
python3 -m contextlab plan --pilot
python3 -m contextlab plan --list
```

Try swapping `S000001` for `S000002`. The answer stays correct, but the verified flag changes to false. Use `demo --seed 1` for a Chinese case or `demo --seed 4` for a missing station.

## One controlled sweep

| Dimension | Planned values | Why vary it? |
|---|---|---|
| Weights | Q2_K, Q4_K_M | Compare memory pressure and extraction accuracy |
| Context capacity | 8K, 32K, 64K, 128K, 256K | Locate the first infeasible or unreliable window |
| Placement and cache | auto, host8, kv8 | Test CPU expert placement and quantized KV cache separately |
| Records | English and Chinese, three target depths, 20% absent | Catch positional bias, near matches and guesses |
| Sampling | 160 cases × 3 disjoint seed blocks per cell | Reuse the same cases across configurations |
| Device | One RTX 5090, 32 GB | Bound the hardware question to one consumer GPU |

The [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) describes the upstream model. We target the [ggml-org GGUF conversions](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) through [llama.cpp](https://github.com/ggml-org/llama.cpp). A supported context length does not guarantee that the weights, cache and scratch buffers fit a particular card.

## Run one real trial

Use a CUDA build of `llama-server` that supports the model and the chosen cache profile. Review the command printed by `launch` before executing it in a separate terminal. The server may download multiple large shards. Pin model files, record their hashes and use `--model /path/to/first-shard.gguf` for a controlled run.

```bash
python3 -m contextlab launch Q2_K-8192-auto
# Once the matching server is running locally
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 1
python3 -m contextlab report runs/results.jsonl --rate 0.70
```

Run a single server slot. Restart the server with the matching flags when changing cells. The CLI defaults to one request and records each attempt before proceeding. Resume by using the same output path and tag. A different model build or tokenizer needs a new ledger.

## The metric

$$
C_{\mathrm{verified}} = \frac{\mathrm{billed\ GPU\ hours}\ \times\ \mathrm{hourly\ rate}}{\mathrm{correct\ answers\ with\ matching\ source\ IDs}}
$$

- A valid answer must match the expected numeric string and its source ID exactly.
- A correct abstention is reported separately. It cannot lower the unit cost by padding the denominator.
- Invalid JSON, timeouts and failed trials still consume time. Zero verified answers produce `null`.
- For an allocation-level estimate, pass `--extra-seconds` to include setup and idle time omitted from the sequential request ledger.

## Compute and accountability

Start with **120 pilot requests**. The full plan contains 30 cells and 14,400 requests including the pilot. A three-minute planning allowance per request plus setup and contingency yields a maximum of **800 RTX 5090 GPU-hours**. Longer windows are conditional on memory and observed cost. See the [budget and stop rules](guides/budget.md).

Maintained by [cwRising](https://github.com/cwRising). This is independent research, unaffiliated with the Qwen team. If Lium awards compute, we will credit Lium here and in all supported result releases. Code is distributed under [MIT](LICENSE). Upstream weights and tools retain their own licenses.
