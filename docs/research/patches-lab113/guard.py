# Bounded only the command started here; no unrelated process or source writes.
from pathlib import Path
import os, signal, subprocess, sys, time
outdir = Path(sys.argv[1])
outdir.mkdir(parents=True, exist_ok=False)
limit = int(sys.argv[2])
cmd = sys.argv[3:]
floor = 1536 * 1024
def available():
    return int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))
start = time.monotonic()
reason = "completed"
with (outdir/"stdout").open("wb") as out, (outdir/"stderr").open("wb") as err:
    if available() < floor:
        reason = "memory_floor_before_start"; rc = 124
    else:
        child = subprocess.Popen(["nice","-n","10",*cmd],stdout=out,stderr=err,start_new_session=True)
        while child.poll() is None:
            if time.monotonic()-start > limit:
                reason = "deadline"
            elif available() < floor:
                reason = "memory_floor"
            if reason != "completed":
                try: os.killpg(child.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                try: child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try: os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                    child.wait()
                break
            time.sleep(0.1)
        rc = child.wait()
(outdir/"status").write_text(str(rc)+"\n")
(outdir/"guard").write_text(reason+"\n")
print(f"{outdir.name}: status={rc} guard={reason}")
sys.exit(rc if rc >=0 else 128-rc)
