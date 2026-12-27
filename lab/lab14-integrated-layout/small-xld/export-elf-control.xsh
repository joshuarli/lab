# Exact fixture construction copied from tests/elf/object_test.xsh: reads_a_crel_relocation_table and refuses_crel_defects.
use tests.elf.build
pure replaced(spec: build.Spec, index: Int, section: build.Section) -> build.Spec {
  {...spec, sections: [if at == index { section } else { spec.sections[at] } for at in range(spec.sections.len())]}
}
pure crel_section(data: Bytes) -> build.Section {
  build.Section(name: b".rela.text", kind: 1073741844, flags: 64, align: 8, link: 5, info: 1, data: data)
}
proc main() {
  let spec = build.sample_spec(false)
  p"fixture/sample-rela.o".write(build.file(spec).data)?
  p"fixture/sample-crel.o".write(build.file(replaced(spec, 1, crel_section(b"\x0c\x27\x03\x04\x7c"))).data)?
  let malformed = [b"", b"\x0c", b"\x0c\x03\x80", b"\x0c\x03\xe3\x00\x00", b"\x0c\x88\x01"]
  for index, data in malformed {
    fp"fixture/bad-crel-{index}.o".write(build.file(replaced(spec, 1, crel_section(data))).data)?
  }
}
