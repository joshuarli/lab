##! Reduce a file of recorded monitor samples.

## Peaks and changes over the observed interval.
export type Memory = {samples: Int, peak_server_footprint_gib: Float?, peak_server_rss_gib: Float?,
  swap_growth_mib: Float?, swapout_pages: Int?, max_pressure_level: Int?, battery_percent_first_last: List[Int]?}

type Sample = {swap: Str?, vm_stat: Str?, server_footprint: Str?, battery: Str?, pressure_level: Str?, server_rss_kb: Int?}

## Preserve missing observations and measure growth from the first reading.
export proc memory_summary(monitor: Path) -> Result[Memory, Error] {
  var samples = 0
  var start: Float? = null
  var growth: Float? = null
  var previous: Int? = null
  var pages: Int? = null
  var footprint: Float? = null
  var rss: Float? = null
  var pressure: Int? = null
  var battery: List[Int]? = null
  for line in monitor.lines()? {
    let sample = json.decode(line)?.require(Sample)?
    samples += 1
    if let [_, raw] = rx"used = ([\d.]+)M".captures(sample.swap ?? "") {
      let used = raw.parse_float()?
      let base = start ?? used
      start = base
      if used - base > (growth ?? -1.0) { growth = used - base }
    }
    if let [_, raw] = rx"Swapouts:\s+(\d+)".captures(sample.vm_stat ?? "") {
      let total = raw.parse_int()?
      let initial = previous ?? total
      previous = initial
      pages = total - initial
    }
    if let [_, raw, unit] = rx"Footprint: ([\d.]+) ([KMG])B".captures(sample.server_footprint ?? "") {
      let divisor = match unit {
        "K" => 1048576.0
        "M" => 1024.0
        else => 1.0
      }
      let gib = raw.parse_float()? / divisor
      if gib > (footprint ?? -1.0) { footprint = gib }
    }
    if let kb = sample.server_rss_kb {
      let gib = kb.float() / 1048576.0
      if gib > (rss ?? -1.0) { rss = gib }
    }
    if let [_, raw] = rx"^(\d+)$".captures(sample.pressure_level ?? "") {
      let level = raw.parse_int()?
      if level > (pressure ?? -1) { pressure = level }
    }
    if let [_, raw] = rx"(\d+)%;".captures(sample.battery ?? "") {
      let level = raw.parse_int()?
      let prior = battery ?? [level]
      battery = [prior[0], level]
    }
  }
  Memory(samples:, peak_server_footprint_gib: footprint, peak_server_rss_gib: rss,
    swap_growth_mib: growth, swapout_pages: pages, max_pressure_level: pressure, battery_percent_first_last: battery)
}
