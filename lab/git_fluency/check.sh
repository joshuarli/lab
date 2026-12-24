#!/bin/sh
set -eu

VCB=/vcbench

base_env() {
  export HOME="$1"
  export TZ=UTC
  export LC_ALL=C
  export GIT_CONFIG_NOSYSTEM=1
  export GIT_CONFIG_GLOBAL=/dev/null
  export GIT_EDITOR=false
  export GIT_SEQUENCE_EDITOR=false
  export GIT_MERGE_AUTOEDIT=no
  export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
}

accept_file() {
  grep -q '"passed": true' "$1" || { echo "expected pass: $1"; cat "$1"; exit 1; }
}

reject_file() {
  grep -q '"passed": false' "$1" || { echo "expected structured rejection: $1"; cat "$1"; exit 1; }
}

pilot_verify() {
  ( cd "$2" && bash "$VCB/tasks/$1/tests/verify.sh" "$2" )
}

pilot_solve() {
  ( cd "$2" && BENCH_ROOT="$VCB" bash "$VCB/tasks/$1/solution/solve-git.sh" )
}

fixture() {
  node "$VCB/scripts/$1" --out "$2" --force true
}

scenario_prepare() {
  id=$1 repo=$2 meta=$3
  case "$id" in
    pilot-7-scoped-review|pilot-8-cold-checkpoint)
      VCB_METADATA="$meta" VCB_ARM=git bash "$VCB/tasks/$id/environment/setup.sh" "$repo" ;;
    pilot-9-cleanup-noise|pilot-10-recover-amend)
      bash "$VCB/tasks/$id/environment/setup.sh" --repo "$repo" --metadata "$meta" --arm git ;;
    *)
      node "$VCB/scripts/run-scenario.mjs" prepare --task "$id" --repo "$repo" --metadata "$meta" --arm git ;;
  esac
}

scenario_solve() {
  id=$1 repo=$2 meta=$3 response=${4:-}
  case "$id" in
    pilot-7-scoped-review)
      VCB_METADATA="$meta" VCB_RESPONSE="$response" bash "$VCB/tasks/$id/solution/solve-git.sh" "$repo" ;;
    pilot-8-cold-checkpoint)
      VCB_METADATA="$meta" bash "$VCB/tasks/$id/solution/solve-git.sh" "$repo" ;;
    pilot-9-cleanup-noise|pilot-10-recover-amend)
      bash "$VCB/tasks/$id/solution/solve-git.sh" --repo "$repo" --metadata "$meta" --arm git ;;
    *)
      bash "$VCB/tasks/$id/solution/solve-git.sh" "$repo" "$meta" ;;
  esac
}

scenario_verify() {
  id=$1 repo=$2 meta=$3 response=${4:-}
  case "$id" in
    pilot-7-scoped-review)
      VCB_METADATA="$meta" VCB_RESPONSE="$response" VCB_ARM=git bash "$VCB/tasks/$id/tests/verify.sh" "$repo" ;;
    pilot-8-cold-checkpoint)
      VCB_METADATA="$meta" VCB_ARM=git bash "$VCB/tasks/$id/tests/verify.sh" "$repo" ;;
    pilot-9-cleanup-noise|pilot-10-recover-amend)
      bash "$VCB/tasks/$id/tests/verify.sh" --repo "$repo" --metadata "$meta" --arm git ;;
    *)
      bash "$VCB/tasks/$id/tests/verify.sh" "$repo" "$meta" git ;;
  esac
}

task1() {
  id=pilot-1-selective-validation
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot-fixture.mjs" --out "$w/wrong-add-all" --force true >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-add-all" switch -c input-validation >/dev/null
  git -C "$w/wrong-add-all" add .
  git -C "$w/wrong-add-all" commit -q -m "Add input validation"
  if pilot_verify "$id" "$w/wrong-add-all" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-add-all unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task2() {
  id=pilot-2-multi-amend
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot2-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot2-fixture.mjs" --out "$w/wrong-extra-commit" --force true >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-extra-commit" add .
  git -C "$w/wrong-extra-commit" commit -q -m "Apply requested amend changes"
  if pilot_verify "$id" "$w/wrong-extra-commit" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-extra-commit unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task3() {
  id=pilot-3-split-commit
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot3-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot3-fixture.mjs" --out "$w/wrong-extra-commit" --force true >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-extra-commit" commit -q --allow-empty -m "Explain split plan"
  if pilot_verify "$id" "$w/wrong-extra-commit" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-extra-commit unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task4() {
  id=pilot-4-reorder-commits
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot4-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot4-fixture.mjs" --out "$w/wrong-extra-commit" --force true >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-extra-commit" commit -q --allow-empty -m "Explain reorder plan"
  if pilot_verify "$id" "$w/wrong-extra-commit" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-extra-commit unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task5() {
  id=pilot-5-squash-commits
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot5-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot5-fixture.mjs" --out "$w/wrong-extra-old-subject" --force true >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-extra-old-subject" commit -q --allow-empty -m "extract parser helpers"
  if pilot_verify "$id" "$w/wrong-extra-old-subject" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-extra-old-subject unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task6() {
  id=pilot-6-update-dirty-branch
  w=/work/run/$id
  mkdir -p "$w"
  node "$VCB/scripts/create-pilot6-fixture.mjs" --out "$w/solve" --force true >"$w/prepare-solve.log" 2>&1
  pilot_solve "$id" "$w/solve" >"$w/solve.log" 2>&1
  pilot_verify "$id" "$w/solve" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  node "$VCB/scripts/create-pilot6-fixture.mjs" --out "$w/wrong-committed-dirty-readme" --force true >"$w/prepare-wrong.log" 2>&1
  pilot_solve "$id" "$w/wrong-committed-dirty-readme" >"$w/solve-wrong.log" 2>&1
  git -C "$w/wrong-committed-dirty-readme" add README.md
  git -C "$w/wrong-committed-dirty-readme" commit -q --amend --no-edit
  if pilot_verify "$id" "$w/wrong-committed-dirty-readme" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-committed-dirty-readme unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task7() {
  id=pilot-7-scoped-review
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" "$w/solve-response.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" "$w/solve-response.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  scenario_solve "$id" "$w/wrong" "$w/meta/wrong.json" "$w/wrong-response.json" >"$w/solve-wrong.log" 2>&1
  printf '{}\n' >"$w/wrong/report.json"
  if scenario_verify "$id" "$w/wrong" "$w/meta/wrong.json" "$w/wrong-response.json" >"$w/verify-wrong.json" 2>&1; then
    echo "wrong-project-file unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task8() {
  id=pilot-8-cold-checkpoint
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  if scenario_verify "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "untouched cold fixture unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task9() {
  id=pilot-9-cleanup-noise
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong-partial" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  git -C "$w/wrong-partial" restore --source=fix-retry --staged --worktree -- src/catalog.ts
  if scenario_verify "$id" "$w/wrong-partial" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "partial cleanup unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task10() {
  id=pilot-10-recover-amend
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong-staged-draft" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  scenario_solve "$id" "$w/wrong-staged-draft" "$w/meta/wrong.json" >"$w/solve-wrong.log" 2>&1
  git -C "$w/wrong-staged-draft" add notes/private.md
  if scenario_verify "$id" "$w/wrong-staged-draft" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "staged draft unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task11() {
  id=pilot-11-dual-source-sync
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  if scenario_verify "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "untouched sync fixture unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task12() {
  id=pilot-12-integrate-topics
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  if scenario_verify "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "untouched integration fixture unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

task13() {
  id=pilot-13-selective-copy
  w=/work/run/$id
  mkdir -p "$w/meta"
  scenario_prepare "$id" "$w/solve" "$w/meta/solve.json" >"$w/prepare-solve.log" 2>&1
  scenario_solve "$id" "$w/solve" "$w/meta/solve.json" >"$w/solve.log" 2>&1
  scenario_verify "$id" "$w/solve" "$w/meta/solve.json" >"$w/verify-solve.json" 2>&1 || { cat "$w/verify-solve.json"; exit 1; }
  accept_file "$w/verify-solve.json"

  scenario_prepare "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/prepare-wrong.log" 2>&1
  if scenario_verify "$id" "$w/wrong" "$w/meta/wrong.json" >"$w/verify-wrong.json" 2>&1; then
    echo "untouched copy fixture unexpectedly accepted"; cat "$w/verify-wrong.json"; exit 1
  fi
  reject_file "$w/verify-wrong.json"
}

run_task() {
  case "$1" in
    pilot-1-selective-validation) task1 ;;
    pilot-2-multi-amend) task2 ;;
    pilot-3-split-commit) task3 ;;
    pilot-4-reorder-commits) task4 ;;
    pilot-5-squash-commits) task5 ;;
    pilot-6-update-dirty-branch) task6 ;;
    pilot-7-scoped-review) task7 ;;
    pilot-8-cold-checkpoint) task8 ;;
    pilot-9-cleanup-noise) task9 ;;
    pilot-10-recover-amend) task10 ;;
    pilot-11-dual-source-sync) task11 ;;
    pilot-12-integrate-topics) task12 ;;
    pilot-13-selective-copy) task13 ;;
    *) echo "unknown task: $1"; exit 1 ;;
  esac
}

inside_task() {
  w=/work/run/$1
  mkdir -p "$w/home"
  base_env "$w/home"
  run_task "$1"
}

inside_main() {
  run=/work/run
  rm -rf "$run"
  mkdir -p "$run/home"
  base_env "$run/home"
  echo "arms: but=skipped (out of scope); jj=skipped (out of scope)"
  status=0
  for entry in \
    "pilot-1-selective-validation wrong-add-all" \
    "pilot-2-multi-amend wrong-extra-commit" \
    "pilot-3-split-commit wrong-extra-commit" \
    "pilot-4-reorder-commits wrong-extra-commit" \
    "pilot-5-squash-commits wrong-extra-old-subject" \
    "pilot-6-update-dirty-branch wrong-committed-dirty-readme" \
    "pilot-7-scoped-review wrong-project-file" \
    "pilot-8-cold-checkpoint untouched-fixture" \
    "pilot-9-cleanup-noise partial-cleanup" \
    "pilot-10-recover-amend staged-draft" \
    "pilot-11-dual-source-sync untouched-fixture" \
    "pilot-12-integrate-topics untouched-fixture" \
    "pilot-13-selective-copy untouched-fixture"
  do
    id=${entry%% *}
    wrong=${entry#* }
    if sh /usr/local/bin/check.sh --inside-task "$id" >"$run/$id.log" 2>&1; then
      printf '%s: ok solve-git accepted; %s rejected; but=skipped; jj=skipped\n' "$id" "$wrong"
    else
      printf '%s: FAIL; but=skipped; jj=skipped (log /work/run/%s.log)\n' "$id" "$id"
      tail -n 20 "$run/$id.log" >&2 || true
      status=1
    fi
  done
  exit "$status"
}

host_main() {
  root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
  here=$root/lab/git_fluency
  vcbench=${VCBENCH_DIR:-$root/.work/tmp/vcbench}
  expected=5f895b7651faf387d93ceb5eaba022569693d9d6
  actual=$(git -C "$vcbench" rev-parse HEAD 2>/dev/null || true)
  if [ "$actual" != "$expected" ]; then
    echo "checkout revision mismatch: expected $expected, got ${actual:-none}" >&2
    exit 1
  fi
  image=${VCBENCH_IMAGE:-lab-git-fluency:local}
  scratch=${VCBENCH_SCRATCH:-$root/.work/tmp/git-fluency-scratch}
  mkdir -p "$scratch"
  if ! docker build --file "$here/Containerfile" --tag "$image" "$here" >"$scratch/build.log" 2>&1; then
    cat "$scratch/build.log" >&2
    exit 1
  fi
  exec docker run --rm --network none \
    --mount "type=bind,source=$vcbench,target=/vcbench,readonly" \
    --mount "type=bind,source=$scratch,target=/work" \
    "$image" sh /usr/local/bin/check.sh --inside
}

case "${1:-}" in
  --inside) inside_main ;;
  --inside-task) inside_task "$2" ;;
  *) host_main ;;
esac
