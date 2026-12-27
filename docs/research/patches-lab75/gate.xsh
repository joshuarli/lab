use src.storage.codec.header
use src.storage.codec.page

type Job = {number: Int, raw_kind: Int, image: Bytes, content: page.PageContent, prefix: Bytes?}

proc main() -> Result[Unit] {
  let data = Path(args[0]).read_bytes()?
  let h = header.decode(data[..100])?
  assert data.len() == h.page_count * h.page_size
  var jobs: List[Job] = []
  for p in range(1, h.page_count + 1) {
    let from = (p - 1) * h.page_size
    let image = data[from..from + h.page_size]
    let raw_kind = image.byte_at(page.header_offset(p)) ?? 0
    if raw_kind not in [2, 5, 10, 13] {
      print f"skip: {p} kind {raw_kind}"
      continue
    }
    let decoded = page.decode(image, p, h.usable_size)?
    let prefix: Bytes? = if p == 1 { image[..100] } else { null }
    jobs += [Job(number: p, raw_kind:, image:, content: page.PageContent(kind: decoded.kind, cells: decoded.cells, right_child: decoded.right_child), prefix:)]
  }
  assert !jobs.is_empty()
  print f"geometry {h.page_size} {h.usable_size} pages {h.page_count} jobs {jobs.len()}"
  for job in jobs {
    let encoded = page.encode(job.content, job.number, h.page_size, h.usable_size, job.prefix)?
    let decoded = page.decode(encoded, job.number, h.usable_size)?
    assert decoded.kind == job.content.kind and decoded.cells == job.content.cells and decoded.right_child == job.content.right_child
    print f"page {job.number} {job.raw_kind} {job.content.cells.len()} {encoded.hex()}"
  }
}
main()?
