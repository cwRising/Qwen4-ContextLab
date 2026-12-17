"""Text-only Qwen4 SFT with NF4 weights, optional router capture and held-out loss."""

import argparse
import json
from pathlib import Path

from .sft import encode


def answer_loss(model, ids, start, device):
    import torch

    tokens = torch.tensor([ids], dtype=torch.long, device=device)
    # The logit immediately before the answer predicts its first token.
    keep = len(ids) - start + 1
    logits = model(input_ids=tokens, use_cache=False, logits_to_keep=keep).logits
    return torch.nn.functional.cross_entropy(
        logits[0, -keep:-1].float(), tokens[0, start:]
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", default="Qwen/Qwen4-35B-A3B")
    p.add_argument("--revision", default="main")
    p.add_argument("--data", type=Path, default=Path("runs/sft"))
    p.add_argument("--out", type=Path, default=Path("runs/adapter"))
    p.add_argument("--max-tokens", type=int, default=8192)
    p.add_argument("--steps", type=int, default=2)
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--rank", type=int, default=8)
    p.add_argument("--check-data", action="store_true")
    p.add_argument("--trace", action="store_true")
    a = p.parse_args()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        a.model, revision=a.revision, subfolder="tokenizer-compat"
    )

    def split(name):
        with (a.data / (name + ".jsonl")).open() as f:
            for line in f:
                yield json.loads(line)

    seen = set()
    sizes = {}
    for name in ["train", "validation"]:
        lengths = []
        for row in split(name):
            if row["seed"] in seen or 0 <= row["seed"] < 480:
                raise ValueError("Overlapping seeds")
            seen.add(row["seed"])
            ids, start = encode(row, tokenizer, a.max_tokens)
            lengths.append(len(ids))
        sizes[name] = [len(lengths), min(lengths), max(lengths)]
    print("Examples, min and max actual tokens", sizes)
    if a.check_data:
        return
    if not 1 <= a.steps <= sizes["train"][0]:
        p.error("Use 1 to train-set size steps")
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import BitsAndBytesConfig, Qwen4MoeForConditionalGeneration

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        p.error("Training requires a BF16-capable CUDA device")
    torch.manual_seed(42)
    a.out.mkdir(parents=True, exist_ok=False)
    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    base = Qwen4MoeForConditionalGeneration.from_pretrained(
        a.model,
        revision=a.revision,
        device_map={"": 0},
        dtype=torch.bfloat16,
        quantization_config=quant,
    )
    base.requires_grad_(False)
    base.activation_checkpointing_enable(
        activation_checkpointing_kwargs={"use_reentrant": False}
    )
    adapter = LoraConfig(
        r=a.rank,
        lora_alpha=2 * a.rank,
        target_modules=["q_proj", "v_proj"],
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(base, adapter)
    trainable = [v for v in model.parameters() if v.requires_grad]
    if not trainable:
        raise RuntimeError("No trainable parameters")
    model.print_trainable_parameters()
    optim = torch.optim.AdamW(trainable, lr=a.lr)

    def loss(row):
        ids, start = encode(row, tokenizer, a.max_tokens)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            value = answer_loss(model, ids, start, "cuda")
        if not torch.isfinite(value):
            raise FloatingPointError("Non-finite loss")
        return value

    @torch.no_grad()
    def evaluate():
        model.eval()
        return sum(loss(r).item() for r in split("validation")) / sizes["validation"][0]

    before = evaluate()
    model.train()
    with (a.out / "steps.jsonl").open("w") as log:
        for step, row in enumerate(split("train"), 1):
            if step > a.steps:
                break
            optim.zero_grad(set_to_none=True)
            value = loss(row)
            value.backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0, error_if_nonfinite=True)
            optim.step()
            print(
                json.dumps(dict(step=step, seed=row["seed"], loss=value.item())),
                file=log,
                flush=True,
            )
    after = evaluate()
    model.save_pretrained(a.out / "lora")
    tokenizer.save_pretrained(a.out / "lora")
    result = dict(
        args=vars(a),
        revision=getattr(base.config, "_commit_hash", None),
        sizes=sizes,
        validation_loss_before=before,
        validation_loss_after=after,
        peak_bytes=torch.cuda.max_memory_allocated(),
    )
    (a.out / "metrics.json").write_text(json.dumps(result, default=str, indent=2))
    if a.trace:
        from .residency import capture

        with capture(model, a.out / "routes.jsonl"):
            evaluate()


if __name__ == "__main__":
    main()
