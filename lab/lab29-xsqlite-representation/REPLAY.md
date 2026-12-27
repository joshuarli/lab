# Exact LAB29 reference replay / native engine observation

Use the registered immutable XSQLite source 53fc58e261b5eb5739cd6c0b557250f4e0ff9756, required released xsh+xsht aefac4c66738423eabc7269fb7cf824be13aa592 (tools.toml exact x86_64 Linux static PIE binaries), and exact SQLite3.54.1 reference adapter source+existing archive as recorded in prereg. No C6 benchmark/tuning, no source edits or production DB. All SQLite data are original public replay synthetic scratch values; no private workload.

The result was obtained in a private archive snapshot (not a live checkout). `SRC` must point to that exact source snapshot, `BIN` exact pinned two executables, `D` this evidence directory, `W` fresh private working directory. Verify all hashes before running. Fresh workdir per engine process; never reuse generated DB. Actual evidence command `run-private.sh` starts a dedicated process group, caps120s and checks memory floor1.5GiB; actual guard never fired. On a different host use existing authorized resource guard/agent-admit; verify local process-group kill behavior before running. Do not run concurrent compiler or timing jobs.

## Oracle identity + official strict replay

The exact reference adapter was linked using existing shared authorized SQLite 3.54.1 static library (GNU reference-only) instead of rebuilding SQLite: verify crate SHA b06e69070b7e12262b0cd90832f0a7396f142a2b330181255562decf9f0c6215, extracted sqlite3.h SHA d6c84557261893439b341d2e6c35187ae3ea24fbfd843ad94616f72d89242b8c, prebuilt libsqlite3.a SHAba59b5cc01bc92df24cf165acb729ab9a3f20b1b0af324d1f1551b5d14ad5182, exact `SRC/dev/oracle/adapter.c` SHAadf4d7f9defe89a4ab4ed59e5fdb74da0cf0d2d7a62fb16f9a52f3df47fac3c4. If absent, do not substitute unverified system SQLite. Approved link only:

```sh
mkdir -p "$SRC/.work/oracle"
cc -O2 -Wall -Wextra -Werror -I "$HEADER_DIR" "$SRC/dev/oracle/adapter.c" "$SQLITE_STATIC_A" -lm -ldl -lpthread -o "$SRC/.work/oracle/adapter"
"$BIN/xsh" "$D/oracle-identity.xsh" > "$W/xsh.identity"
"$SRC/.work/oracle/adapter" < "$D/oracle/identity.in" > "$W/adapter.identity"
cmp "$D/oracle/xsh.identity" "$W/xsh.identity"
cmp "$D/oracle/adapter.identity" "$W/adapter.identity"
```

Actual oracle version and source ID verification and compile_options match except repository-allowed compiler identity. Different compiler identity permitted only per existing repository comparator; any other option/version/source mismatch is a blocker. Run official unmodified private exactly-one-file strict replay, same SQL checksum, durable file semantics and final reopen table validation:

```sh
mkdir -p "$W/replay"
cp "$D/tinysentry.sql" "$W/replay/"
cd "$SRC"
timeout 120s env -u XSH_INTERNAL_TEST_FORCE_FRAMES XSH_MODULE_PATH="$SRC" XSH_PREPARED_CACHE=off "$BIN/xsh" dev/replay/run.xsh --strict "$W/replay" >"$W/strict.stdout" 2>"$W/strict.stderr"
cmp "$D/strict-aef/stdout" "$W/strict.stdout"
cmp "$D/strict-aef/stderr" "$W/strict.stderr"
```

## Actual engine process

Existing `protocol.xsh` copied exact source splitter functions and invokes real pinned clock helper; actual direct request file is preserved. It must regenerate identical bytes, then each process receives same protocol in a private directory. Prove direct raw exact oracle and default/forced parity before stats.

```sh
env XSH_MODULE_PATH="$SRC" XSH_PREPARED_CACHE=off "$BIN/xsh" "$D/protocol.xsh" -- "$SRC/dev/inventory/replay/tinysentry.sql" >"$W/protocol.tsv" 2>"$W/protocol.stderr"
cmp "$D/protocol.tsv" "$W/protocol.tsv"
env -u XSH_INTERNAL_TEST_FORCE_FRAMES sh "$D/run-private.sh" "$W/ref" "$W/protocol.tsv" "$SRC" "$SRC/.work/oracle/adapter"
env -u XSH_INTERNAL_TEST_FORCE_FRAMES sh "$D/run-private.sh" "$W/normal" "$W/protocol.tsv" "$SRC" "$BIN/xsh" "$SRC/src/cli/main.xsh"
env XSH_INTERNAL_TEST_FORCE_FRAMES=1 sh "$D/run-private.sh" "$W/forced" "$W/protocol.tsv" "$SRC" "$BIN/xsh" "$SRC/src/cli/main.xsh"
cmp "$W/ref/stdout" "$W/normal/stdout"
cmp "$W/normal/stdout" "$W/forced/stdout"
cmp "$D/direct-normal/stdout" "$W/normal/stdout"
test ! -s "$W/ref/stderr" && test ! -s "$W/normal/stderr" && test ! -s "$W/forced/stderr"
for n in a1 a2; do
    env -u XSH_INTERNAL_TEST_FORCE_FRAMES sh "$D/run-private.sh" "$W/stats-$n" "$W/protocol.tsv" "$SRC" "$BIN/xsht" runtime-stats --json "$W/stats-$n/stats.json" "$SRC/src/cli/main.xsh"
    cmp "$W/normal/stdout" "$W/stats-$n/stdout"
    test ! -s "$W/stats-$n/stderr"
done
env -u XSH_INTERNAL_TEST_FORCE_FRAMES sh "$D/run-private.sh" "$W/profile" "$W/protocol.tsv" "$SRC" "$BIN/xsht" profile --quiet --json "$W/profile/profile.json" "$SRC/src/cli/main.xsh"
cmp "$W/normal/stdout" "$W/profile/stdout"
test ! -s "$W/profile/stderr"
```

Actual prior two runtime-stats requested allocation metrics recorded. Do not expect exact timing/hash stability across independent runs. Actual prior profile was censored (complete=false, dropped=489393, omitted=489393); raw bytes gzip-preserved; **no callsite allocation claim or rerun**. A future authorized alternative observation needs prospective amendment. Compare warm vs cold or stage allocation attribution only as separate generic XSH study; no XSQLite tuning/benchmark.
