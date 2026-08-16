"""Unit tests for the deterministic CI artifact metrics formatter."""

from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "ci_metrics.py"
SPEC = importlib.util.spec_from_file_location("ci_metrics", MODULE_PATH)
assert SPEC is not None
assert SPEC.loader is not None
ci_metrics = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ci_metrics)


class TestCIMetrics(unittest.TestCase):
    """Verify formatter behavior without wall-clock or network dependencies."""

    def test_format_bytes_uses_binary_units_and_marks_missing_values(self) -> None:
        self.assertEqual(ci_metrics.format_bytes(0), "0 B")
        self.assertEqual(ci_metrics.format_bytes(1024), "1.0 KiB")
        self.assertEqual(ci_metrics.format_bytes(1536), "1.5 KiB")
        self.assertEqual(ci_metrics.format_bytes(None), "unavailable")
        self.assertEqual(ci_metrics.format_bytes(-1), "unavailable")

    def test_format_duration_supports_seconds_minutes_and_missing_values(self) -> None:
        self.assertEqual(ci_metrics.format_duration(0), "0.0 s")
        self.assertEqual(ci_metrics.format_duration(59.25), "59.2 s")
        self.assertEqual(ci_metrics.format_duration(61.5), "1 min 1.5 s")
        self.assertEqual(ci_metrics.format_duration(None), "unavailable")
        self.assertEqual(ci_metrics.format_duration(-0.5), "unavailable")

    def test_render_summary_is_stable_and_marks_unavailable_metrics(self) -> None:
        summary = ci_metrics.render_summary(
            wheel_bytes=2048,
            image_bytes=None,
            build_seconds=61.5,
        )

        self.assertEqual(
            summary,
            "## CI artifact metrics\n\n"
            "| Metric | Value | Scope |\n"
            "| --- | ---: | --- |\n"
            "| Wheel artifact | 2.0 KiB | Built with `pip wheel --no-deps` |\n"
            "| Docker image | unavailable | Local image after `docker build` |\n"
            "| Artifact build time | 1 min 1.5 s | Elapsed collection step time |\n\n"
            "> These informational measurements are not regression thresholds and do not gate CI. "
            "An unavailable value means the collection step could not obtain that metric.\n",
        )

    def test_optional_cli_values_are_parsed_without_wall_clock_inputs(self) -> None:
        self.assertIsNone(ci_metrics._parse_non_negative_int(""))
        self.assertEqual(ci_metrics._parse_non_negative_int("42"), 42)
        self.assertIsNone(ci_metrics._parse_non_negative_int("-2"))
        self.assertIsNone(ci_metrics._parse_non_negative_float(""))
        self.assertEqual(ci_metrics._parse_non_negative_float("1.25"), 1.25)
        self.assertIsNone(ci_metrics._parse_non_negative_float("-1"))

    def test_main_writes_summary(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = ci_metrics.main(
                ["--wheel-bytes", "1024", "--image-bytes", "2048", "--build-seconds", "3"]
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            output.getvalue(),
            ci_metrics.render_summary(
                wheel_bytes=1024,
                image_bytes=2048,
                build_seconds=3,
            ),
        )


if __name__ == "__main__":
    unittest.main()
