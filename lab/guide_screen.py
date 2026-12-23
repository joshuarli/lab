"""Compare XSH guides on Code Mode tasks with the stateless local Glimmer INT4 author."""

import argparse
import asyncio
import os
from pathlib import Path
import subprocess
import sys
import time

import autonomy
import guest_inference as inference


async def screen(root: Path, archive: Path, split: str, guides: Path, tasks: list[str]) -> None:
    root = root.absolute()
    root.mkdir(mode=0o700)
    driver = Path(os.environ["CODEMODE_ROOT"]).resolve(strict=True) / "bench/codemode/codemode"
    started = time.monotonic()
    env = os.environ | dict(CODEMODE_OMLX=f"http://127.0.0.1:{inference.HOST_PORT}")
    command = [driver, "omlx", root / "trials", inference.INT4.name, split, guides.resolve(strict=True), *tasks]
    with autonomy.cancelled_by_signals():
        async with autonomy.serving(root, inference.INT4, archive):
            loading = time.monotonic() - started
            async with inference.child(*command, env=env, stdin=asyncio.subprocess.DEVNULL, shutdown=30) as trials:
                if status := await trials.wait():
                    raise RuntimeError(f"the trials stopped with exit status {status}")
    autonomy.save(root / "complete.json", dict(server_start_s=loading, wall_s=time.monotonic() - started))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, epilog="""
Set CODEMODE_ROOT, CODEMODE_XSH and CODEMODE_TOOLCHAIN as in lab/README.md. The trials run
in the pinned Code Mode container, never on this host. Exit 0 for a complete screen,
1 for a harness failure, 2 for bad arguments.""")
    parser.add_argument("out", type=Path, help="fresh private output directory")
    parser.add_argument("--int4", type=Path, required=True, metavar="ARCHIVE", help="the pinned Splash 1.9.1 archive")
    parser.add_argument("--split", choices=("dev", "pre", "pre2", "pre3"), default="pre3", help="exposed task split")
    parser.add_argument("--guides", type=Path, required=True, help="directory of NAME.md guides, all run on every task")
    parser.add_argument("--tasks", nargs="+", default=[], help="tasks to run (default: the whole split)")
    args = parser.parse_args()
    try:
        asyncio.run(screen(args.out, args.int4, args.split, args.guides, args.tasks))
    except (asyncio.CancelledError, KeyboardInterrupt) as exc:
        autonomy.die_interrupted(exc)
    except (ValueError, KeyError, RuntimeError, OSError, subprocess.SubprocessError, TimeoutError) as exc:
        sys.exit(f"screen failed ({type(exc).__name__}) {exc}")


if __name__ == "__main__":
    main()
