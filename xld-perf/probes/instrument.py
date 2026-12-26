#!/usr/bin/env python3
"""Writes an instrumented copy of the pinned xld source with cumulative phase marks.

Usage: python3 instrument.py SRC DST

The copy prints one PHASE line on stderr at each pipeline boundary:
    PHASE <name> <monotonic_ns> <cpu_ticks> <VmRSS_kB> <VmHWM_kB>
cpu_ticks is utime+stime from /proc/self/stat (clock ticks; 100 per second on Linux).
VmHWM is the process peak RSS so far, so the growth between consecutive marks is
the peak RSS contributed by that phase. The copy is disposable and never a
production change; the pinned xld checkout is not touched.
"""
import pathlib
import sys

MARKS = '''
# --- instrumentation mark (disposable profiling copy; not production) ---
proc mark(name: Str) -> Unit {
  var rss_kb = 0
  var hwm_kb = 0
  match fp"/proc/self/status".read_text() {
    Ok(text) => {
      for line in text.lines() {
        let words = line.words().collect()
        if words.len() >= 2 {
          if words[0] == "VmRSS:" { rss_kb = words[1] as Int }
          if words[0] == "VmHWM:" { hwm_kb = words[1] as Int }
        }
      }
    }
    Err(_) => ()
  }
  var cpu_ticks = -1
  match fp"/proc/self/stat".read_text() {
    Ok(stat) => {
      let close = stat.find(")") ?? -1
      if close > 0 and close + 2 < stat.byte_len() {
        let parts = stat.byte_slice(close + 2).split(" ")
        if parts.len() > 12 {
          cpu_ticks = (parts[11] as Int) + (parts[12] as Int)
        }
      }
    }
    Err(_) => ()
  }
  let now = time.monotonic() ?? 0
  eprint f"PHASE\\t{name}\\t{now}\\t{cpu_ticks}\\t{rss_kb}\\t{hwm_kb}"
  ()
}
'''

REPLACEMENTS = [
    (
        "proc build_report(wanted: request.Request) -> Result[Built, failure.LinkError] {\n  refuse_unimplemented(wanted)?\n",
        "proc build_report(wanted: request.Request) -> Result[Built, failure.LinkError] {\n  refuse_unimplemented(wanted)?\n  mark(\"enter\")\n",
    ),
    (
        "  let loaded = inputs.load_all(wanted)?\n  let version_sources = version_files.read(wanted, loaded.versions)?\n  let sources = loaded.sources\n",
        "  let loaded = inputs.load_all(wanted)?\n  let version_sources = version_files.read(wanted, loaded.versions)?\n  let sources = loaded.sources\n  mark(\"load\")\n",
    ),
    (
        "  let selected = selection.select_with_roots(sources, referenced, defined_names, effective.limits, wrap: effective.wrap, globs: effective.undefined_globs)?\n  var objects = [version_names.normalize(unit) for unit in selected.objects]\n  if objects.is_empty() { return Err(failure.LinkError.Usage(message: \"no input files: no archive member is needed\")) }\n  let machine = machine_for(effective, objects)?\n",
        "  let selected = selection.select_with_roots(sources, referenced, defined_names, effective.limits, wrap: effective.wrap, globs: effective.undefined_globs)?\n  var objects = [version_names.normalize(unit) for unit in selected.objects]\n  if objects.is_empty() { return Err(failure.LinkError.Usage(message: \"no input files: no archive member is needed\")) }\n  let machine = machine_for(effective, objects)?\n  mark(\"select\")\n",
    ),
    (
        "  let multiple = effective.allow_multiple_definition or effective.noinhibit_exec\n",
        "  mark(\"prepass\")\n  let multiple = effective.allow_multiple_definition or effective.noinhibit_exec\n",
    ),
    (
        "    objects = collected.objects\n    removed = collected.removed\n  }\n",
        "    objects = collected.objects\n    removed = collected.removed\n  }\n  mark(\"gc\")\n",
    ),
    (
        "    objects = folded.objects\n    groups = folded.groups\n  }\n",
        "    objects = folded.objects\n    groups = folded.groups\n  }\n  mark(\"icf\")\n",
    ),
    (
        "  if !errors.is_empty() { return Err(failure.LinkError.Report(lines: errors)) }\n  let defined = symbols.resolve(objects, allow_multiple: multiple, imports: imports)?\n",
        "  mark(\"merge\")\n  if !errors.is_empty() { return Err(failure.LinkError.Report(lines: errors)) }\n  let defined = symbols.resolve(objects, allow_multiple: multiple, imports: imports)?\n",
    ),
    (
        "  let dynamic_slots = got.slots(objects, machine, dynamic_output)\n",
        "  mark(\"resolve\")\n  let dynamic_slots = got.slots(objects, machine, dynamic_output)\n",
    ),
    (
        "  let linker_object = assemble.linker_object(objects, defined.sites, machine, merged.part, framed.part, properties.part, effective, loaded.libraries, dynamic_slots, applied, provided)?\n",
        "  let linker_object = assemble.linker_object(objects, defined.sites, machine, merged.part, framed.part, properties.part, effective, loaded.libraries, dynamic_slots, applied, provided)?\n  mark(\"dynamic\")\n",
    ),
    (
        "  let missing = unresolved.policy(effective)\n",
        "  mark(\"resolve2\")\n  let missing = unresolved.policy(effective)\n",
    ),
    (
        "  let layout = arrange.arrange(resolution, machine, effective.limits, effective.output_kind, bind_now, shaping, effective.section_start)?\n",
        "  let layout = arrange.arrange(resolution, machine, effective.limits, effective.output_kind, bind_now, shaping, effective.section_start)?\n  mark(\"layout\")\n",
    ),
    (
        "  let built = image.image(resolution, layout, machine, entry, effective.strip == request.StripAll, pie, compression: effective.compress_debug_sections, rules: rules, gdb_index: gdb_index_bytes, emit_relocs: effective.emit_relocs, binary: effective.oformat_binary)?\n  let stamped = digest.stamp(effective.build_id, resolution, layout, built, random)?\n",
        "  let built = image.image(resolution, layout, machine, entry, effective.strip == request.StripAll, pie, compression: effective.compress_debug_sections, rules: rules, gdb_index: gdb_index_bytes, emit_relocs: effective.emit_relocs, binary: effective.oformat_binary)?\n  mark(\"emit\")\n  let stamped = digest.stamp(effective.build_id, resolution, layout, built, random)?\n  mark(\"stamp\")\n",
    ),
    (
        "  if let target = wanted.dependency_file {\n    report.publish_text(target, built.dependency_file_lines.join(\"\\n\"))?\n  }\n  if wanted.map != null {\n    let target = wanted.map\n    report.publish_text(target, built.map_lines.join(\"\\n\"))?\n  }\n}",
        "  if let target = wanted.dependency_file {\n    report.publish_text(target, built.dependency_file_lines.join(\"\\n\"))?\n  }\n  if wanted.map != null {\n    let target = wanted.map\n    report.publish_text(target, built.map_lines.join(\"\\n\"))?\n  }\n  mark(\"publish\")\n  Ok(())\n}",
    ),
]


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: instrument.py SRC DST", file=sys.stderr)
        return 2
    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(sys.argv[2])
    link = src / "src" / "link.xsh"
    text = link.read_text()
    if "mark(\"enter\")" in text:
        print("instrument: source already instrumented", file=sys.stderr)
        return 1
    for old, new in REPLACEMENTS:
        if text.count(old) != 1:
            print(f"instrument: expected one match, found {text.count(old)}: {old[:70]!r}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    # Place the mark helper above build_report.
    anchor = "proc read_retained(path: Str)"
    if text.count(anchor) != 1:
        print("instrument: read_retained anchor not found", file=sys.stderr)
        return 1
    text = text.replace(anchor, MARKS.lstrip("\n") + "\n" + anchor)
    # Copy the source and write the patched link module.
    import shutil

    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    (dst / "src" / "link.xsh").write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
