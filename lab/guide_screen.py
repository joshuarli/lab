"""Compare XSH guides on Code Mode tasks with the stateless local Glimmer INT4 author."""

import argparse
import asyncio
from enum import StrEnum
import hashlib
import os
from pathlib import Path
import sys
import time

import autonomy
import guest_inference as inference


class Split(StrEnum):
    """The exposed splits. The held-out split stays sealed."""

    DEV = "dev"
    PRE = "pre"
    PRE2 = "pre2"
    PRE3 = "pre3"


async def screen(root: Path, archive: Path, split: Split, guides: Path, tasks: list[str]) -> None:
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


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=f"""Examples
  python3 lab/guide_screen.py .work/tmp/screen --int4 splash.tgz --guides .work/tmp/guides
  python3 lab/guide_screen.py .work/tmp/rest --int4 splash.tgz --guides .work/tmp/guides --split pre2 --tasks pre2-csv-join

Set CODEMODE_ROOT, CODEMODE_XSH and CODEMODE_TOOLCHAIN as in lab/README.md. The trials run
in the pinned Code Mode container, never on this host. Always use a fresh directory. Exit 0
for a complete screen, 1 for a harness failure, 2 for bad arguments, 130 on Ctrl-C.

{autonomy.HELP}""")
    source = b"".join(Path(module).read_bytes() for module in (__file__, autonomy.__file__, inference.__file__))
    version = f"%(prog)s 1 (source {hashlib.sha256(source).hexdigest()[:12]})"
    parser.add_argument("-v", "--version", action="version",
                        version=version + ("\n" + autonomy.HELP if sys.stdout.isatty() else ""))
    parser.add_argument("out", type=Path, help="fresh private output directory")
    parser.add_argument("--int4", type=Path, required=True, metavar="ARCHIVE", action="append",
                        help="the pinned Splash 1.9.1 archive")
    parser.add_argument("--guides", type=Path, required=True, action="append",
                        help="directory of NAME.md guides, all run on every task")
    parser.add_argument("--split", type=Split, choices=list(Split), action="append", help="exposed task split (default pre3)")
    parser.add_argument("--tasks", nargs="+", action="append", help="tasks to run (default the whole split)")
    args = parser.parse_args(argv or ["--help"])
    if any(len(flags or []) > 1 for flags in (args.int4, args.guides, args.split, args.tasks)):
        parser.error("options can only be supplied once, see -h")
    args.int4, args.guides = args.int4[0], args.guides[0]
    args.split = args.split[0] if args.split else Split.PRE3
    args.tasks = args.tasks[0] if args.tasks else []
    return args


def main() -> None:
    args = parse(sys.argv[1:])
    try:
        asyncio.run(screen(args.out, args.int4, args.split, args.guides, args.tasks))
    except (asyncio.CancelledError, KeyboardInterrupt) as exc:
        autonomy.die_interrupted(exc)
    except autonomy.FAILURES as exc:
        sys.exit(f"screen failed ({type(exc).__name__}) {exc}")


if __name__ == "__main__":
    main()
