import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from edge_api_atlas.cli import main
from edge_api_atlas.runners import RuntimeSpec
from edge_api_atlas.storage import save_atlas
from helpers import atlas, probe, runtime


class CliTests(unittest.TestCase):
    def test_runtimes_lists_missing_and_available(self) -> None:
        with patch(
            "edge_api_atlas.cli.discover_runtimes",
            return_value=(RuntimeSpec("node", "/bin/node"),),
        ):
            output = StringIO()
            with redirect_stdout(output):
                status = main(["runtimes"])
        self.assertEqual(status, 0)
        self.assertIn("node  可用", output.getvalue())
        self.assertIn("deno  未安装", output.getvalue())

    def test_probe_writes_all_formats(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                patch(
                    "edge_api_atlas.cli.discover_runtimes",
                    return_value=(RuntimeSpec("node", "/bin/node"),),
                ),
                patch(
                    "edge_api_atlas.cli.run_runtime",
                    return_value=runtime(),
                ),
                redirect_stdout(StringIO()),
            ):
                status = main(
                    [
                        "probe",
                        "--json",
                        str(root / "atlas.json"),
                        "--html",
                        str(root / "atlas.html"),
                        "--markdown",
                        str(root / "atlas.md"),
                    ]
                )
            self.assertEqual(status, 0)
            self.assertEqual(
                json.loads((root / "atlas.json").read_text())["schemaVersion"],
                "1.0",
            )
            self.assertIn("<!doctype html>", (root / "atlas.html").read_text())
            self.assertIn("# Edge API Atlas 中文报告", (root / "atlas.md").read_text())

    def test_probe_strict_fails_on_failed_behavior(self) -> None:
        with (
            patch(
                "edge_api_atlas.cli.discover_runtimes",
                return_value=(RuntimeSpec("node", "/bin/node"),),
            ),
            patch(
                "edge_api_atlas.cli.run_runtime",
                return_value=runtime(probes=(probe(status="fail"),)),
            ),
            redirect_stdout(StringIO()),
        ):
            status = main(["probe", "--strict"])
        self.assertEqual(status, 1)

    def test_probe_rejects_nonpositive_timeout(self) -> None:
        error = StringIO()
        with redirect_stderr(error):
            status = main(["probe", "--timeout", "0"])
        self.assertEqual(status, 2)
        self.assertIn("必须大于 0", error.getvalue())

    def test_probe_reports_no_installed_runtime(self) -> None:
        with (
            patch("edge_api_atlas.cli.discover_runtimes", return_value=()),
            redirect_stderr(StringIO()),
        ):
            status = main(["probe"])
        self.assertEqual(status, 2)

    def test_compare_strict_detects_regression(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            before_path = Path(directory) / "before.json"
            after_path = Path(directory) / "after.json"
            save_atlas(before_path, atlas(runtime(probes=(probe(status="pass"),))))
            save_atlas(after_path, atlas(runtime(probes=(probe(status="fail"),))))
            output = StringIO()
            with redirect_stdout(output):
                status = main(
                    ["compare", str(before_path), str(after_path), "--strict"]
                )
        self.assertEqual(status, 1)
        self.assertIn("退化项", output.getvalue())

    def test_compare_invalid_file_returns_usage_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.json"
            invalid.write_text("{}")
            error = StringIO()
            with redirect_stderr(error):
                status = main(["compare", str(invalid), str(invalid)])
        self.assertEqual(status, 2)
        self.assertIn("无法加载报告", error.getvalue())

    def test_help_is_chinese_first(self) -> None:
        output = StringIO()
        with self.assertRaises(SystemExit) as exit_info, redirect_stdout(output):
            main(["probe", "--help"])
        self.assertEqual(exit_info.exception.code, 0)
        self.assertIn("执行无网络行为探针", output.getvalue())
        self.assertIn("每个运行时的超时秒数", output.getvalue())

    def test_unknown_argument_error_is_chinese(self) -> None:
        error = StringIO()
        with self.assertRaises(SystemExit) as exit_info, redirect_stderr(error):
            main(["runtimes", "--unknown-option"])
        self.assertEqual(exit_info.exception.code, 2)
        self.assertIn("无法识别的参数", error.getvalue())


if __name__ == "__main__":
    unittest.main()
