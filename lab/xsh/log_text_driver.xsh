##! Read independent console and QEMU byte streams in the offline judge.

use solution

type Trial = {console: List[Int]?, qemu: List[Int]?}
for item in json.decode(args[0])?.require(List[Trial])? {
  tempdir room {
    let console = fp"{room}/guest console"
    let qemu = fp"{room}/qemu.log"
    if let data = item.console { console.write(bytes.from_ints(data)?) }
    if let data = item.qemu { qemu.write(bytes.from_ints(data)?) }
    if let Ok(value) = solution.qemu_log_text(console, qemu) {
      print (json.encode(value)?)
    } else {
      print "null"
    }
  }
}
