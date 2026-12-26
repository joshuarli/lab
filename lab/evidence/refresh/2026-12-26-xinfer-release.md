# xinfer: release build, a real FX turn, 8K tokens and plain MLX

December 26, 2026. Design, written before the first measurement. Joshua approved these four steps.
They close gaps of [XINF-6](2026-12-25-xinfer-stage6-real.md#remaining-gaps-honest) and give one speed
comparison. Nothing is tuned here: XINF-7 stays closed.

**Why.** Every xinfer script ran a debug build of XSH. Its times say nothing about the engine, and a
real FX turn did not finish. A [new Metal engine](https://github.com/ricfulop/MIT-CBA-Glimmer15-Blood/tree/9b5b45ac594dc9455c0f19ea0555b62ea9a986d9)
raised the question whether xinfer should replace MLX kernels with its own.

| Step | Passes if |
| --- | --- |
| Release build | The build and `make xinfer-native-check` pass with `target/release` everywhere |
| FX turn | `real_fx.sh` ends with status 0 and an answer, with the timeouts of the daily settings |
| 8K prompt | Same prompt digest and first token as the pinned MLX reference, and all 64 probe logits within the XINF-6 tolerance |
| Speed | No pass or fail. `real_speed.sh` times three arms: `xinfer`, and plain MLX with the unquantized weights in BF16 and in FP32 as xinfer has them |

Speed runs two prompts (about 2K and 8K tokens) with chunks of 64 and 512 tokens and then 32 greedy tokens,
twice per arm, one GPU job at a time. Stop when memory pressure is above 1.

**What the speeds decide.**

- xinfer below 90% of FP32 MLX on decode: the loss is in the XSH graph and its calls. Work there first.
- Blood reports 25.43 tokens a second without speculation on 12.44 GB of weights, about 316 GB read a second.
  If BF16 MLX reads at least as much, Blood's kernels are no reason to leave MLX.
- Only if xinfer is at 90% or more and MLX reads less than Blood is a study of Metal kernels worth proposing.

**Limits known now.** Other sessions use the CPU of this host, so times are not clean. Blood's number is its
author's, on a Mac with 128 GB and other weights.

Nothing above this line changes after the first measurement.
