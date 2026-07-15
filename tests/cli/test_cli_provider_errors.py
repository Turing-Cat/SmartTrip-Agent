from __future__ import annotations

import os
import subprocess
import sys
import unittest


class CliProviderErrorTests(unittest.TestCase):
    def test_deepseek_provider_without_key_fails_without_traceback(self) -> None:
        env = os.environ.copy()
        env.pop("DEEPSEEK_API_KEY", None)
        env["SMARTTRIP_SKIP_DOTENV"] = "1"

        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--provider", "deepseek"],
            capture_output=True,
            text=True,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("DEEPSEEK_API_KEY", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_amap_travel_data_without_key_fails_without_traceback(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--travel-data", "amap"],
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("AMAP_KEY", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
