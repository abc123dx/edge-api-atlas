import shutil
import unittest

from edge_api_atlas.runners import RuntimeSpec, run_runtime


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class NodeIntegrationTests(unittest.TestCase):
    def test_real_node_probe_is_valid_and_substantial(self) -> None:
        executable = shutil.which("node")
        assert executable is not None
        report = run_runtime(RuntimeSpec("node", executable))
        self.assertEqual(report.name, "node")
        self.assertGreaterEqual(len(report.probes), 20)
        self.assertEqual(report.summary["fail"], 0)

    def test_probe_ids_are_namespaced(self) -> None:
        executable = shutil.which("node")
        assert executable is not None
        report = run_runtime(RuntimeSpec("node", executable))
        self.assertTrue(
            all("." in result.probe_id for result in report.probes)
        )


if __name__ == "__main__":
    unittest.main()
