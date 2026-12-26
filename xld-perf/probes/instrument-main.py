#!/usr/bin/env python3
"""Writes an instrumented copy of an xld source tree with cumulative phase marks
(main-branch layout where build_report was restructured).

Usage: python3 instrument-main.py SRC DST

The copy prints one PHASE line on stderr at each pipeline boundary:
    PHASE <name> <monotonic_ns> <cpu_ticks> <VmRSS_kB> <VmHWM_kB>
cpu_ticks is utime+stime from /proc/self/stat (clock ticks; 100 per second on Linux).
VmHWM is the process peak RSS so far. Disposable profiling copy only.
"""
import pathlib
import shutil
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
        "proc build_report(wanted: request.Request, captured: List[repro.Capture] = []) -> Result[Built, failure.LinkError] {\n  refuse_unimplemented(wanted)?\n",
        "proc build_report(wanted: request.Request, captured: List[repro.Capture] = []) -> Result[Built, failure.LinkError] {\n  refuse_unimplemented(wanted)?\n  mark(\"enter\")\n",
    ),
    (
        "  let version_sources = version_files.read(wanted, loaded.versions)?\n  let sources = loaded.sources\n",
        "  let version_sources = version_files.read(wanted, loaded.versions)?\n  let sources = loaded.sources\n  mark(\"load\")\n",
    ),
    (
        "  var trace_lines: List[Str] = []\n",
        "  mark(\"select\")\n  var trace_lines: List[Str] = []\n",
    ),
    (
        "  let multiple = effective.allow_multiple_definition or effective.noinhibit_exec\n",
        "  mark(\"prepass\")\n  let multiple = effective.allow_multiple_definition or effective.noinhibit_exec\n",
    ),
    (
        "    marked = collected.marked\n  }\n",
        "    marked = collected.marked\n  }\n  mark(\"gc\")\n",
    ),
    (
        "    groups = folded.groups\n  }\n",
        "    groups = folded.groups\n  }\n  mark(\"icf\")\n",
    ),
    (
        "  objects = properties.objects\n",
        "  objects = properties.objects\n  mark(\"merge\")\n",
    ),
    (
        "  let object_sites = symbols.resolve(objects, allow_multiple: multiple, demangle_enabled: effective.demangle)?.sites\n",
        "  let object_sites = symbols.resolve(objects, allow_multiple: multiple, demangle_enabled: effective.demangle)?.sites\n  mark(\"resolve\")\n",
    ),
    (
        "  let linker_object = assemble.linker_object(objects, object_sites, machine, merged.part, framed.part, properties.part, effective, kept_libraries, dynamic_slots, applied, provided, plt_bti, effective.z_pac_plt, marked, import_index)?\n",
        "  let linker_object = assemble.linker_object(objects, object_sites, machine, merged.part, framed.part, properties.part, effective, kept_libraries, dynamic_slots, applied, provided, plt_bti, effective.z_pac_plt, marked, import_index)?\n  mark(\"dynamic\")\n",
    ),
    (
        "  let missing = unresolved.policy(effective)\n",
        "  mark(\"resolve2\")\n  let missing = unresolved.policy(effective)\n",
    ),
    (
        "  var layout = arrange.arrange(resolution, machine, effective.limits, effective.output_kind, bind_now, shaping, settings, sort_debug)?\n",
        "  var layout = arrange.arrange(resolution, machine, effective.limits, effective.output_kind, bind_now, shaping, settings, sort_debug)?\n  mark(\"layout\")\n",
    ),
    (
        "  var built = image.image(resolution, layout, machine, entry, effective.strip == request.StripAll, pie, compression: effective.compress_debug_sections, rules: rules, gdb_index: gdb_index_bytes, emit_relocs: effective.emit_relocs, binary: effective.oformat_binary)?\n",
        "  var built = image.image(resolution, layout, machine, entry, effective.strip == request.StripAll, pie, compression: effective.compress_debug_sections, rules: rules, gdb_index: gdb_index_bytes, emit_relocs: effective.emit_relocs, binary: effective.oformat_binary)?\n  mark(\"emit\")\n",
    ),
    (
        "  let stamped = digest.stamp(effective.build_id, resolution, layout, built, random)?\n",
        "  let stamped = digest.stamp(effective.build_id, resolution, layout, built, random)?\n  mark(\"stamp\")\n",
    ),
    (
        "  if wanted.map != null {\n    let target = wanted.map\n    report.publish_text(target, built.map_lines.join(\"\\n\"), option: \"--print-map\")?\n  }\n  Ok(())\n}\n\n## Links and publishes the output.",
        "  if wanted.map != null {\n    let target = wanted.map\n    report.publish_text(target, built.map_lines.join(\"\\n\"), option: \"--print-map\")?\n  }\n  mark(\"publish\")\n  Ok(())\n}\n\n## Links and publishes the output.",
    ),
]


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: instrument-main.py SRC DST", file=sys.stderr)
        return 2
    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(sys.argv[2])
    link = src / "src" / "link.xsh"
    text = link.read_text()
    if 'mark("enter")' in text:
        print("instrument: source already instrumented", file=sys.stderr)
        return 1
    for old, new in REPLACEMENTS:
        if text.count(old) != 1:
            print(f"instrument: expected one match, found {text.count(old)}: {old[:70]!r}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    anchor = "proc read_retained(path: Str)"
    if text.count(anchor) != 1:
        print("instrument: read_retained anchor not found", file=sys.stderr)
        return 1
    text = text.replace(anchor, MARKS.strip("\n") + "\n" + anchor)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    (dst / "src" / "link.xsh").write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
