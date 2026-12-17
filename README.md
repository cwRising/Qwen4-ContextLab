<div align="center">
  <img src="docs/assets/logo.png" width="94" alt="ContextLab mark">
  <h1>Qwen4 ContextLab</h1>
  <p><strong>What does it cost to find the right answer and cite the right source?</strong></p>
  <p><a href="https://cwrising.github.io/Qwen4-ContextLab/">Interactive lab</a> · <a href="#quickstart">Quickstart</a> · <a href="research/protocol.pdf">Research brief</a> · <a href="plans/rtx-pro-6000.json">Experiment matrix</a> · <a href="guides/budget.md">Compute plan</a></p>
  <a href="https://github.com/cwRising/Qwen4-ContextLab/actions/workflows/checks.yml"><img src="https://github.com/cwRising/Qwen4-ContextLab/actions/workflows/checks.yml/badge.svg" alt="Checks"></a>
  <img alt="Status" src="https://img.shields.io/badge/study-pre--pilot-534ad7">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-2563eb">
  <img alt="Model format" src="https://img.shields.io/badge/GGUF-llama.cpp-007d7b">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-182442"></a>
</div>

A model returns **427**. Two stations recorded that value. Only one matches the question. If the model cites the other station, answer-only grading misses the mistake.

ContextLab tests **Qwen4-35B-A3B** on English and Chinese records with near-matching identifiers, conflicting readings and deliberately missing evidence. Every attempt consumes time. Only an exact answer with the correct source earns credit.

<div align="center">
  <h3>Cloud deployment guides</h3>
  <p>Open the provider’s official setup instructions.</p>
  <table>
    <tr>
      <td align="center" width="165"><a href="https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/cloud/aws-dark.svg"><img src="docs/assets/cloud/aws.svg" height="36" alt="AWS"></picture><br>Amazon EC2 ↗</a></td>
      <td align="center" width="165"><a href="https://learn.microsoft.com/en-us/azure/virtual-machines/linux/quick-create-portal"><img src="docs/assets/cloud/azure.svg" height="36" alt="Microsoft Azure"><br>Azure VM ↗</a></td>
      <td align="center" width="165"><a href="https://docs.vast.ai/guides/get-started/quickstart"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/cloud/vast-dark.svg"><img src="docs/assets/cloud/vast.svg" width="100" height="36" alt="Vast.ai"></picture><br>Vast.ai GPU ↗</a></td>
      <td align="center" width="165"><a href="https://docs.runpod.io/pods/manage-pods"><img src="docs/assets/cloud/runpod.svg" height="36" alt="Runpod"><br>Runpod Pod ↗</a></td>
    </tr>
  </table>
  <p><a href="guides/cloud.md">Single-GPU setup checklist</a> · <a href="docs/assets/cloud/NOTICES.md">Logo credits</a></p>
</div>

[![Qwen4 ContextLab interactive test and hardware plan](assets/site.png)](https://cwrising.github.io/Qwen4-ContextLab/)

## Study 02 · Single-GPU evaluation

**Requested compute — 1 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB), 750 GPU-hours total.**

The goal is to help researchers choose a context window and memory strategy based on what a usable citation costs. As the input grows, model weights, the attention cache and temporary buffers compete for the same 96 GB. We will compare three memory configurations on one device and report both the quality of the evidence and the cost of retrieving it.

The **128K and 256K** windows account for 552 planned hours. These runs test whether the extra context helps the model find the correct record, how often a near match fools it and which settings exceed the available memory.

[![Planned GPU-hours by context window. Matched trials use 720 hours, setup uses 10 hours and contingency has 20 hours.](assets/compute.png)](https://cwrising.github.io/Qwen4-ContextLab/#compute)

> **Pre-pilot.** The 120-request pilot is part of the 14,400 planned requests. Timing allowances are estimates. The site uses illustrative data. Hardware measurements and funding are pending. See the [budget calculations and stop rules](guides/budget.md).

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

## Choose a path

| Goal | Start here |
|---|---|
| Try the task without installing software | [Three interactive examples](https://cwrising.github.io/Qwen4-ContextLab/#evidence) |
| Read the research design | [One-page PDF](research/protocol.pdf) · [Protocol](guides/protocol.md) · [Data card](research/data-card.md) |
| Run the pilot on a real host | [Setup and recovery](guides/runbook.md) · [Printable commands](scripts/pilot.sh) |
| Inspect a run locally | [Browser viewer](https://cwrising.github.io/Qwen4-ContextLab/#viewer) · [SQL and paired analysis](guides/analysis.md) |
| Reproduce an anomaly | [Native audit tools](guides/utilities.md) · [Measurement template](research/report-template.md) |

## One controlled sweep

| Dimension | Planned values | Why vary it? |
|---|---|---|
| Weights | Q2_K, Q4_K_M | Compare memory pressure and extraction accuracy |
| Context capacity | 8K, 32K, 64K, 128K, 256K | Locate the first infeasible or unreliable window |
| Placement and cache | auto, host8, kv8 | Test CPU expert placement and quantized KV cache separately |
| Records | English and Chinese, three target depths, 20% absent | Catch positional bias, near matches and guesses |
| Sampling | 160 cases × 3 disjoint seed blocks per cell | Reuse the same cases across configurations |
| Device | One RTX PRO 6000 Blackwell Server Edition, 96 GB | Keep hardware and memory capacity fixed |

The [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) describes the upstream model. We target the [ggml-org GGUF conversions](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) through [llama.cpp](https://github.com/ggml-org/llama.cpp). A supported context length does not guarantee that the weights, cache and scratch buffers fit a particular card.

## Run one hardware trial

Use a CUDA build of `llama-server` that supports the model and the chosen cache profile. Review the command printed by `launch` before executing it in a separate terminal. The server may download multiple large shards. Pin model files, record their hashes and use `--model /path/to/first-shard.gguf` for a controlled run.

```bash
python3 -m contextlab preflight\npython3 -m contextlab launch Q2_K-8192-auto
# Once the matching server is running locally
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 1
python3 -m contextlab report runs/results.jsonl --rate 1.50
```

Run `preflight` on the inference host. It checks the GPU model, device count and reported memory using `nvidia-smi`. The example rate is illustrative. Replace it with the actual billed rate.\n\nRun a single server slot. Restart the server with the matching flags when changing cells. The CLI defaults to one request and records each attempt before proceeding. Resume by using the same output path and tag. A different model build or tokenizer needs a new ledger.

## What earns credit?

| Evidence in the records | Model reply | Verified | Correct abstention |
|---|---|:---:|:---:|
| Station C-18 recorded 427 in S02 | 427 · S02 | Yes | — |
| Station C-18 recorded 427 in S02 | 427 · S03 | No | — |
| Station C-18 recorded 427 in S02 | 412 · S02 | No | — |
| Station C-18 is absent | UNKNOWN · NONE | No | Yes |

[Try the examples](https://cwrising.github.io/Qwen4-ContextLab/#evidence) or [open a local results ledger](https://cwrising.github.io/Qwen4-ContextLab/#viewer). The web viewer processes files in your browser.

## The metric

$$
C_{\mathrm{verified}} = \frac{\mathrm{billed\ GPU\ hours}\ \times\ \mathrm{hourly\ rate}}{\mathrm{correct\ answers\ with\ matching\ source\ IDs}}
$$

- A valid answer must match the expected numeric string and its source ID exactly.
- A correct abstention is reported separately. It cannot lower the unit cost by padding the denominator.
- Invalid JSON, timeouts and failed trials still consume time. Zero verified answers produce `null`.
- For an allocation-level estimate, pass `--extra-seconds` to include setup and idle time omitted from the sequential request ledger.

## Audit trail

```mermaid
flowchart LR
  A[Seed and window] --> B[Token fit]
  B --> C[Local inference]
  B --> D[Prompt hash]
  C --> E[Strict grader]
  D --> F[Attempt ledger]
  E --> F
  F --> G[SQL reports]
  F --> H[Browser viewer]
```

Every completed prompt fit records the generator seed, record count and a SHA-256 digest. Rebuild the exact prompt without running inference. The command refuses to export it if the regenerated bytes differ.

```bash
python3 -m contextlab replay runs/results.jsonl openscho-02/Q2_K-8192-auto/0/0 > prompt.txt
python3 analysis/load.py by_depth < runs/results.jsonl
```

### Developer checks

```bash
python3 -m unittest discover -s tests -v   # Python and a mock HTTP server
node --test tests/metrics.test.js          # Calculator and local ledger viewer
make native tools                          # C, C++, Go and Rust
make cuda ARCH=sm_120                      # Optional CUDA Toolkit build
```

The optional CUDA tool checks byte-search parity against a C reference. It does not accelerate Qwen4. The Rust tool measures shard bytes on disk and the Go utility divides the study into resumable batches. See [the tool guide](guides/utilities.md) for exact commands.

## Roadmap

- [x] Deterministic bilingual generator, missing-source controls and strict grading
- [x] Local HTTP harness, unit tests, cost model and browser viewer\n- [x] Device preflight and window-by-window GPU-hour estimates
- [ ] Publish a 120-request hardware pilot with full inference settings and allocation time
- [ ] Measure feasible windows through 256K and report failed starts
- [ ] Evaluate licensed scientific documents before exploring 512K and 1M

## Reproducibility and acknowledgments

The [study manifest](plans/rtx-pro-6000.json) drives the CLI and [interactive time budget](https://cwrising.github.io/Qwen4-ContextLab/#compute). Regenerate the website data with `python3 scripts/publish_plan.py`. CI checks that these estimates match. Planned releases include anonymized run logs, model file hashes, failed configurations and paired comparisons.

OpenScholar-1M is the longer-term research direction. This study covers synthetic, single-record retrieval up to 256K. Scientific documents and million-token tests require separate validation.

Maintained by [cwRising](https://github.com/cwRising). This is independent research, unaffiliated with the Qwen team. If Lium awards compute, we will credit Lium here and in all supported result releases. Code is distributed under [MIT](LICENSE). Upstream weights and tools retain their own licenses.


See [contribution guidelines](CONTRIBUTING.md), [security guidance](SECURITY.md) and [citation metadata](CITATION.cff).
