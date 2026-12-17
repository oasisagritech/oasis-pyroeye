import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOFTWARE = Path(__file__).resolve().parents[1] / "software"
sys.path.insert(0, str(SOFTWARE))
spec = importlib.util.spec_from_file_location("check_run", SOFTWARE / "check_run.py")
check_run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_run)


def record(path, count=3, interval="0.5"):
    subprocess.run([sys.executable, str(SOFTWARE / "logger.py"), "record", str(path), "--batch", "B", "--kiln", "K",
                    "--demo", "--interval", interval, "--count", str(count)], check=True, capture_output=True)


class LimitsTest(unittest.TestCase):
    def test_clean_demo_segment_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "segment.jsonl"
            record(path)
            self.assertEqual(check_run.main([str(path)]), 0)

    def test_edited_segment_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "segment.jsonl"
            record(path, interval="0.05")
            path.write_text(path.read_text().replace('"scale_kg":12.5', '"scale_kg":22.5', 1))
            results = check_run.check(path)
            self.assertEqual(results[0][0], "FAIL")
            self.assertEqual(check_run.main([str(path)]), 1)


if __name__ == "__main__":
    unittest.main()
