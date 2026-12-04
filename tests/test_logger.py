import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LOGGER = Path(__file__).resolve().parents[1] / "software/logger.py"
spec = importlib.util.spec_from_file_location("logger", LOGGER)
logger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logger)


class EvidenceTest(unittest.TestCase):
    def test_replay_and_witness(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "segment.jsonl"
            cmd = [sys.executable, str(LOGGER), "record", str(path), "--batch", "B",
                   "--kiln", "K", "--demo", "--interval", "0.05", "--count", "3"]
            subprocess.run(cmd, check=True, capture_output=True)
            rows = list(logger.verified(path))
            self.assertEqual(len(rows), 3)
            self.assertIn("core_below_450", rows[0]["flags"])
            self.assertNotIn("core_below_450", rows[1]["flags"])
            self.assertTrue(all(r["source"] == "synthetic" for r in rows))
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            head = rows[-1]["record_hash"]
            lines = path.read_text().splitlines(keepends=True)
            path.write_text("".join(lines[:-1]))
            with self.assertRaises(ValueError):
                list(logger.verified(path, head))
            changed = json.loads(lines[0])
            changed["scale_kg"] = 22
            path.write_text(json.dumps(changed) + "\n" + "".join(lines[1:]))
            with self.assertRaises(ValueError):
                list(logger.verified(path, head))


if __name__ == "__main__":
    unittest.main()
