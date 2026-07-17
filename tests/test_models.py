import unittest

from edge_api_atlas.models import (
    AtlasReport,
    ProbeResult,
    ReportValidationError,
    RuntimeReport,
    compare_atlases,
)
from helpers import atlas, probe, runtime


class ProbeResultTests(unittest.TestCase):
    def test_valid_probe_roundtrips(self) -> None:
        value = {
            "id": "crypto.sha256",
            "category": "crypto",
            "status": "pass",
            "durationMs": 1.23456,
            "detail": "known answer matched",
        }
        result = ProbeResult.from_dict(value)
        self.assertEqual(result.probe_id, "crypto.sha256")
        self.assertEqual(result.to_dict()["durationMs"], 1.235)

    def test_invalid_status_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "status"):
            ProbeResult.from_dict(
                {
                    "id": "x",
                    "category": "x",
                    "status": "maybe",
                    "durationMs": 0,
                }
            )

    def test_negative_duration_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "duration"):
            ProbeResult.from_dict(
                {
                    "id": "x",
                    "category": "x",
                    "status": "pass",
                    "durationMs": -1,
                }
            )

    def test_boolean_duration_is_rejected(self) -> None:
        with self.assertRaises(ReportValidationError):
            ProbeResult.from_dict(
                {
                    "id": "x",
                    "category": "x",
                    "status": "pass",
                    "durationMs": True,
                }
            )


class RuntimeReportTests(unittest.TestCase):
    def test_summary_counts_every_status(self) -> None:
        report = runtime(
            probes=(
                probe("a.pass", "pass"),
                probe("b.fail", "fail"),
                probe("c.skip", "skip"),
            )
        )
        self.assertEqual(
            report.summary,
            {"pass": 1, "fail": 1, "skip": 1, "total": 3},
        )

    def test_duplicate_probe_ids_are_rejected(self) -> None:
        payload = {
            "schemaVersion": "1.0",
            "runtime": {"name": "node", "version": "22"},
            "probes": [
                {
                    "id": "same",
                    "category": "x",
                    "status": "pass",
                    "durationMs": 0,
                },
                {
                    "id": "same",
                    "category": "x",
                    "status": "skip",
                    "durationMs": 0,
                },
            ],
        }
        with self.assertRaisesRegex(ReportValidationError, "unique"):
            RuntimeReport.from_dict(payload)

    def test_empty_probes_are_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "non-empty"):
            RuntimeReport.from_dict(
                {
                    "schemaVersion": "1.0",
                    "runtime": {"name": "node", "version": "22"},
                    "probes": [],
                }
            )

    def test_unknown_schema_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "schema"):
            RuntimeReport.from_dict(
                {
                    "schemaVersion": "2.0",
                    "runtime": {"name": "node", "version": "22"},
                    "probes": [{}],
                }
            )


class AtlasTests(unittest.TestCase):
    def test_atlas_roundtrips(self) -> None:
        original = atlas(runtime(), runtime("bun", "1.2.3"))
        restored = AtlasReport.from_dict(original.to_dict())
        self.assertEqual(restored, original)

    def test_empty_atlas_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "at least one"):
            AtlasReport.create([])

    def test_duplicate_runtime_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReportValidationError, "unique"):
            AtlasReport.create([runtime(), runtime(version="23")])

    def test_compare_detects_regression_and_new_pass(self) -> None:
        before = atlas(
            runtime(
                probes=(
                    probe("stable", "pass"),
                    probe("improves", "skip"),
                    probe("removed", "pass"),
                )
            )
        )
        after = atlas(
            runtime(
                version="23",
                probes=(
                    probe("stable", "fail"),
                    probe("improves", "pass"),
                    probe("added", "pass"),
                ),
            )
        )
        delta = compare_atlases(before, after)[0]
        self.assertEqual(delta.regressions, ("stable",))
        self.assertEqual(delta.new_passes, ("improves",))
        self.assertEqual(delta.added, ("added",))
        self.assertEqual(delta.removed, ("removed",))
        self.assertFalse(delta.clean)

    def test_compare_ignores_unshared_runtimes(self) -> None:
        before = atlas(runtime("node"))
        after = atlas(runtime("bun"))
        self.assertEqual(compare_atlases(before, after), ())


if __name__ == "__main__":
    unittest.main()
