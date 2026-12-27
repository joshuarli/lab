type Job = {argv: List[Str]}
proc inspect(job: Job) [process, error] { run @(job.argv) }
