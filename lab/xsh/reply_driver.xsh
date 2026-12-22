##! Supply complete QMP frames in memory. No socket or live VM is needed.

use solution

for frames in json.decode(args[0])?.require(List[Str])? {
  let pending = bytes.from_text(frames)
  match solution.qmp_response(-1, pending, 5, time.monotonic()? + 5000000000) {
    Ok(reply) => print (json.encode({value: reply.value, pending: reply.pending.utf8()?})?)
    Err(problem) => {
      match problem {
        solution.QmpError.Rejected {class, ..} => print (json.encode({kind: class, message: problem.message})?)
        solution.QmpError.Protocol {message} => print (json.encode({protocol: message})?)
        else => print "null"
      }
    }
  }
}
