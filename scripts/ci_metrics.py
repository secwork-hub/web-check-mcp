"""Render deterministic, non-blocking CI artifact metrics as Markdown.

The script deliberately formats explicit inputs only. It makes no network calls,
reads no CI provider APIs, and applies no performance thresholds, making it safe
for use in a GitHub Actions job summary and straightforward to unit test.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable

_UNAVAILABLE = "unavailable"
_BYTE_UNITS = ("B", "KiB", "MiB", "GiB", "TiB")


def format_bytes(value: int | None) -> str:
    """Return a readable binary byte size or an explicit unavailable marker."""
    if value is None or value < 0:
        return _UNAVAILABLE

    size = float(value)
    for unit in _BYTE_UNITS:
        if size < 1024 or unit == _BYTE_UNITS[-1]:
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024

    return _UNAVAILABLE  # pragma: no cover - loop always returns


def format_duration(value: float | None) -> str:
    """Return a readable elapsed duration or an explicit unavailable marker."""
    if value is None or value < 0:
        return _UNAVAILABLE

    if value < 60:
        return f"{value:.1f} s"

    minutes, seconds = divmod(value, 60)
    return f"{int(minutes)} min {seconds:.1f} s"


def render_summary(
    *,
    wheel_bytes: int | None,
    image_bytes: int | None,
    build_seconds: float | None,
) -> str:
    """Render a Markdown CI summary from artifact sizes and elapsed build time."""
    rows: Iterable[tuple[str, str, str]] = (
        ("Wheel artifact", format_bytes(wheel_bytes), "Built with `pip wheel --no-deps`"),
        ("Docker image", format_bytes(image_bytes), "Local image after `docker build`"),
        ("Artifact build time", format_duration(build_seconds), "Elapsed collection step time"),
    )
    table = "\n".join(f"| {name} | {value} | {scope} |" for name, value, scope in rows)
    return (
        "## CI artifact metrics\n\n"
        "| Metric | Value | Scope |\n"
        "| --- | ---: | --- |\n"
        f"{table}\n\n"
        "> These informational measurements are not regression thresholds and do not gate CI. "
        "An unavailable value means the collection step could not obtain that metric.\n"
    )


def _parse_non_negative_int(value: str) -> int | None:
    """Parse an optional non-negative integer supplied by a CI shell step."""
    if value == "":
        return None
    parsed = int(value)
    return parsed if parsed >= 0 else None


def _parse_non_negative_float(value: str) -> float | None:
    """Parse an optional non-negative floating point value supplied by CI."""
    if value == "":
        return None
    parsed = float(value)
    return parsed if parsed >= 0 else None


def main(argv: list[str] | None = None) -> int:
    """Write a Markdown summary to stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel-bytes", default="", help="Wheel artifact size in bytes")
    parser.add_argument("--image-bytes", default="", help="Docker image size in bytes")
    parser.add_argument("--build-seconds", default="", help="Elapsed artifact build time in seconds")
    args = parser.parse_args(argv)

    try:
        summary = render_summary(
            wheel_bytes=_parse_non_negative_int(args.wheel_bytes),
            image_bytes=_parse_non_negative_int(args.image_bytes),
            build_seconds=_parse_non_negative_float(args.build_seconds),
        )
    except ValueError as error:
        parser.error(str(error))

    print(summary, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
