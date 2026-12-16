# Clef-Flash oQ4e spike (DM-01/DM-02 screen)

Date 2026-12-15. Accepted oMLX build `d476a3ab85904461777f78ad92d289ea9ae9f8dd`, M1 Max 64 GB, AC 60 W.

## Candidate

[Jundot/clef-flash-oQ4e](https://huggingface.co/Jundot/clef-flash-oQ4e) @ `85d863dcad811448d803947b07fb22ee005fa469`, Apache-2.0, Qwen3.5-9B backbone (hidden 4096, 32 layers, 3:1 GDN/full attention) plus vision encoder and joint schema head. 6.57 GB on disk (`joint_head.safetensors` 243,538,016 B, shards 5,015,242,326 B and 1,315,740,631 B, matching the manifest). Native path: `omlx/models/clef.py` through `/v1/systemone`; discovered as `model_type: decision`, `max_model_len` 262144, encoder limit `MAX_LENGTH` 16384 tokens.

The default Hugging Face xet transfer stalled at 16 MB; `HF_HUB_DISABLE_XET=1` downloaded in 9.5 min.

## Method

Isolated second server, daily server on :8000 left running and untouched:

    omlx serve --model-dir ~/.omlx/decision-models --base-path ~/.omlx/decision-spike --port 8001 --headless --no-cache --memory-guard-gb 12

Probe: `lab/decision_probe.py` (8 labeled tickets cycled; `urgent` noul, `category` choice, `severity` 4-level score). 2 warm-ups excluded, 15 measured requests per shape, sequential.

## Results (measured)

| Shape | Input tokens | Questions | p50 s | p95 s | max s | Decisions/s | Accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| short-1q | 167 | 1 | 0.684 | 0.693 | 0.693 | 1.46 | 15/15 |
| short-3q | 386 | 3 | 1.509 | 1.523 | 1.523 | 1.99 | 37/45 |
| 2k-1q | 2104 | 1 | 7.305 | 7.385 | 7.385 | 0.14 | 15/15 |
| 2k-3q | 2323 | 3 | 8.106 | 8.134 | 8.134 | 0.37 | 41/45 |

- Zero failures, zero output tokens, probabilities finite and normalized on every answer. The first request of 256 tokens, including model load, took 10.9 s.
- Latency is linear in input tokens at about 250–290 input tokens/s; question count adds only its schema tokens.
- Misses: `short-3q` 6 `severity` and 2 `category` (tickets 7 and 15, the SSO-session bug); `2k-3q` 4 `severity`. Severity labels are subjective, so this is a small-sample screen and says nothing about small accuracy gaps. `urgent` and `category` otherwise correct.
- Footprint: 6.9 GB after load, 9.5 GB peak. Host swap used rose from 7.4 GB to 12.3 GB (of 13.3 GB) while co-resident with the 21 GB daily server and stayed there after the spike server stopped; pressure level stayed 2 (warn) throughout and was already 2 before the spike.

## Standalone rerun

The daily model was unloaded through `POST /v1/models/Qwen4-35B-A3B-oQ4e-mtp/unload` (daily server left up, 0 requests), leaving swap used at 4.4 GB of 6.1 GB and pressure level 1. AC 60 W, same four shapes, 15 measured requests each (`standalone/`).

| Shape | p50 s | p95 s | max s | Decisions/s | Accuracy |
| --- | --- | --- | --- | --- | --- |
| short-1q | 0.694 | 0.742 | 0.742 | 1.41 | 15/15 |
| short-3q | 1.493 | 1.548 | 1.548 | 2.00 | 37/45 |
| 2k-1q | 7.362 | 7.463 | 7.463 | 0.14 | 15/15 |
| 2k-3q | 8.162 | 8.326 | 8.326 | 0.37 | 41/45 |

Footprint 7.0 GB, peak 9.5 GB; no swap growth. Latency matches the co-resident run within 3%, so the speed is intrinsic to this model on this host (about 250-290 input tokens/s), not contention.

## Verdict

Rejected for adoption as an always-available co-resident decision model on speed. It fails the DM-05 heuristic (short warm p95 around 1 s or less) for every shape except a single question on a ~170-token state, and it costs 7 GB resident, 9.5 GB peak. Functionally it is sound: native typed answers, normalized probabilities, zero autoregressive output, correct on `urgent` and (nearly) `category`.

Retry triggers: an oMLX decision-engine prefill speedup (it reaches only 250-290 tokens/s, below Qwen4 cold prefill), or a workload of single-question states under ~200 tokens where 0.7 s is acceptable. Not measured, and not worth measuring on this evidence: the Qwen4-low baseline, a compact challenger (`d3-lite`/`d3-mini`), Clef 2, concurrency, coding interference.

## Reproduce

    HF_HUB_DISABLE_XET=1 python -c "from huggingface_hub import snapshot_download as d; d('Jundot/clef-flash-oQ4e', revision='85d863dcad811448d803947b07fb22ee005fa469', local_dir='~/.omlx/decision-models/clef-flash-oQ4e')"
    python3 lab/decision_probe.py --model clef-flash-oQ4e --port 8001 --shape short-3q --repeats 15 --out OUT.jsonl

Raw rows: `clef-flash-oQ4e-<shape>.jsonl`, summaries `clef-flash-oQ4e-summary.jsonl`, server log `clef-flash-oQ4e-serve.log`.
