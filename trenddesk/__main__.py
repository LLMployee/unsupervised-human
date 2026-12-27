from __future__ import annotations

import argparse
import sys

from trenddesk.check import run_check


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Paper trend desk: check trades, research, and system health")
    parser.add_argument(
        "command",
        nargs="?",
        default="check",
        choices=["check"],
        help="check = refresh data, reconstruct trades, audit, and write reports",
    )
    args = parser.parse_args(argv)
    if args.command == "check":
        return run_check()
    return 2


if __name__ == "__main__":
    sys.exit(main())
