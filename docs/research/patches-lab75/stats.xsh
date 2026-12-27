use src.storage.codec.header
use src.storage.codec.page

type Job = {number: Int, image: Bytes, content: page.PageContent, prefix: Bytes?}

proc main() -> Result[Unit] {
  let data = Path(args[0]).read_bytes()?
  let expected = Path(args[1]).read_bytes()?
  let repeats = args[2].parse_int() ?? 0
  assert repeats > 0
  let h = header.decode(data[..100])?
  assert data.len() == h.page_count * h.page_size
  var jobs: List[Job] = []
  for p in range(1, h.page_count + 1) {
    let from = (p - 1) * h.page_size
    let image = data[from..from + h.page_size]
    let raw_kind = image.byte_at(page.header_offset(p)) ?? 0
    if raw_kind not in [2, 5, 10, 13] { continue }
    let decoded = page.decode(image, p, h.usable_size)?
    let prefix: Bytes? = if p == 1 { image[..100] } else { null }
    jobs += [Job(number: p, image:, content: page.PageContent(kind: decoded.kind, cells: decoded.cells, right_child: decoded.right_child), prefix:)]
  }
  assert jobs.len() == 5 and expected.len() == jobs.len() * h.page_size
  let snapshot = jobs
  var checksum = 0
  for _ in range(repeats) {
    for i in range(jobs.len()) {
      let job = jobs[i]
      let image = page.encode(job.content, job.number, h.page_size, h.usable_size, job.prefix)?
      let from = i * h.page_size
      assert image == expected[from..from + h.page_size]
      checksum += hash.crc32(image)
    }
  }
  assert jobs == snapshot
  print f"jobs {jobs.len()} repeats {repeats} crc_sum {checksum}"
}
main()?
