# Run a controlled pilot

## Offline inspection

```bash
python3 -m contextlab plan --pilot
bash scripts/pilot.sh
python3 -m contextlab report examples/mock.jsonl --rate 1.50
python3 analysis/load.py by_cell < examples/mock.jsonl
```

The $1.50 rate is an example. Use the observed rate for your own reports. The pilot script prints launch and client commands. They run in different terminals. The example file is a synthetic parser fixture. For an isolated CLI preview, build `docker build -t contextlab .` and run `docker run --rm contextlab demo`. The container contains only the client. It does not install a model or inference server.

## Hardware session

See the [cloud deployment guides](cloud.md) for provider documentation and a single-device checklist.

Use a Linux host with adequate disk, CPU RAM and one NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB). Check the required host resources against your chosen shards before renting. The optional `python3 scripts/offers.py` queries the [public Lium feed](https://docs.lium.io/developers/public-nodes-feed). Verify availability, machine terms, CPU and actual rates independently.

The [pilot](pilot-benchmark.md) has a 10 GPU-hour cap including shutdown. The [compute plan](budget.md) sets a 750 GPU-hour ceiling for the entire study. Use `python3 -m contextlab preflight` on the inference host before starting. This optional diagnostic uses `nvidia-smi` to verify a single visible device and the exact model. It flags device memory below 90% of nominal capacity to allow for memory reserved by the system. An unsuccessful check needs investigation before reporting any run under this hardware label.

Build [llama.cpp](https://github.com/ggml-org/llama.cpp) with CUDA support and a revision supporting the Qwen4 MoE architecture. Make sure `llama-server` is on your PATH. Check `llama-server --help` for supported flags. Record a commit SHA, all model file hashes and the actual chat template. If a feature is unavailable, mark that cell unsupported.

```bash
mkdir -p runs
python3 -m contextlab preflight > runs/hardware.json
bash scripts/snapshot.sh models/*.gguf > runs/environment.txt
bash scripts/monitor.sh > runs/telemetry.csv
```

In a separate terminal generate the command below. Check that all shards are present. Start the printed command and keep the full startup log.

```bash
python3 -m contextlab launch Q2_K-8192-auto \
  --model models/Qwen4-35B-A3B-Q2_K-00001-of-00003.gguf
```

Run the first command as a smoke test. Defer the remaining three cases until after probing 128K and 256K. Restart the matching server before resuming this cell. Compare the server log to the intended cell. The client trusts the cell name you provide. It cannot verify weights or placement from a completion response.

```bash
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 1
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 3
python3 -m contextlab report runs/results.jsonl --rate 1.50
```

Use the other cells printed by `bash scripts/pilot.sh` one at a time. Shut down the previous server before starting the next. Preserve the run tag and plan when promoting an unchanged pilot to a full run. The same cell with `--limit 480` without `--pilot` skips recorded IDs. The default 30-minute soft time limit can stop a batch before the requested count. Resume only after checking the allocation clock.

## Failure recovery

- One writer per ledger. Stop the client before copying results.
- After three consecutive request errors the client stops. Check the server, model and logs before proceeding.
- A malformed or partial JSON line blocks resume. Preserve a copy, inspect the last line and recover complete records in a new file. Reconcile missing time against provider billing.
- For retries use a new file with an explicit reason. Keep original failures and avoid selecting the better answer after seeing both.
- Stop the server and telemetry, save logs, release the rental and reconcile billed seconds. Closing a terminal may leave charges running.
