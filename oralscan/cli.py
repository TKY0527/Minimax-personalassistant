"""Command-line entry point: `python -m oralscan path/to/image.jpg [--history ...]`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agent import scan_image

DISCLAIMER = """\
================================================================================
RESEARCH/EDUCATIONAL USE ONLY. This tool is a triage aid, not a medical device.
It does not diagnose cancer. Any abnormal or uncertain finding must be reviewed
by a qualified clinician in person. Do not delay seeking care based on this
output.
================================================================================
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="oralscan",
        description="Agentic visual triage for oral lesions (research use only).",
    )
    parser.add_argument("image", help="Path to the intraoral photograph.")
    parser.add_argument(
        "--history",
        default=None,
        help="Optional patient history (age, tobacco/alcohol use, lesion duration, symptoms).",
    )
    parser.add_argument(
        "--save",
        default=None,
        help="If provided, write the report to this path.",
    )
    args = parser.parse_args(argv)

    if not Path(args.image).exists():
        print(f"error: image not found: {args.image}", file=sys.stderr)
        return 2

    print(DISCLAIMER)
    print(f"Scanning {args.image} ...\n", file=sys.stderr)

    result = scan_image(args.image, history=args.history)

    print(result.report)
    print()
    print(DISCLAIMER)
    print(
        f"[stop_reason={result.stop_reason} "
        f"input_tokens={result.input_tokens} "
        f"output_tokens={result.output_tokens} "
        f"cache_read={result.cache_read_tokens} "
        f"cache_write={result.cache_creation_tokens}]",
        file=sys.stderr,
    )

    if args.save:
        Path(args.save).write_text(
            f"{DISCLAIMER}\n\n{result.report}\n\n{DISCLAIMER}\n", encoding="utf-8"
        )
        print(f"\nReport saved to {args.save}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
