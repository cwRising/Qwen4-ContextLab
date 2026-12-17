# Work with an attempt ledger

The [browser viewer](https://cwrising.github.io/Qwen4-ContextLab/#viewer) accepts a single JSONL file up to 32 MiB. It groups results on the local device. Use the command line for larger inputs.

```bash
python3 analysis/load.py by_cell < runs/results.jsonl > runs/cells.csv
python3 analysis/load.py by_depth < runs/results.jsonl > runs/depth.csv
python3 analysis/paired.py runs/results.jsonl Q2_K-8192-auto Q2_K-8192-kv8
```

Each SQL report uses a new in-memory SQLite database. The depth report groups answerable attempts by target position and language. A tokenizer failure may lack a recorded position. Treat its blank group as missing metadata, never as a success. The paired comparison computes the difference in verified rates (right minus left) using 2,000 paired resamples with a fixed seed. It rejects missing or mismatched prompt hashes and seed sets.

### Ledger fields

| Fields | Meaning |
|---|---|
| id, cell, seed, sample, repeat | Unique study attempt, configuration and generator indices |
| tag, plan | Operator environment label and SHA-256 of the serialized plan |
| quant, profile, window | Requested settings, subject to independent verification |
| language, depth, answerable | Task metadata. Depth is nominal record fraction |
| records, input_tokens, prompt_sha256 | Record count, raw text tokenizer count and hash of the UTF-8 prompt |
| expected, source, output, usage | Expected answer, expected record ID, raw model message and server counters |
| status, error | ok, malformed or error, with an optional diagnostic |
| correct, verified, abstained | Exact answer, supported answer, or correct abstention |
| elapsed_s, generation_s | Wall time per attempt and optional completion-call time |

### Interpreting a report

The 95th percentile uses nearest rank. Costs use sequential elapsed time plus optional overhead for the overall estimate. Per-cell estimates exclude unassigned overhead. With several rental prices compute total spend from each invoice segment before dividing by the total verified answers. The single-rate CLI cannot infer variable prices.

Inspect [the mock ledger](../examples/mock.jsonl) to see one verified response, one error and one correct abstention. These minimal rows test arithmetic only. Expected verified rate is 1/2 and total elapsed time is six synthetic seconds.
