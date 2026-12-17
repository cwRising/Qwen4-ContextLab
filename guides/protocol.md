# OpenScholar-1M · pilot protocol

**Target** — 1 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB). The study shares a [750 GPU-hour ceiling](budget.md) across all 30 configurations. Allocation and run time are prospective.

## Primary question

At a fixed context capacity, which feasible configuration minimizes the cost of an answer supported by the correct record? Compare the two GGUF quantizations first within the same placement profile. Then compare placement profiles within each quantization. Report quality and cost together so that cheap guesses are visible.

## Experimental unit

One unit is one request to a single server slot. Use the same host, CPU affinity, GPU power limit, driver, llama.cpp revision, sampling settings and tokenizer across compared cells. For each window and seed the input hashes must match. A difference in hashes invalidates the paired analysis for that comparison.

| Profile | Change relative to automatic placement | What to verify in the startup log |
|---|---|---|
| auto | Let the backend choose GPU layers | Layer count, memory split and cache type |
| host8 | Keep MoE weights for the first eight layers on CPU | Actual host buffers and offload decisions |
| kv8 | Request Flash Attention and Q8_0 K/V caches | Both cache types and kernel support |

The third arm is a joint intervention. It cannot isolate the independent effect of quantizing a cache unless the attention backend also matches. Automatic placement can change when free memory changes. Report actual placement, including any CPU fallback.

## Before a sweep

1. Pin and hash model shards. Confirm the chat template, supported CLI flags and JSON mode using one short prompt.
2. Capture the environment. Exclude simultaneous tenants when possible and document resource sharing.
3. Run the [10 GPU-hour pilot](pilot-benchmark.md) with up to 120 requests across all 30 configurations. Rotate cell order across blocks and record that order. The manual client runs one cell per invocation. The [automated runner](lium.md) runs cells sequentially.
4. If a server cannot start, record the attempted flags, stderr excerpt, peak memory if available and allocated seconds. Mark the configuration infeasible. Never substitute shorter prompts under the same label.
5. Use the same model revisions throughout. Stop early when the cost projection exceeds the remaining allocation.

## Length and timing

The tokenizer endpoint measures the raw message. A bounded search fits 95–98% of the intended window in at most 14 calls. The final message allows for chat framing and 96 generated tokens. Inspect server usage and warnings for context shifts. A prompt count below the raw count or above capacity is marked as an error. These checks alone cannot detect all silent truncation.

Wall seconds include generation of the records, tokenizer requests, HTTP and completion. Generation seconds include the entire non-streaming completion call. They do not measure time to first token. Disable prompt reuse where supported and report unexpected caching. With a single slot these measurements describe latency under sequential load only.

## Analysis and limits

The primary quality rate is the number of correct answer-and-source pairs divided by all answerable requests, including failures. Report correct abstentions out of missing-target requests separately. One seed per synthetic document means the three blocks are disjoint examples. The paired bootstrap estimates sampling uncertainty over examples, not variation across GPUs.

The current task tests single-record lookup. Success does not establish multi-hop reasoning, scientific validity, citation entailment in real papers, or performance at one million tokens. A later study would require openly licensed documents, versioned source snippets, independent annotations and a separate manifest.
