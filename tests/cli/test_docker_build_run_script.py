from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "docker-build-run.sh"
DOCKERFILE = ROOT / "Dockerfile"


class DockerfileTests(unittest.TestCase):
    def test_dependency_layer_skips_installing_local_project(self) -> None:
        dockerfile = DOCKERFILE.read_text(encoding="utf-8")

        self.assertIn(
            "uv sync --frozen --no-dev --no-install-project",
            dockerfile,
        )
        self.assertIn("--mount=type=cache,target=/root/.cache/uv", dockerfile)
        self.assertIn("UV_HTTP_TIMEOUT=30", dockerfile)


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

    def test_builds_and_starts_compose_stack_without_printing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = temp / ".env"
            secrets = {
                "DEEPSEEK_API_KEY": "deepseek-secret",
                "AMAP_KEY": "amap-web-secret",
                "TAVILY_API_KEY": "tavily-secret",
                "MODEL_SCOPE_API_KEY": "modelscope-secret",
            }
            env_file.write_text(
                "SMARTTRIP_MODE=real\n"
                + "".join(f"{name}={value}\n" for name, value in secrets.items()),
                encoding="utf-8",
            )
            qdrant_env_file = self._write_qdrant_env(temp)
            completed = self._run_script(temp, env_file, qdrant_env_file)
            calls = (temp / "docker-calls.log").read_text(encoding="utf-8")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(
            f"compose --project-directory {ROOT} --env-file {env_file} "
            "up -d --build qdrant backend frontend",
            calls,
        )
        self.assertIn("ports web=8080 api=8000", calls)
        self.assertIn("http://127.0.0.1:8080", completed.stdout)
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
                "TAVILY_API_KEY=tavily-secret\n"
                "MODEL_SCOPE_API_KEY=modelscope-secret\n"
                f"UNRELATED=$(touch {marker})\n",
                encoding="utf-8",
            )
            qdrant_env_file = self._write_qdrant_env(temp)
            completed = self._run_script(temp, env_file, qdrant_env_file)
            marker_exists = marker.exists()

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(marker_exists)

    def test_retries_compose_after_a_transient_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = temp / ".env"
            env_file.write_text(
                "DEEPSEEK_API_KEY=deepseek-secret\n"
                "AMAP_KEY=amap-web-secret\n"
                "TAVILY_API_KEY=tavily-secret\n"
                "MODEL_SCOPE_API_KEY=modelscope-secret\n",
                encoding="utf-8",
            )
            qdrant_env_file = self._write_qdrant_env(temp)
            completed = self._run_script(
                temp,
                env_file,
                qdrant_env_file,
                docker_failures_before_success=1,
            )
            calls = (temp / "docker-calls.log").read_text(encoding="utf-8")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(calls.count("compose --project-directory"), 2)
        self.assertIn("第 2/3 次", completed.stderr)

    def test_stops_after_three_compose_failures(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = temp / ".env"
            env_file.write_text(
                "DEEPSEEK_API_KEY=deepseek-secret\n"
                "AMAP_KEY=amap-web-secret\n"
                "TAVILY_API_KEY=tavily-secret\n"
                "MODEL_SCOPE_API_KEY=modelscope-secret\n",
                encoding="utf-8",
            )
            qdrant_env_file = self._write_qdrant_env(temp)
            completed = self._run_script(
                temp,
                env_file,
                qdrant_env_file,
                docker_failures_before_success=3,
            )
            calls = (temp / "docker-calls.log").read_text(encoding="utf-8")

        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual(calls.count("compose --project-directory"), 3)
        self.assertIn("连续失败 3 次", completed.stderr)

    def _run_script(
        self,
        temp: Path,
        env_file: Path,
        qdrant_env_file: Path | None = None,
        docker_failures_before_success: int = 0,
    ) -> subprocess.CompletedProcess[str]:
        bin_dir = temp / "bin"
        bin_dir.mkdir()
        docker = bin_dir / "docker"
        docker.write_text(
            "#!/usr/bin/env bash\n"
            "printf '%s\\n' \"$*\" >> \"$DOCKER_CALLS_LOG\"\n"
            "printf 'ports web=%s api=%s\\n' \"$SMARTTRIP_WEB_PORT\" "
            "\"${SMARTTRIP_API_PORT:-8000}\" >> \"$DOCKER_CALLS_LOG\"\n"
            "count_file=\"${DOCKER_CALLS_LOG}.count\"\n"
            "count=$(cat \"$count_file\" 2>/dev/null || printf '0')\n"
            "count=$((count + 1))\n"
            "printf '%s' \"$count\" > \"$count_file\"\n"
            "if (( count <= ${DOCKER_FAILURES_BEFORE_SUCCESS:-0} )); then exit 1; fi\n"
            "exit 0\n",
            encoding="utf-8",
        )
        docker.chmod(0o755)
        sleep = bin_dir / "sleep"
        sleep.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        sleep.chmod(0o755)
        environment = os.environ.copy()
        environment.update(
            {
                "PATH": f"{bin_dir}:{environment['PATH']}",
                "DOCKER_CALLS_LOG": str(temp / "docker-calls.log"),
                "DOCKER_FAILURES_BEFORE_SUCCESS": str(docker_failures_before_success),
                "SMARTTRIP_ENV_FILE": str(env_file),
                "SMARTTRIP_QDRANT_ENV_FILE": str(qdrant_env_file or temp / ".env.qdrant"),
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

    @staticmethod
    def _write_qdrant_env(temp: Path) -> Path:
        path = temp / ".env.qdrant"
        path.write_text(
            "QDRANT__SERVICE__API_KEY=qdrant-secret\n"
            "QDRANT_API_KEY=qdrant-secret\n",
            encoding="utf-8",
        )
        return path


if __name__ == "__main__":
    unittest.main()
