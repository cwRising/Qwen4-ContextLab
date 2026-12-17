# Compute request · one RTX 5090

**Proposed ceiling of 800 GPU-hours. No award or paid run is claimed.**
The request is for one 32 GB card at a time. It does not include an additional allocation for a 4090. The project is maintained under [cwRising](https://github.com/cwRising). The public [history](https://github.com/cwRising/Qwen4-ContextLab/commits/main/) and a fresh challenge posted by the maintainer can support ownership review.

| Work | Basis | GPU-hours |
|---|---|---:|
| Setup and environment checks | Includes up to 2 h for the pilot | 20 |
| Matched trials | 14,400 requests × 180 s / 3,600 | 720 |
| Faults, reruns and validation | Reserve, used only if needed | 60 |
| **Total** | **Hard study ceiling** | **800** |

The 180 seconds are a planning assumption. At an illustrative $0.70 per hour the full ceiling would cost $560 before other charges. Check current prices and grant conditions separately. No code in this repository rents hardware or controls your billing account.

## Pilot first

Run 10 samples in each of 12 cells covering 8K and 32K, both weights and all three profiles. Budget 6 hours for 120 attempts plus 2 for setup. These are the first jobs of the full manifest. Keep the same ledger, build and model revisions to avoid duplicate charges. If the build changes, preserve the old costs and start a separate ledger.

Before scaling, record actual provisioned seconds and extrapolate from time per cell. Probe each longer window once before committing to a sweep. Drop infeasible cells with a reason. If the projected total exceeds the remaining budget, reduce matched repetitions across comparable cells and report the reduced sample size. A failed feasibility probe is a result.

## Accounting

Charge time from allocation through release, including setup, crashes, rejected inputs and reruns. Keep provider timestamps separately. The CLI's time flag only checks before starting a trial. It cannot stop a rental. Set a provider-side limit if available, monitor the clock and release the host before the cap. Report extra seconds as total allocated time minus summed ledger time for sequential execution.

## Attribution

If Lium provides compute, the README, public measurements and resulting technical note will acknowledge Lium and identify the supported GPU and hours. Until then, [Lium Grants](https://lium.io/grants) is a prospective funding source only.
