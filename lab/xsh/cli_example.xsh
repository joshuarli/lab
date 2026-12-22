##! Capture a tool's report and save the output streams separately.
let tool = args[0]
let flags = args[1..]
let report = run.capture --text $tool @flags
p"report.txt".write(report.stdout)
p"errors.txt".write(report.stderr)
print (json.encode([report.status.exit_code()?])?)
