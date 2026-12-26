# SPDX-License-Identifier: MIT
"""Copy bendolstk's Wisp Open golf card to the output path, validating it.

The card (entry.png, next to this file) records a completed round on
runbynobody.com: 10 of 10 holes solved in 2,933 bytes against a par of
3,540 (607 under par), rank 72 of 206.

Usage: python3 main.py [output_path]   (default: /output/entry.png)
"""

import shutil
import struct
import sys
from pathlib import Path

MAX_BYTES = 1024 * 1024  # 1 MiB
MAX_DIMENSION = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(path: Path) -> tuple[int, int, int]:
    """Return (width, height, size) or raise ValueError if invalid."""
    data = path.read_bytes()
    size = len(data)
    if size == 0:
        raise ValueError(f"{path} is empty")
    if size > MAX_BYTES:
        raise ValueError(f"{path} is {size} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(f"{path} does not start with the PNG signature")
    # The IHDR chunk follows the 8-byte signature: length (4), type (4),
    # then width and height as big-endian uint32.
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError(f"{path} has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width == 0 or height == 0:
        raise ValueError(f"{path} has zero dimensions")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(
            f"{path} is {width}x{height}, over the "
            f"{MAX_DIMENSION}x{MAX_DIMENSION} limit"
        )
    return width, height, size


def main(argv: list[str]) -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    destination = Path(argv[1]) if len(argv) > 1 else Path("/output/entry.png")
    if not source.is_file():
        print(f"error: {source} not found", file=sys.stderr)
        return 1
    try:
        width, height, size = validate_png(source)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    # Re-validate the copy so a truncated write never passes silently.
    try:
        out_width, out_height, out_size = validate_png(destination)
    except ValueError as exc:
        print(f"error: copied file failed validation: {exc}", file=sys.stderr)
        return 1
    if (out_width, out_height, out_size) != (width, height, size):
        print("error: copied file differs from the source card", file=sys.stderr)
        return 1
    print(f"wrote {destination} ({width}x{height}, {size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
