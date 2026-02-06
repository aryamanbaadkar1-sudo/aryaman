from __future__ import annotations

import argparse
from pathlib import Path

from .compiler import compile_file


def main() -> None:
    parser = argparse.ArgumentParser(description="NeedleC compiler")
    parser.add_argument("input", type=Path, help="Input .nc file")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output C file")
    args = parser.parse_args()

    compile_file(args.input, args.output)


if __name__ == "__main__":
    main()
