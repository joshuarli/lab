##! Parse synthetic command output with no live system queries.

use solution

for trial in json.decode(args[0])?.require(List[List[Str]])? {
  let value: solution.HostSample = solution.parse_host(trial[0], trial[1], trial[2], trial[3])?
  print (json.encode(value)?)
}
