# xld substrate performance reproduction (`LAB-9`)

Read-only measurements of the XLD runtime-fixture link in XSH, its phase and
allocation breakdown, reduced XSH reproductions with equivalent Rust kernels,
and the x86_64 fixture parameterization proposal for xld.

Everything here leaves the xld checkout untouched. The instrumented xld copy
and the staged closures live under `.work/tmp/` and are disposable; these
scripts and the recorded raw outputs are the durable parts.

## Pins

| Item | Pin |
| --- | --- |
| xld measured tree | `c6a59fe9fc57c0fefafcb3fb84653f55d077afa4` (also reported-commit `bd1980b`) |
| xld fixture inputs (aarch64) | `dev/runtime-fixture/inputs.tsv`, 1,309 objects, 36,718,024 B, SHA-256 `3fe693c4f32e23a331c904ed9937b65f331a015f9d5d9b6b608314ac5cdb84dc` |
| xld fixture inputs (x86_64) | `fixture/inputs.x86_64.tsv`, 1,218 objects, 35,143,112 B, SHA-256 `2ce04e6b71145ac1745664e9c0cfce675d9bbc66e255690dcc9f0270ab6fc0a7` |
| XSH closure source | `laputa-systems/xsh` `8f648bcc3551b26326f8e20861a6cd7dae66917b` |
| Runtime pair in `xld-lab` | `xsh` be6de066 (SHA-256 `693c4a...`), `xsht` be6de066 (SHA-256 `a5e320...`), mold `8293c8b` (`39481987...` arm64, `dd5356f8...` amd64) |
| Rust toolchain for kernels | pinned `nightly-2026-11-09` from `oci.17166969.xyz/xsh/test@sha256:b95d844cc...` |
| Lab image | `xld-lab:89a7affcdcd18ad6` (Alpine 3.25, no network) |

Hosts: **sentry** (Apple M5 Max, 18 cores, 48 GiB, macOS 27.3.0, Docker Desktop
linux/arm64; shared with other work, host load varied 5-87 during runs) and
**threadripper** (AMD Ryzen 9 9950X 16-Core, 32 threads, 60 GiB, Linux 7.3.9
x86_64; load 1.9-8.5). All links ran natively inside the lab image; no qemu.

## Layout

| Path | Purpose |
| --- | --- |
| `floor.xsh`, `empty.xsh` | `time.measure` wrapper (wall/user/sys, `max_rss_bytes`) and the empty baseline script |
| `link_args.sh` | prints the fixture link argv (mold/xld get the same list) for a manifest, object dir, sysroot and arch |
| `fixture/` | parameterized `dev/runtime-fixture` proposal (`prepare.sh`, `compile_entry.sh`, `extract.sh`, `run.sh`, `run.xsh`, `compare.xsh`) plus `inputs.x86_64.tsv` and `xld-x86_64-fixture.patch` for xld |
| `probes/instrument.py` | produces a disposable copy of the pinned xld source with phase marks on stderr (`PHASE name monotonic_ns cpu_ticks VmRSS_kB VmHWM_kB`) |
| `probes/batch-*.sh` | the recorded runs, each run inside `xld-lab` |
| `repro/gen_data.py` | writes the synthetic tables shaped like the aarch64 closure (78,053 symbols, 311,448 relocations, 5,716 loaded sections totalling 6,827,608 B, 241,766 loaded relocations) |
| `repro/parse_kernel.xsh`, `repro/emit_kernel.xsh` | XSH kernels: ELF symbol/relocation table parsing and loaded-section relocation emission |
| `repro/copy_probe.xsh`, `copy_probe2.xsh`, `copy_rules.xsh`, `parts_probe.xsh`, `read_inputs.xsh` | isolated copy/aggregate probes |
| `repro/modcopy/` | reduced copies of xld `is_dead`/`section_address`/`address_of`/`definition` across modules, with a simple and an xld-like call context |
| `native-boundary/` | interpreter-to-native boundary sweep: one compiled leaf (`locate`) called 1..1,000,000 times from an interpreted loop, interpreted vs `native-program`, `XSH_NATIVE_BOUNDARY_STATS=1` counter |
| `repro/reference.rs` | Rust reference kernels and counting allocator for the same shapes |
| `summarize.py` | derives `results/{phases,profile-top,kernels,copy}.tsv` from `results/raw-*` |
| `results/raw-aarch64/`, `results/raw-x86/` | recorded raw outputs (phase marks, `xsht runtime-stats` JSON, kernel output, probe JSON) |

## Reproduce

All container commands use `--network none --pids-limit 4096 --memory 16g
--security-opt no-new-privileges`. Stage the pinned xld source and objects
once:

Run from the lab repository root (`REPO`) that contains `xld-perf/`; scratch and
staged trees live under `.work/tmp/xld-perf` and are disposable.

```sh
cd "$REPO"
export PATH="$HOME/.local/bin:$PATH"
XLD=~/repos/laputa-systems/xld
mkdir -p .work/tmp/xld-perf/xld-src/.work/tmp/runtime-fixture
git -C "$XLD" archive c6a59fe | tar -x -C .work/tmp/xld-perf/xld-src
cp -R "$XLD/.work/wt/runtime-fixture/.work/tmp/runtime-fixture/objects" \
      .work/tmp/xld-perf/xld-src/.work/tmp/runtime-fixture/objects
sh .work/tmp/xld-perf/xld-src/dev/runtime-fixture/verify.sh \
   .work/tmp/xld-perf/xld-src/dev/runtime-fixture/inputs.tsv \
   .work/tmp/xld-perf/xld-src/.work/tmp/runtime-fixture/objects
```

If the xld worktree's prepared objects are gone, rebuild them from the pinned
image with `sh dev/runtime-fixture/prepare.sh` in an xld checkout.

Baseline pair (mold and xld on the same closure, semantic and run checks):

```sh
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/.work/tmp/xld-perf/xld-src:/xld" -v "$PWD/xld-perf:/perf" \
  xld-lab:89a7affcdcd18ad6 \
  sh -c 'sh dev/lab/tools.sh check && exec xsh dev/runtime-fixture/run.xsh --'
```

Interpreter floors and allocation totals:

```sh
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/.work/tmp/xld-perf/xld-src:/xld" -v "$PWD/xld-perf:/perf" \
  xld-lab:89a7affcdcd18ad6 sh /perf/probes/batch-b.sh
```

Instrumented phase marks (disposable patched copy; never the pinned tree):

```sh
python3 xld-perf/probes/instrument.py .work/tmp/xld-perf/xld-src .work/tmp/xld-perf/xld-inst-src
mkdir -p .work/tmp/xld-perf/xld-inst-src/.work/tmp/runtime-fixture
cp -R .work/tmp/xld-perf/xld-src/.work/tmp/runtime-fixture/objects \
      .work/tmp/xld-perf/xld-inst-src/.work/tmp/runtime-fixture/objects
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/.work/tmp/xld-perf/xld-inst-src:/xld" -v "$PWD/xld-perf:/perf" \
  xld-lab:89a7affcdcd18ad6 \
  sh -c 'sh /perf/link_args.sh /xld/dev/runtime-fixture/inputs.tsv \
     /xld/.work/tmp/runtime-fixture/objects /opt/sysroot/aarch64 aarch64 /tmp/out \
     > /tmp/args.txt; set --; while IFS= read -r l; do set -- "$@" "$l"; done < /tmp/args.txt;
     /opt/xsh/xsh /perf/floor.xsh -- xld-inst /opt/xsh/xsh xsh /xld/src/main.xsh -- "$@"'
```

`batch-d.sh` runs the same for container-local objects (to remove Docker
Desktop bind-mount I/O noise), plus the raw-read and append probes.

Reduced kernels and Rust reference on aarch64:

```sh
python3 xld-perf/repro/gen_data.py .work/tmp/xld-perf/data
docker run --rm --platform linux/arm64 --entrypoint sh \
  -v "$PWD/xld-perf/repro:/src:ro" -v "$PWD/.work/tmp/xld-perf/rustbin:/bin-out" \
  oci.17166969.xyz/xsh/test@sha256:b95d844cc19c1534c80a0ee1908537fca29b9f972cf1dce8d36491669491d80f \
  -c 'tc=$(ls -d /root/.rustup/toolchains/nightly-2026-11-09-* | head -1);
      "$tc/bin/rustc" --edition=2021 --crate-name xld_reference \
        --target aarch64-unknown-linux-musl -C opt-level=3 -C target-feature=+crt-static \
        -C linker=clang -C link-arg=-static -C debuginfo=0 /src/reference.rs -o /bin-out/reference'
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/xld-perf:/perf" -v "$PWD/.work/tmp/xld-perf/data:/data:ro" \
  -v "$PWD/.work/tmp/xld-perf/rustbin:/rustbin:ro" \
  xld-lab:89a7affcdcd18ad6 sh /perf/probes/batch-g.sh
```

x86_64 closure and paired runs on threadripper:

```sh
# staged copy of the xld source with the fixture/ files installed at dev/runtime-fixture
XSH_REPO=~/repos/laputa-systems/xsh TARGET=x86_64 sh dev/runtime-fixture/prepare.sh --update  # in a staged xld tree with fixture/ installed
# inside a threadripper xsh-test image (rustc) for reference.rs, then xld-lab amd64 for:
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/.work/tmp/xld-perf/xld-src-x86:/xld" -v "$PWD/.work/tmp/xld-perf/perf:/perf" \
  xld-lab:89a7affcdcd18ad6 sh /perf/probes/batch-x86-fixture.sh
docker run --rm --network none --pids-limit 4096 --memory 16g \
  --security-opt no-new-privileges \
  -v "$PWD/.work/tmp/xld-perf/xld-inst-src-x86:/xld" -v "$PWD/.work/tmp/xld-perf/perf:/perf" \
  xld-lab:89a7affcdcd18ad6 sh /perf/probes/batch-x86-inst.sh
```

Threadripper scratch lives under the lab checkout's `.work/tmp/xld-perf`; the
home directory keeps no staging trees (the earlier `/home/josh/xld-perf` tree
moved there on 2026-12-29).

The x86_64 closure uses the pinned image's x86_64 std and target
`x86_64-unknown-linux-musl`; `-C target-feature=+aes,+sha,+crt-static` because
`sha2` is not an x86 feature. CRT objects are taken from the target's
`self-contained/` directory. The resulting manifest is
`fixture/inputs.x86_64.tsv`. The parameterized `run.xsh -- x86_64` pairs mold
and xld, runs `compare.xsh -- mold xld x86_64`, and runs both outputs natively.

## Notes

- The Docker Desktop bind mount on macOS reads 36.7 MB of objects ~9 s wall
  (host `user`/`system` only 0.23 s) versus 55 ms from a container-local copy;
  the `load` phase wall time is a virtiofs artifact, not XSH. CPU and RSS are
  unaffected. All other phase numbers use `local` objects.
- Host load during the arm64 runs was 5-87 (shared machine), so arm64 wall/CPU
  samples have wide spread. Threadripper runs were quiet (1.9-8.5) and are the
  cleaner timing reference.
- `xsht runtime-stats` adds allocation tracking but keeps output byte-exact;
  output SHA-256 is checked for both the plain and instrumented runs.
- xld prints its own CPU time through `process status usage`; mold's reported
  user/system is near 0 on this workload because it is multithreaded and its
  children are not counted. Compare wall time and `max_rss_bytes`, and treat
  mold CPU accounting as unusable (as the fixture doc already says).
