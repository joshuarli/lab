#!/bin/sh
set -eu
WT=/Users/josh/repos/lab/.work/wt/xinfer-7
cd "$WT"
rm -rf .work/tmp/decprof
mkdir -p .work/tmp/decprof
for f in server.xsh tokenizer.xsh glimmer_unicode.xsh glimmer.xsh generation.xsh glimmer_template.xsh wire_json.xsh; do
  cp xinfer/$f .work/tmp/decprof/
done
cp xinfer/policy/admission.xsh xinfer/policy/memory.xsh xinfer/policy/blocks.xsh .work/tmp/decprof/
cp .work/tmp/x6/hf/config.json .work/tmp/decprof/
cp .work/tmp/instrument.py .work/tmp/decprof/instrument.py
cp .work/tmp/decprof.xsh .work/tmp/decprof/decprof.xsh
/usr/bin/python3 .work/tmp/decprof/instrument.py
echo DECPROF_PREP_DONE
