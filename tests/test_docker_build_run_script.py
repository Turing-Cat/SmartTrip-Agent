from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "docker-build-run.sh"


class DockerBuildRunScriptTests(unittest.TestCase):
    def test_missing_required_key_stops_before_docker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = temp / ".env"
            env_file.write_text("SMARTTRIP_MODE=real\n", encoding="utf-8")
            completed = self._run_script(temp, env_file)
            docker_was_called = (temp / "docker-calls.log").exists()

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("DEEPSEEK_API_KEY", completed.stderr)
        self.assertFalse(docker_was_called)

    def test_builds_replaces_and_runs_without_printing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = temp / ".env"
            secrets = {
                "DEEPSEEK_API_KEY": "deepseek-secret",
                "AMAP_KEY": "amap-web-secret",
                "VITE_AMAP_MAP_KEY": "amap-browser-public-key",
                "AMAP_JS_SECURITY_CODE": "amap-js-secret",
            }
            env_file.write_text(
                "SMARTTRIP_MODE=real\n"
                + "".join(f"{name}={value}\n" for name, value in secrets.items()),
                encoding="utf-8",
            )
            completed = self._run_script(temp, env_file, container_exists=True)
            calls = (temp / "docker-calls.log").read_text(encoding="utf-8")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("build --build-arg AMAP_BROWSER_ID=amap-browser-public-key", calls)
        self.assertIn("rm -f smarttrip-agent", calls)
        self.assertIn("run -d --name smarttrip-agent", calls)
        self.assertIn(f"--env-file {env_file}", calls)
        self.assertIn("http://127.0.0.1:8000", completed.stdout)
        for secret in secrets.values():
            self.assertNotIn(secret, completed.stdout + completed.stderr)

    def test_env_file_is_read_as_data_and_not_executed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            marker = temp / "should-not-exist"
            env_file = temp / ".env"
            env_file.write_text(
                "DEEPSEEK_API_KEY=deepseek-secret\n"
                "AMAP_KEY=amap-web-secret\n"
                "VITE_AMAP_MAP_KEY=amap-browser-key\n"
                "AMAP_JS_SECURITY_CODE=amap-js-secret\n"
                f"UNRELATED=$(touch {marker})\n",
                encoding="utf-8",
            )
            completed = self._run_script(temp, env_file)
            marker_exists = marker.exists()

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(marker_exists)

    def _run_script(
        self,
        temp: Path,
        env_file: Path,
        *,
        container_exists: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        bin_dir = temp / "bin"
        bin_dir.mkdir()
        docker = bin_dir / "docker"
        docker.write_text(
            "#!/usr/bin/env bash\n"
            "printf '%s\\n' \"$*\" >> \"$DOCKER_CALLS_LOG\"\n"
            "if [[ \"$1 $2\" == \"container inspect\" ]]; then\n"
            f"  exit {0 if container_exists else 1}\n"
            "fi\n"
            "if [[ \"$1\" == \"run\" ]]; then printf 'fake-container-id\\n'; fi\n",
            encoding="utf-8",
        )
        docker.chmod(0o755)
        environment = os.environ.copy()
        environment.update(
            {
                "PATH": f"{bin_dir}:{environment['PATH']}",
                "DOCKER_CALLS_LOG": str(temp / "docker-calls.log"),
                "SMARTTRIP_ENV_FILE": str(env_file),
            }
        )
        return subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=ROOT,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )


if __name__ == "__main__":
    unittest.main()
