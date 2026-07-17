import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from edge_api_atlas.runners import (
    RuntimeProbeError,
    RuntimeSpec,
    _decode_report,
    discover_runtimes,
    sanitized_environment,
)


def raw_runtime(name: str = "node") -> dict:
    return {
        "schemaVersion": "1.0",
        "runtime": {"name": name, "version": "22.0.0"},
        "probes": [
            {
                "id": "url.normalization",
                "category": "url",
                "status": "pass",
                "durationMs": 1,
                "detail": "matched",
            }
        ],
    }


class RunnerTests(unittest.TestCase):
    @patch("edge_api_atlas.runners.shutil.which")
    def test_discovery_keeps_requested_order(self, which) -> None:
        which.side_effect = lambda name: f"/bin/{name}" if name != "deno" else None
        found = discover_runtimes(["bun", "deno", "node"])
        self.assertEqual([item.name for item in found], ["bun", "node"])

    @patch("edge_api_atlas.runners.shutil.which", return_value="/bin/runtime")
    def test_discovery_deduplicates(self, _which) -> None:
        found = discover_runtimes(["node", "node"])
        self.assertEqual(len(found), 1)

    def test_discovery_rejects_unknown_runtime(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported"):
            discover_runtimes(["browser"])

    def test_node_command_runs_probe_directly(self) -> None:
        spec = RuntimeSpec("node", "/bin/node")
        self.assertEqual(
            spec.command(Path("/tmp/probe.mjs")),
            ["/bin/node", "/tmp/probe.mjs"],
        )

    def test_deno_command_uses_run_and_quiet(self) -> None:
        spec = RuntimeSpec("deno", "/bin/deno")
        self.assertEqual(
            spec.command(Path("/tmp/probe.mjs")),
            ["/bin/deno", "run", "--quiet", "/tmp/probe.mjs"],
        )

    def test_decoder_accepts_valid_report(self) -> None:
        report = _decode_report(json.dumps(raw_runtime()), "node")
        self.assertEqual(report.name, "node")

    def test_decoder_rejects_invalid_json(self) -> None:
        with self.assertRaisesRegex(RuntimeProbeError, "invalid JSON"):
            _decode_report("not json", "node")

    def test_decoder_rejects_identity_mismatch(self) -> None:
        with self.assertRaisesRegex(RuntimeProbeError, "expected runtime"):
            _decode_report(json.dumps(raw_runtime("bun")), "node")

    def test_environment_does_not_forward_secrets(self) -> None:
        with patch.dict(
            os.environ,
            {"PATH": "/bin", "SECRET_TOKEN": "do-not-forward"},
            clear=True,
        ):
            environment = sanitized_environment()
        self.assertEqual(environment["PATH"], "/bin")
        self.assertNotIn("SECRET_TOKEN", environment)
        self.assertEqual(environment["NO_COLOR"], "1")


if __name__ == "__main__":
    unittest.main()
