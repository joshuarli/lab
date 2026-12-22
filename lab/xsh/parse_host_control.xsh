##! Read recorded host command transcripts.

## Power, battery, thermal and utilization observations from one sample.
export type HostSample = {ac_watts: Int?, battery_percent: Int?, on_ac: Bool, thermal_clear: Bool, gpu_percent: Int?}

pure number(pattern: Regex, text: Str) -> Int? {
  if let [_, digits] = pattern.captures(text) { return digits as Int }
  null
}

## Parse one set of Mac power, thermal and GPU reports.
export proc parse_host(ac: Str, batt: Str, therm: Str, gpu: Str) -> Result[HostSample, Error] {
  let watts = number(rx"(?m)^\s*Wattage\s*=\s*(\d+)W?\s*$", ac)
  var percent = number(rx"(\d+)%;", batt)
  if (percent ?? 0) > 100 { percent = null }
  let state = rx"\d+%;\s*(charging|charged|AC attached|finishing charge|not charging)(?:;|\s+present:)".matches(batt)
  let plugged = batt.starts_with("Now drawing from 'AC Power'") and state and !("discharging" in batt.lower())
  let clear = therm.trim().lines() == [
    "Note: No thermal warning level has been recorded",
    "Note: No performance warning level has been recorded",
    "Note: No CPU power status has been recorded",
  ]
  var peak: Int? = null
  for hit in rx"\x22Device Utilization %\x22\s*=\s*\d+\s*(?=[,}]|$)".find(gpu) {
    let used = number(rx"(\d+)", hit.text)
    if (used ?? -1) > (peak ?? -1) { peak = used }
  }
  HostSample(ac_watts: watts, battery_percent: percent, on_ac: plugged, thermal_clear: clear, gpu_percent: peak)
}
