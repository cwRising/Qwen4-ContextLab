# Cloud deployment guides

Choose one setup guide to prepare a Linux host. The four links below are documentation references. ContextLab has no confirmed sponsorship or completed hardware run with these providers.

| Platform | Official deployment guide | What to check |
|---|---|---|
| AWS | [Get started with Amazon EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html) | Compare [G7e specifications](https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html). The single-GPU `g7e.2xlarge` is one candidate. Check host RAM and disk for the chosen shards. |
| Microsoft Azure | [Create a Linux VM](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/quick-create-portal) | In the [NC RTX PRO 6000 BSE v6 table](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nc-rtxpro6000-bse-v6-series), `Standard_NC144ds_xl_RTXPRO6000BSE_v6` lists one full 96 GB GPU. Smaller fractional sizes do not meet the study requirement. |
| Vast.ai | [Select and rent a GPU instance](https://docs.vast.ai/guides/get-started/quickstart) | Filter offers by the exact Server Edition, GPU count and memory. Inspect the actual device after connecting. |
| Runpod | [Create and manage a Pod](https://docs.runpod.io/pods/manage-pods) | Select one GPU and verify the edition in the running Pod. Keep the ledger on persistent storage or export it before termination. |

## Verify the study target

Study 02 targets **1 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB)**. The [750 GPU-hour ceiling](budget.md) covers the study as a whole. The links above do not reserve GPUs, indicate current availability or request additional allocations. Check account access, region, pricing and storage terms before provisioning.

Run the following commands on the GPU host after cloning the project.

```bash
cd Qwen4-ContextLab
python3 -m contextlab preflight
python3 -m contextlab plan --pilot
python3 -m contextlab launch Q2_K-8192-auto
```

The first command after entering the directory checks the device name, count and memory reported by `nvidia-smi`. Investigate any mismatch before collecting measurements. The `launch` command prints the proposed local server command for review.

Follow the [pilot runbook](runbook.md) for model verification, telemetry and shutdown. Keep the model server on loopback. Export run logs and release the host when finished.

[Provider logo credits](../docs/assets/cloud/NOTICES.md)
