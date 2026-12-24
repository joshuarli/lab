"""Start the pinned Neutrino-2 server with the key from a private file. Runs inside the lab's sandbox."""

from argparse import ArgumentParser, Namespace
from pathlib import Path

from fermion._neutrino2.server import serve_cli


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--ctx", required=True)
    parser.add_argument("--kv", required=True)
    parser.add_argument("--no-spec", action="store_true")
    args = parser.parse_args()
    weights = args.home / "weights"
    serve_cli(Namespace(
        model=str(weights / "neutrino-2-mac.weights"),
        spec=None if args.no_spec else str(weights / "neutrino-2-draft-mac.weights"),
        no_spec=args.no_spec, kv=args.kv, ctx=args.ctx, host="127.0.0.1", port=args.port,
        api_key=(args.home / "api-key").read_text().strip(), effort="low"))


if __name__ == "__main__":
    main()
