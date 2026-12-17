# Optional developer tools

The baseline benchmark runs without these binaries. Each one serves a separate audit task.

```bash
make native tools
python3 -m contextlab demo | python3 -c 'import sys,json; print(json.load(sys.stdin)["prompt"])' > build/prompt.txt
./build/audit '[S000001]' < build/prompt.txt
python3 -m contextlab plan --list | ./build/shard -parts 3 -index 0
./build/footprint models/*.gguf
```

- **C and C++** find the first UTF-8 byte offset for a literal source marker. Byte fraction differs from token position, especially for Chinese text.
- **Go** divides a stable list into disjoint batches for sequential sessions. Keep input order fixed. The tool rejects duplicates.
- **Rust** sums the file lengths of distinct shard paths. Weight file length cannot predict VRAM use.

### CUDA parity check

With CUDA Toolkit 13 and a compatible driver, compile for the [RTX PRO 6000 Blackwell Server Edition (compute capability 12.0)](https://developer.nvidia.com/cuda/gpus) and compare the byte search against the C implementation.

```bash
make cuda ARCH=sm_120
./build/audit-cuda '[S000001]' < build/prompt.txt
```

The GPU routine performs a grid-stride byte search followed by an atomic minimum. It checks equality with the CPU result. It is independent of the model and provides no evidence of inference acceleration. CUDA compilation and execution are separate validation steps.
