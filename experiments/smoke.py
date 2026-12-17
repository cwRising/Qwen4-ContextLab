"""CPU integration check with random weights. Does not exercise NF4."""

import json
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import Qwen4MoeConfig, Qwen4MoeForConditionalGeneration

from experiments.qlora import answer_loss
from experiments.residency import capture, replay

cfg = Qwen4MoeConfig(
    text_config=dict(
        vocab_size=256,
        bos_token_id=1,
        eos_token_id=2,
        hidden_size=64,
        head_dim=32,
        num_attention_heads=2,
        num_key_value_heads=1,
        ngram_vocab_size_base=512,
        num_experts=4,
        num_experts_per_tok=2,
        num_hidden_layers=1,
        layer_types=["full_attention"],
        moe_intermediate_size=32,
        hc_lowrank=8,
        heads_per_ngram=2,
        indexer_head_dim=32,
        shared_expert_intermediate_size=32,
        indexer_n_heads=2,
        mtp_num_hidden_layers=0,
    ),
    vision_config=dict(
        depth=1, hidden_size=64, num_heads=2, intermediate_size=64, out_hidden_size=64
    ),
)
torch.manual_seed(42)
model = Qwen4MoeForConditionalGeneration(cfg)
model.requires_grad_(False)
model.activation_checkpointing_enable(
    activation_checkpointing_kwargs={"use_reentrant": False}
)
model = get_peft_model(
    model,
    LoraConfig(
        r=2, lora_alpha=4, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"
    ),
)
model.train()
ids = list(range(10, 26))
val = answer_loss(model, ids, 11, "cpu")
val.backward()
assert torch.isfinite(val) and any(
    p.grad is not None and p.grad.abs().sum() > 0 for p in model.parameters()
)
print("LoRA gradients OK")
model.eval()
import tempfile

tmp = tempfile.TemporaryDirectory()
p = Path(tmp.name) / "tiny.jsonl"
with torch.no_grad(), capture(model, p):
    answer_loss(model, ids, 11, "cpu")
assert replay(map(json.loads, p.read_text().splitlines()), 2, 4)["lookups"] == 24
print("Router capture OK")
tmp.cleanup()
