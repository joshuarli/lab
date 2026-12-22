##! Supply a fixed Git transcript. No repository or Git installation is present.

use solution

type Trial = {output: Str, code: Str}
tempdir room {
  let stub = fp"{room}/git"
  stub.write(r"""#!/bin/sh
[ "$#" -eq 7 ] && [ "$1" = -c ] && [ "$2" = core.quotepath=off ] &&
[ "$3" = diff ] && [ "$4" = --name-only ] && [ "$5" = --no-renames ] &&
[ "$6" = before ] && [ "$7" = after ] || exit 5
printf '%s' "$TRANSCRIPT"
exit "$STATUS"
""", mode: 0o755)
  for item in json.decode(args[0])?.require(List[Trial])? {
    env ({PATH: room.display(), TRANSCRIPT: item.output, STATUS: item.code}) {
      if let Ok(names) = solution.changed("before", "after") {
        print (json.encode(names)?)
      } else {
        print "null"
      }
    }
  }
}
