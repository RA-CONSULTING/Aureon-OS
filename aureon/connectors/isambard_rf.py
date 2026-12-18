"""Aureon-OS connector for Isambard-AI (BriCS) C/X-band RF falsification campaigns.

Follows the aureon.connectors.base fail-closed contract: constructs without SSH
credentials or live cluster connectivity, never raises on missing config, and
returns structured ConnectorStatus / ConnectorResult objects naming exact blockers.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aureon.connectors.base import ConnectorResult, ConnectorStatus


@dataclass(frozen=True)
class IsambardRFConfig:
    host_alias: str = "u6aei.aip2.isambard"
    account: str = "brics.u6aei"
    partition: str = "workq"
    remote_repo: str = "/projects/u6aei/Aureon-OS"
    remote_venv: str = "/projects/u6aei/venvs/rf-bench"
    remote_work_root: str = "/projects/u6aei/rf-cx-search"
    connect_timeout_s: int = 20


class IsambardRFConnector:
    """Fail-closed SSH + Slurm connector driving hnc_rf_benchmark on Isambard-AI."""

    name: str = "isambard_rf"

    def __init__(self, config: IsambardRFConfig | None = None) -> None:
        self.config = config or IsambardRFConfig()

    def _ssh_binary(self) -> str | None:
        return shutil.which("ssh")

    def _run_remote(self, remote_script: str, *, timeout_s: int = 120) -> subprocess.CompletedProcess[str]:
        ssh_bin = self._ssh_binary()
        if not ssh_bin:
            raise FileNotFoundError("ssh binary not found on PATH")
        clean_script = remote_script.replace("\r\n", "\n")
        return subprocess.run(
            [
                ssh_bin,
                "-T",
                "-o",
                "BatchMode=yes",
                "-o",
                f"ConnectTimeout={self.config.connect_timeout_s}",
                self.config.host_alias,
                "tr -d '\\r' | bash -s",
            ],
            input=clean_script,
            text=True,
            capture_output=True,
            timeout=timeout_s,
            check=False,
        )

    def status(self) -> ConnectorStatus:
        """Check Clifton SSH reachability and active Slurm account on Isambard-AI."""
        if self._ssh_binary() is None:
            return ConnectorStatus.blocked(
                "ssh binary not found on PATH; install OpenSSH client and run clifton auth"
            )
        try:
            proc = self._run_remote(
                f"hostname && whoami && test -d {self.config.remote_repo} && test -x {self.config.remote_venv}/bin/python",
                timeout_s=30,
            )
        except subprocess.TimeoutExpired:
            return ConnectorStatus.blocked(
                f"SSH timed out connecting to {self.config.host_alias}; check network and clifton auth"
            )
        except Exception as exc:
            return ConnectorStatus.blocked(f"SSH error: {exc}")

        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip().splitlines()[:2]
            return ConnectorStatus.blocked(
                f"Isambard {self.config.host_alias} unavailable: {' | '.join(detail) or 'exit ' + str(proc.returncode)}"
            )
        return ConnectorStatus.ready(source=f"ssh:{self.config.host_alias} ({self.config.account})")

    def queue_status(self) -> ConnectorResult:
        """Inspect active Slurm jobs on Isambard for the authenticated user."""
        st = self.status()
        if not st.available:
            return ConnectorResult.from_status(st)
        proc = self._run_remote("squeue -u $(whoami) -o '%i|%j|%T|%M|%l|%D|%R' -h", timeout_s=30)
        if proc.returncode != 0:
            return ConnectorResult.from_status(
                ConnectorStatus.blocked(f"squeue failed: {proc.stderr.strip()}")
            )
        jobs: list[dict[str, str]] = []
        for line in proc.stdout.splitlines():
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 7:
                jobs.append(
                    {
                        "job_id": parts[0],
                        "name": parts[1],
                        "state": parts[2],
                        "elapsed": parts[3],
                        "time_limit": parts[4],
                        "nodes": parts[5],
                        "reason_or_nodelist": parts[6],
                    }
                )
        return ConnectorResult.ok(jobs, source=st.source)

    def submit_cx_survey_array(
        self,
        *,
        manifest_remote_path: str,
        shard_count: int,
        concurrency: int = 8,
        output_subdir: str = "runs/cx_sweep",
        max_cadences_per_shard: int | None = None,
    ) -> ConnectorResult:
        """Submit a sharded C/X-band falsification Slurm array job to Isambard-AI."""
        st = self.status()
        if not st.available:
            return ConnectorResult.from_status(st)
        if shard_count < 1:
            return ConnectorResult.from_status(
                ConnectorStatus.blocked("shard_count must be >= 1")
            )
        max_idx = shard_count - 1
        out_root = f"{self.config.remote_work_root}/{output_subdir}"
        extra_env = (
            f"RF_MAX_CADENCES={int(max_cadences_per_shard)}"
            if max_cadences_per_shard is not None
            else ""
        )
        cmd = (
            f"set -euo pipefail\n"
            f"mkdir -p {out_root} {self.config.remote_work_root}/logs\n"
            f"sbatch --parsable "
            f"--account={self.config.account} "
            f"--partition={self.config.partition} "
            f"--array=0-{max_idx}%{max(1, concurrency)} "
            f"--export=ALL,RF_REPO={self.config.remote_repo},"
            f"RF_VENV={self.config.remote_venv},"
            f"RF_MANIFEST={manifest_remote_path},"
            f"RF_OUTPUT_ROOT={out_root},"
            f"RF_SHARED_CACHE={self.config.remote_work_root}/cache"
            f"{(',' + extra_env) if extra_env else ''} "
            f"{self.config.remote_repo}/scripts/isambard/rf_cx_survey_array.sbatch\n"
        )
        proc = self._run_remote(cmd, timeout_s=60)
        if proc.returncode != 0:
            return ConnectorResult.from_status(
                ConnectorStatus.blocked(f"sbatch failed: {(proc.stderr or proc.stdout).strip()}")
            )
        job_id = proc.stdout.strip().splitlines()[-1]
        return ConnectorResult.ok(
            {
                "job_id": job_id,
                "account": self.config.account,
                "partition": self.config.partition,
                "array": f"0-{max_idx}%{max(1, concurrency)}",
                "output_root": out_root,
            },
            source=st.source,
        )

    def fetch_campaign_summary(self, output_subdir: str = "runs/cx_sweep") -> ConnectorResult:
        """Aggregate shard receipts remotely on Isambard and return parsed summary JSON."""
        st = self.status()
        if not st.available:
            return ConnectorResult.from_status(st)
        out_root = f"{self.config.remote_work_root}/{output_subdir}"
        summary_file = f"{out_root}/campaign_summary.json"
        cmd = (
            f"set -euo pipefail\n"
            f"cd {self.config.remote_repo}\n"
            f"AUREON_ALLOW_SIMULATED_FEED=0 PYTHONPATH={self.config.remote_repo} "
            f"{self.config.remote_venv}/bin/python -m hnc_rf_benchmark.catalog_sharding aggregate "
            f"--output-root {out_root} --summary-out {summary_file}\n"
        )
        proc = self._run_remote(cmd, timeout_s=90)
        if proc.returncode != 0:
            return ConnectorResult.from_status(
                ConnectorStatus.blocked(f"aggregate failed: {(proc.stderr or proc.stdout).strip()}")
            )
        try:
            payload: dict[str, Any] = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            return ConnectorResult.from_status(
                ConnectorStatus.blocked(f"invalid summary JSON: {exc}")
            )
        return ConnectorResult.ok(payload, source=st.source)


def default_summary_path(repo_root: Path | None = None) -> Path:
    root = repo_root or Path(__file__).resolve().parents[2]
    return root / "state" / "isambard_rf_campaign_summary.json"


__all__ = ["IsambardRFConfig", "IsambardRFConnector", "default_summary_path"]
