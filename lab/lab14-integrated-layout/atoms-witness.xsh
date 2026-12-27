## Actual ordered atom export, including empty lists. Import unmodified XLD.
use src.elf.object as reader
use src.contracts.object
use src.contracts.request
use src.contracts.abi
use src.contracts.plan
use src.reloc.tlsrelax

proc emit(unit: object.Object) {
  print f"O\t{unit.name}\t{unit.relocations.len()}"
  for i in range(unit.relocations.len()) {
    let entries = unit.relocations[i]
    print f"L\t{i}\t{entries.len()}"
    eprint f"LAB14_LIST_BEGIN\t{unit.name}\t{i}\t{entries.len()}"
    for entry in entries {
      let prefix = f"R\t{entry.offset}\t{entry.kind}\t{entry.symbol}\t{entry.addend}"
      if entry.source == null {
        print f"{prefix}\tN"
      } else {
        let src = entry.source ?? object.SourceRelocation(offset: 0, kind: 0, symbol: 0, addend: 0)
        print f"{prefix}\tP\t{src.offset}\t{src.kind}\t{src.symbol}\t{src.addend}"
      }
    }
    eprint f"LAB14_LIST_END\t{unit.name}\t{i}"
  }
}

# Exact construction/real relax from tests/reloc/tlsrelax_test.xsh:110.
proc source_control() {
  let empty = object.Section(name: "", kind: abi.SHT_NULL, flags: 0, align: 1, entry_size: 0, size: 0, link: 0, info: 0, data: b"")
  let code = bytes.from_ints([102, 72, 141, 61, 0, 0, 0, 0, 102, 102, 72, 232, 0, 0, 0, 0]) ?? b""
  let section = object.Section(name: ".text", kind: abi.SHT_PROGBITS, flags: abi.SHF_ALLOC + abi.SHF_EXECINSTR, align: 1, entry_size: 0, size: 16, link: 0, info: 0, data: code)
  let zero = object.Symbol(name: "", value: 0, size: 0, bind: abi.STB_LOCAL, kind: 0, visibility: 0, place: object.Absolute)
  let foo = object.Symbol(name: "foo", value: 0, size: 4, bind: abi.STB_GLOBAL, kind: abi.STT_TLS, visibility: 0, place: object.InSection(1))
  let original = object.Object(name: "a.o", machine: request.Amd64, sections: [empty, section], symbols: [zero, foo], first_global: 1,
    relocations: [[], [object.Relocation(offset: 4, kind: 19, symbol: 1, addend: -4), object.Relocation(offset: 12, kind: 4, symbol: 1, addend: -4)]])
  var sites: Map[plan.Site] = {}
  sites["foo"] = plan.Site(object: 0, symbol: 1)
  let output = tlsrelax.relax([original], sites, {}, request.Amd64, request.Exec, true, false)
  let entries = output[0].relocations[1]
  assert entries[0].kind == 0 and entries[1].kind == 23
  let a = entries[0].source ?? object.SourceRelocation(offset: 0, kind: 0, symbol: 0, addend: 0)
  let b = entries[1].source ?? object.SourceRelocation(offset: 0, kind: 0, symbol: 0, addend: 0)
  assert a.offset == 4 and a.kind == 19 and a.symbol == 1 and a.addend == -4
  assert b.offset == 12 and b.kind == 4 and b.symbol == 1 and b.addend == -4
  emit(output[0])
}

if args == ["--source-control"] {
  source_control()
} else {
  var units: List[object.Object] = []
  for arg in args {
    let path = Path(arg)
    let unit = reader.parse(path.name(), path.read_bytes()?, request.Limits())?
    units += [unit]
  }
  eprint "LAB14_CHECKPOINT"
  for unit in units { emit(unit) }
}
