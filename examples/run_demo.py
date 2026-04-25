"""Programmatic example.

Usage:
    export ANTHROPIC_API_KEY=...
    python examples/run_demo.py path/to/oral_image.jpg
"""

import sys

from oralscan import scan_image


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python examples/run_demo.py <image_path>", file=sys.stderr)
        return 2

    result = scan_image(
        sys.argv[1],
        history=(
            "55-year-old patient. 25 pack-year smoking history. Daily heavy "
            "alcohol use. Reports a non-healing patch on the lateral tongue "
            "for ~6 weeks. No prior head/neck cancer."
        ),
    )

    print(result.report)
    print(
        "\n---",
        f"stop_reason: {result.stop_reason}",
        f"tokens in/out: {result.input_tokens}/{result.output_tokens}",
        f"cache read/write: {result.cache_read_tokens}/{result.cache_creation_tokens}",
        sep="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
