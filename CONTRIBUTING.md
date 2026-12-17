# Contribute a falsifiable result

A reproducible failure is valuable. Include the exact cell ID and seeds, weight hashes, llama.cpp build, allocation time and host RAM. Attach sanitized server startup logs so reviewers can see the actual offload placement and cache types. The [measurement form](https://github.com/cwRising/Qwen4-ContextLab/issues/new?template=measurement.yml) collects these details.

For code changes, run `make check` from the root. This uses Python 3.10+, Node 18+, Make, a C11 compiler, C++17, Go 1.21+ and Rust 2021. GPU changes should also compile via `make cuda`. Say whether you ran the binary. Include an offline regression test whenever scoring or resume behavior changes.

Keep the existing trial IDs stable. Changes to the generator, sample definition or normalization require a new study ID and separate outputs. Never commit real user documents or credentials.
