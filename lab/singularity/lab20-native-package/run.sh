#!/bin/bash
set -eu
umask 077
D=$(CDPATH= cd -- "${LAB20_WORK:?set empty isolated work directory}" && pwd)
SRC=$D/source
EVID=$D/evidence
HOME_DIR=$D/home
B=${LAB20_BASELINE:?set exact baseline native-lex path}
M=${LAB20_MIR:?set exact MIR native-lex path}
X=${LAB20_XSH:?set exact Crabc4201 interpreter path}
ARCH=${LAB20_XTS_ARCHIVE:?set exact XTS archive path}
SCANNER=$SRC/src/scanner/scanner.xsh
FILES='image sources compiled.rs'
mkdir "$SRC" "$EVID" "$HOME_DIR" "$D/direct" "$D/publication" "$D/anchor"
check_tools() {
  printf '%s\n' 'abb8fc999fa2ef93d94d3d65fc6d37fb1902aa3eefa85cff05addcc4eb607218  '"$B" 'd51b566032d61a0c485095e72dfa23efaeec753799040bd922e12cc7339ad9fc  '"$M" '67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d  '"$X" 'bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0  '"$ARCH" | sha256sum -c
}
check_tools > "$EVID/tool-hashes.before"
tar xzf "$ARCH" --strip-components=1 -C "$SRC"
printf '%s\n' 'fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca  '"$SCANNER" | sha256sum -c > "$EVID/scanner-hash.before"
cp "$SCANNER" "$D/scanner.original"
cd "$SRC"

env_run() { env -i PATH=/usr/bin:/bin HOME="$HOME_DIR" LC_ALL=C XSH_MODULE_PATH="$SRC" XSH_PREPARED_CACHE=off "$@"; }
manifest() { (cd "$1"; for f in $FILES; do test -f "$f" && test ! -L "$f"; done; sha256sum $FILES); }
stats() { (cd "$1"; for f in $FILES; do stat -c '%n|%i|%s|%y' "$f"; done); }
pack() {
  label=$1; emitter=$2; dest=$3
  echo "package $label" >&2
  { TIMEFORMAT="wall_s=%R cpu_user_s=%U cpu_system_s=%S"; time timeout 30s env -i PATH=/usr/bin:/bin HOME="$HOME_DIR" LC_ALL=C XSH_MODULE_PATH="$SRC" XSH_PREPARED_CACHE=off nice -n 10 "$emitter" package src/xts.xsh "$dest" > "$EVID/$label.stdout" 2> "$EVID/$label.stderr"; } 2> "$EVID/$label.time"
  manifest "$dest" > "$EVID/$label.sha256"
  stats "$dest" > "$EVID/$label.stat"
  { printf 'emitter='; sha256sum "$emitter" | cut -d ' ' -f 1; printf 'scanner='; sha256sum "$SCANNER" | cut -d ' ' -f 1; printf 'cwd=%s\nentry=src/xts.xsh\nprepared_cache=off\nLC_ALL=C\n' "$SRC"; cat "$EVID/$label.sha256"; } > "$EVID/$label.identity"
}
restore() { cp "$D/scanner.original" "$SCANNER"; cmp "$D/scanner.original" "$SCANNER"; }
check_pristine() { cmp "$EVID/D1.sha256" "$EVID/$1.sha256"; cmp "$EVID/D1.stdout" "$EVID/$1.stdout"; cmp "$EVID/D1.stderr" "$EVID/$1.stderr"; }
verify_stage() { (cd "$1"; for f in $FILES; do test -f "$f" && test ! -L "$f" || exit 1; done; sha256sum -c "$2") >/dev/null; }
publish() {
  label=$1; stage=$2; expected=$3
  verify_stage "$stage" "$expected" || { echo "$label refused bad stage" >&2; return 9; }
  stats "$D/publication" > "$EVID/$label.pub-before.stat"
  manifest "$D/publication" > "$EVID/$label.pub-before.sha256"
  for f in $FILES; do
    test -f "$D/publication/$f" && test ! -L "$D/publication/$f"
    if cmp -s "$stage/$f" "$D/publication/$f"; then printf '%s retained\n' "$f"; else
      t=$(mktemp "$D/publication/.stage.XXXXXX"); cp "$stage/$f" "$t"; cmp "$stage/$f" "$t"; mv -f "$t" "$D/publication/$f"; printf '%s replaced\n' "$f";
    fi
  done > "$EVID/$label.pub-actions"
  manifest "$D/publication" > "$EVID/$label.pub-after.sha256"
  stats "$D/publication" > "$EVID/$label.pub-after.stat"
  cmp "$expected" "$EVID/$label.pub-after.sha256"
  for f in $FILES; do
    cmp "$stage/$f" "$D/publication/$f"
    if grep -Fx "$f retained" "$EVID/$label.pub-actions" >/dev/null; then
      grep -F "$f|" "$EVID/$label.pub-before.stat" > "$D/stats.before"
      grep -F "$f|" "$EVID/$label.pub-after.stat" > "$D/stats.after"
      cmp "$D/stats.before" "$D/stats.after"
    fi
  done
}
fixture() {
  label=$1; expected=$2; extra=${3:-no}
  cat > "$D/oracle.xsh" <<'XSH'
use src.scanner.scanner
print $scanner.identifier_part("9", false)
print $scanner.identifier_part("8", false)
print $scanner.identifier_part("9", true)
print $scanner.identifier_part("$", true)
XSH
  if [ "$extra" = yes ]; then printf '%s\n' 'print $scanner.identifier_part("9", false, allow_digit: false)' >> "$D/oracle.xsh"; fi
  timeout 10s env -i PATH=/usr/bin:/bin HOME="$HOME_DIR" LC_ALL=C XSH_MODULE_PATH="$SRC" XSH_PREPARED_CACHE=off nice -n 10 "$X" "$D/oracle.xsh" > "$EVID/$label.oracle.stdout" 2> "$EVID/$label.oracle.stderr"
  test ! -s "$EVID/$label.oracle.stderr"
  printf '%b\n' "$expected" > "$EVID/$label.oracle.expected"
  cmp "$EVID/$label.oracle.expected" "$EVID/$label.oracle.stdout"
}
mutate_stage() {
  label=$1; mkdir "$D/$label"
  pack "$label" "$M" "$D/$label"
  publish "$label" "$D/$label" "$EVID/$label.sha256"
}

pack anchor "$B" "$D/anchor"
pack D1 "$M" "$D/direct"
for f in image sources; do cmp "$D/anchor/$f" "$D/direct/$f"; done
cmp "$EVID/anchor.stdout" "$EVID/D1.stdout"; cmp "$EVID/anchor.stderr" "$EVID/D1.stderr"
fixture D1 'true\ntrue\nfalse\ntrue'
sleep .04
pack D2 "$M" "$D/direct"
check_pristine D2
for f in $FILES; do cp "$D/direct/$f" "$D/publication/$f"; done
mkdir "$D/S1"
pack S1 "$M" "$D/S1"
check_pristine S1
publish S1 "$D/S1" "$EVID/S1.sha256"
for f in $FILES; do grep -Fx "$f retained" "$EVID/S1.pub-actions" >/dev/null; done

# Comment-only span shift.
test "$(grep -Fxc 'export pure identifier_part(c: Str, initial: Bool) -> Bool {' "$SCANNER")" -eq 1
sed '/^export pure identifier_part(c: Str, initial: Bool) -> Bool {$/i\# LAB20 comment-only span shift' "$D/scanner.original" > "$SCANNER"
mutate_stage comment
fixture comment 'true\ntrue\nfalse\ntrue'
restore; mutate_stage restore1; check_pristine restore1

# Actual admitted function body change, same text length.
test "$(grep -Fc 'return true when !initial and n >= 48 and n <= 57' "$SCANNER")" -eq 1
sed 's/return true when !initial and n >= 48 and n <= 57/return true when !initial and n >= 48 and n <= 56/' "$D/scanner.original" > "$SCANNER"
mutate_stage body
fixture body 'false\ntrue\nfalse\ntrue'
restore; mutate_stage restore2; check_pristine restore2

# Actual signature/default and dependency edit, current consumers omit default.
sed -e 's/export pure identifier_part(c: Str, initial: Bool) -> Bool {/export pure identifier_part(c: Str, initial: Bool, allow_digit: Bool = true) -> Bool {/' -e 's/return true when !initial and n >= 48 and n <= 57/return true when !initial and allow_digit and n >= 48 and n <= 57/' "$D/scanner.original" > "$SCANNER"
mutate_stage interface
fixture interface 'true\ntrue\nfalse\ntrue\nfalse' yes
restore; mutate_stage final; check_pristine final
fixture final 'true\ntrue\nfalse\ntrue'

mkdir "$D/tamper"; for f in $FILES; do cp "$D/final/$f" "$D/tamper/$f"; done
stats "$D/publication" > "$EVID/tamper.before.stat"; manifest "$D/publication" > "$EVID/tamper.before.sha256"
printf '\n' >> "$D/tamper/compiled.rs"
if publish tamper "$D/tamper" "$EVID/final.sha256"; then echo 'unexpected tamper admission' >&2; exit 1; else rc=$?; test "$rc" = 9; fi
stats "$D/publication" > "$EVID/tamper.after.stat"; manifest "$D/publication" > "$EVID/tamper.after.sha256"
cmp "$EVID/tamper.before.stat" "$EVID/tamper.after.stat"; cmp "$EVID/tamper.before.sha256" "$EVID/tamper.after.sha256"
printf '%s\n' 'tampered stage refused before any publication change' > "$EVID/tamper.result"
check_tools > "$EVID/tool-hashes.after"
cmp "$EVID/tool-hashes.before" "$EVID/tool-hashes.after"
printf '%s\n' 'fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca  '"$SCANNER" | sha256sum -c > "$EVID/scanner-hash.after"
echo 'LAB20 preregistered package pilot completed'
