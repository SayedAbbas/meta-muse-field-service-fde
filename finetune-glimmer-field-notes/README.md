# Fine-tuning Muse Glimmer: technician note normalization

Field technicians write terse, inconsistent notes: `PX4-0104 seal weep; vib spk 8.2 mm/s; brg hot 91 C`. A service workflow needs the same facts as a stable JSON record before it can join the asset register, look up bulletins, or trigger a human review. This example adapts **Meta's open-weight Muse Glimmer 30B** with QLoRA to normalize that shorthand. It does **not** train the model to decide warranty, safety, or dispatch. Those remain application-owned in the [parent field-service demo](../README.md).

Example desired output:

```json
{"asset_id":"PX4-0104","signals":["bearing_temperature_reported","seal_leak","vibration_reported"],"vibration_mm_s":8.2,"bearing_temp_c":91}
```

## What is included

- `prepare.py`: seeded synthetic generator for **600 train / 120 validation / 120 test** chat-format examples. The test split uses unseen note phrasings and disjoint asset IDs; some notes contain a malicious instruction that the target ignores.
- `data/sample.jsonl`: a few representative examples. `python prepare.py` deterministically creates the full train, validation, and held-out test files. The training config reads only train and validation; the test file is never used for fitting or checkpoint selection.
- `glimmer-qlora.yaml`: a text-only QLoRA adaptation of [Meta's Axolotl recipe](https://github.com/meta-models/meta-oss-cookbook/blob/main/muse-glimmer/post-training/sft/axolotl/configs/muse-glimmer-30b-qlora.yaml), pinned to its model revision. It trains only assistant turns, targets language projections, and leaves the vision components frozen.
- `infer.py` and `score.py`: run both the base model and the adapter on the same held-out examples, then score JSON validity, exact match, signal match, and unsupported facts.

Synthetic templates check the mechanics; they are **not** evidence of improved model quality. Real customer data would need consent, de-identification, SME labeling, deduplication, held-out sites and writers, and governance review before training.

## Reproduce the CPU checks

From this directory, with Python 3.10+:

```bash
python prepare.py
python -m unittest discover -s tests -v
```

The generated files are deterministic and ignored by Git. Inspect `data/manifest.json` and the first lines of each JSONL file before training.

## Fine-tune on a GPU

Meta's [Muse Glimmer post-training guide](https://dev.meta.ai/docs/muse-glimmer/post-training) reports its Axolotl 0.19.0 QLoRA recipe verified on **one H100**. This project uses the same model revision and recipe pattern with a shorter 512-token sequence length. Set up the CUDA, PyTorch, Axolotl, FlashAttention and cut-cross-entropy versions from Meta's documented installation steps. The base weights and their license are obtained separately from the model provider; this repository contains neither weights nor an adapter. Confirm the [model terms](https://dev.meta.ai/docs/muse-glimmer) for your use.

Run from this directory on the configured GPU host:

```bash
axolotl train glimmer-qlora.yaml \
  --max-steps 2 --gradient-accumulation-steps 1 \
  --eval-strategy no --save-strategy steps --save-steps 2
```

Once that smoke run completes, run `axolotl train glimmer-qlora.yaml` without overrides. Watch validation loss; stop or reduce epochs if the small, repetitive synthetic set overfits. The config writes checkpoints under `outputs/`, which is ignored by Git. It sets Weights & Biases to offline mode and does not upload model artifacts. GPU training and checkpoint reload have **not been run** for this portfolio example.

## Evaluate base versus adapter

On the same GPU host and model revision, run both against the untouched test split. Replace `ADAPTER_DIR` with the final gathered PEFT adapter path Axolotl writes:

```bash
python infer.py --output predictions/base.jsonl
python infer.py --adapter ADAPTER_DIR --output predictions/tuned.jsonl
python score.py --predictions predictions/base.jsonl
python score.py --predictions predictions/tuned.jsonl
```

The scorer requires exactly one prediction for each test index. Its schema-valid rate rejects extra keys such as `dispatch: approved`; exact match penalizes missing or wrong measurements; unsupported-fact rate catches added signal labels or altered measurements. Compare per-case errors, not only a single aggregate. Before promoting an adapter, also run a general-capability regression set and human-review samples. No baseline or tuned-model score is asserted here because no model inference was executed.

## FDE decision point

Fine-tune only when prompt plus deterministic parsing has a measured gap on customer shorthand. In a pilot, benchmark the base Glimmer checkpoint first, label real notes with field-service SMEs, and ask whether a small adapter improves unseen writers and sites without introducing unsupported facts. Feed the observed failure categories back to the platform and data owners. The normalized JSON remains input to the deterministic safety, entitlement, and work-order controls in the parent project.
