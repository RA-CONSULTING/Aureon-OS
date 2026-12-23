"""Canonical master launcher: inventory, gates, and a fresh-clone smoke."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from aureon.launch.master import (
    LOCAL_FUSION_TOKEN,
    PAPER_LOCK,
    Component,
    Runner,
    Spawn,
    build_inventory,
    execute,
    format_report,
    missing_exchange_credential,
    organ_command,
    paper_env,
    project_python,
    parse_args,
    parse_compose,
    repo_root,
)

_EXCHANGE_KEYS = (
    "KRAKEN_API_KEY",
    "KRAKEN_API_SECRET",
    "BINANCE_API_KEY",
    "BINANCE_API_SECRET",
    "ALPACA_API_KEY",
    "ALPACA_SECRET_KEY",
    "CAPITAL_API_KEY",
    "CAPITAL_IDENTIFIER",
    "CAPITAL_PASSWORD",
)


@pytest.fixture(autouse=True)
def isolate_private_env_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Paper-mode tests must not read the operator's home or checkout env files."""

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("AUREON_ENV_FILE", raising=False)
    monkeypatch.delenv("DOTENV_PATH", raising=False)
    checkout = Path(__file__).resolve().parents[1]
    hidden = {
        (checkout / ".env").resolve(),
        (checkout / "aureon_radar" / ".env").resolve(),
    }
    import aureon.autonomous.autonomy_mode as autonomy
    import aureon.launch.master as master

    original_master = master.dotenv_values
    original_autonomy = autonomy._dotenv_values

    def hidden_master(path: Path) -> dict[str, str]:
        try:
            if Path(path).resolve() in hidden:
                return {}
        except OSError:
            return {}
        return original_master(path)

    def hidden_autonomy(path: Path) -> dict[str, str]:
        try:
            if Path(path).resolve() in hidden:
                return {}
        except OSError:
            return {}
        return original_autonomy(path)

    monkeypatch.setattr(master, "dotenv_values", hidden_master)
    monkeypatch.setattr(autonomy, "_dotenv_values", hidden_autonomy)


def _clear_trading_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in _EXCHANGE_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("AUREON_AUTONOMY_MODE", raising=False)
    monkeypatch.delenv("AUREON_SELF_REPAIR_KILL", raising=False)
    monkeypatch.delenv("AUREON_CODE_AUTO_APPROVE", raising=False)


ROOT = Path(__file__).resolve().parents[1]


class FakeRunner(Runner):
    def __init__(self, repo: Path) -> None:
        super().__init__(repo)
        self.http_wait = 0
        self.docker = (False, "docker not installed")
        self.http: dict[str, bool] = {}
        self.pong = False
        self.ports: set[int] = set()
        self.ollama = False
        self.stopped: list[int] = []
        self.stopped_compose: list[str] = []
        self.installs: list[str] = []
        self._next = 4000

    def install_env(self) -> tuple[bool, str]:
        self.installs.append("env")
        return True, "fake env left unwritten"

    def install_python(self) -> tuple[bool, str]:
        self.installs.append("python")
        return True, "fake python requirements satisfied"

    def install_node(self) -> tuple[bool, str]:
        self.installs.append("node")
        return True, "fake node packages satisfied"

    def install_docker(self) -> tuple[bool, str]:
        self.installs.append("docker")
        return True, "fake docker images satisfied"

    def settle(self, seconds: float) -> None:
        return None

    def docker_ready(self) -> tuple[bool, str]:
        return self.docker

    def compose_up(self, compose_file: Path, services: list[str]) -> tuple[bool, str]:
        return False, "docker not installed"

    def compose_health(self, compose_file: Path, service: str) -> tuple[bool, str]:
        return False, "container not running"

    def compose_stop(self, compose_file: Path, services: list[str]) -> None:
        self.stopped_compose = list(services)

    def spawn(
        self, name: str, cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path
    ) -> tuple[int, int]:
        self._next += 1
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.spawned.append(
            Spawn(name, list(cmd), str(cwd), dict(env), str(log_path), self._next, self._next)
        )
        return self._next, self._next

    def alive(self, pid: int) -> bool:
        return any(item.pid == pid for item in self.spawned)

    def stop_pid(self, pid: int, pgid: int | None = None) -> None:
        self.stopped.append(pid)

    def http_ok(self, url: str, timeout: float = 1.5) -> bool:
        return self.http.get(url, False)

    def command_ok(self, cmd: list[str], timeout: float = 3) -> bool:
        return False

    def port_busy(self, port: int) -> bool:
        return port in self.ports

    def ollama_up(self) -> bool:
        return self.ollama

    def redis_pong(self) -> bool:
        return self.pong


@pytest.fixture
def launcher_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    state = tmp_path / "launcher-state"
    monkeypatch.setenv("AUREON_LAUNCHER_STATE", str(state))
    monkeypatch.delenv("AUREON_SELF_REPAIR_ENABLE", raising=False)
    monkeypatch.delenv("AUREON_SELF_REPAIR_KILL", raising=False)
    return state


def _run(
    argv: list[str], runner: FakeRunner, monkeypatch: pytest.MonkeyPatch | None = None
) -> tuple[int, str]:
    args = parse_args(argv)
    if monkeypatch is not None:
        pass
    from io import StringIO

    buffer = StringIO()
    old = sys.stdout
    sys.stdout = buffer
    try:
        code = execute(args, ROOT, runner)
    finally:
        sys.stdout = old
    return code, buffer.getvalue()


def test_inventory_covers_compose_organs_and_faculties() -> None:
    from aureon_fusion.flight_recorder import FACULTY_FILES
    from aureon_fusion.organ_registry import ORGAN_ORDER

    components, note = build_inventory(ROOT)
    assert note is None
    names = {component.name for component in components}
    compose = parse_compose((ROOT / "deploy" / "selfhost" / "docker-compose.yml").read_text(encoding="utf-8"))
    assert set(compose) == {
        "postgres",
        "redis",
        "error_sink",
        "api_a",
        "api_b",
        "frontend",
        "hnc_core",
        "nginx",
    }
    for service in compose:
        assert f"compose/{service}" in names
    for organ in ORGAN_ORDER:
        assert f"organ/{organ}" in names
    for faculty in FACULTY_FILES:
        assert f"faculty/{faculty['name']}" in names
    for extra in (
        "deps/env",
        "deps/python",
        "deps/node",
        "deps/docker",
        "stdio/windows",
        "seat/trading_world_v5b",
        "loop/self_repair",
        "loop/self_coder",
        "dashboards",
    ):
        assert extra in names
    by_name = {component.name: component for component in components}
    assert by_name["compose/nginx"].depends_on[-1] == "deps/docker"
    assert "deps/python" in by_name["seat/trading_world_v5b"].depends_on
    assert "deps/node" in by_name["organ/frontend_vite"].depends_on
    assert "deps/python" in by_name["organ/hnc_core"].depends_on
    assert "deps/env" in by_name["deps/python"].depends_on
    assert [component.name for component in components[:4]] == [
        "deps/env",
        "deps/python",
        "deps/node",
        "deps/docker",
    ]
    assert all(isinstance(component, Component) for component in components)


def test_desktop_extras_are_stripped_from_a_failed_requirements_retry() -> None:
    from aureon.launch.master import _without_desktop_extras

    text = _without_desktop_extras("PyAudio>=0.2.14\nrequests>=2\npycaw\n")
    assert "requests>=2" in text
    assert "skipped by launcher" in text
    assert "\nPyAudio" not in text


def test_missing_exchange_credential_starts_the_trader_in_paper(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    reason = missing_exchange_credential(ROOT)
    assert reason is not None
    assert reason.startswith("missing credential:")
    runner = FakeRunner(ROOT)
    code, output = _run(["--only", "organ/unified_market_trader"], runner)
    assert code == 0
    spawned = [item for item in runner.spawned if item.name == "organ/unified_market_trader"]
    assert len(spawned) == 1
    assert spawned[0].env["AUREON_LIVE_TRADING"] == "0"
    assert spawned[0].env["AUREON_MAY_ACT"] == "1"
    assert "organ/unified_market_trader" in output
    assert "paper/public-data (no exchange keys)" in output
    assert "live_trading_armed_by_launcher=false" in output


def test_only_stdio_does_not_spawn_or_arm(launcher_state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_trading_env(monkeypatch)
    monkeypatch.setenv("AUREON_LIVE_TRADING", "0")
    runner = FakeRunner(ROOT)
    code, output = _run(["--only", "stdio/windows"], runner)
    assert code == 0
    assert runner.spawned == []
    assert runner.installs == []
    assert "live_trading_armed_by_launcher=false" in output
    assert "trading_mode=paper/public-data (no exchange keys)" in output
    assert "autonomy_mode=full" in output
    assert "stdio/windows" in output
    assert "started" in output
    assert os.environ["AUREON_LIVE_TRADING"] == "0"


def test_child_env_stays_paper_when_the_parent_switch_is_on(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    monkeypatch.setenv("AUREON_LIVE_TRADING", "1")
    runner = FakeRunner(ROOT)
    code, output = _run(["--only", "seat/trading_world_v5b"], runner)
    assert code == 0
    assert os.environ["AUREON_LIVE_TRADING"] == "1"
    assert "live_trading_armed_by_launcher=false" in output
    assert "trading_mode=paper/public-data (no exchange keys)" in output
    assert runner.installs == ["env", "python"]
    assert len(runner.spawned) == 1
    child = runner.spawned[0]
    assert child.env["SERO_WORKSPACE"] == str(ROOT.resolve())
    assert child.env["AUREON_LIVE_TRADING"] == "0"
    assert child.env["AUREON_FUSION_ARM_LIVE"] == ""
    assert child.env["AUREON_DISABLE_REAL_ORDERS"] == "1"
    assert child.env["AUREON_MAY_ACT"] == "1"
    assert child.env["AUREON_AUTONOMY_MODE"] == "full"
    assert child.env["AUREON_FUSION_BIND"] == "127.0.0.1"
    assert child.env["AUREON_FUSION_PORT"] == "8765"
    assert child.env["AUREON_FUSION_API_TOKEN"] == LOCAL_FUSION_TOKEN
    assert child.cmd[:4] == [project_python(ROOT), "-u", "-m", "aureon_fusion.http_service"]
    assert isinstance(child.cmd, list)


def test_status_and_stop_do_not_start_new_processes(launcher_state: Path) -> None:
    runner = FakeRunner(ROOT)
    code, output = _run(["--status", "--only", "organ/hnc_core"], runner)
    assert code == 0
    assert runner.spawned == []
    assert runner.installs == []
    assert "not running" in output or "blocked" in output
    code, output = _run(["--stop"], runner)
    assert code == 0
    assert runner.spawned == []
    assert "nothing recorded" in output


def test_stop_kills_only_recorded_pids(launcher_state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import aureon.launch.master as master

    monkeypatch.setattr(master, "_process_owns_checkout", lambda *_args: True)
    monkeypatch.setattr("aureon.launch.session_scope.kill_session", lambda _state: None)
    runner = FakeRunner(ROOT)
    code, _output = _run(["--only", "seat/trading_world_v5b"], runner)
    assert code == 0
    assert len(runner.spawned) == 1
    pid = runner.spawned[0].pid
    code, output = _run(["--stop"], runner)
    assert code == 0
    assert runner.stopped == [pid]
    assert "stopped" in output


def test_status_faculty_does_not_create_a_missing_sample(
    tmp_path: Path, launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aureon.launch.master as master

    sample = tmp_path / "missing-sample.json"
    monkeypatch.setattr(
        master,
        "_faculties",
        lambda: ([{"name": "absent", "path": sample, "source_id": "unregistered"}], None),
    )
    runner = FakeRunner(ROOT)
    rows = master.status_rows(ROOT, runner, [Component("faculty/absent", "faculty", faculty="absent")])
    assert rows[0].status == "skipped"
    assert "no sample yet" in rows[0].reason
    assert not sample.exists()
    assert runner.spawned == []


def test_windows_reused_pid_is_not_reported_or_stopped(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aureon.launch.master as master

    if os.name != "nt":
        pytest.skip("Windows process identity regression")
    pid = os.getpid()
    monkeypatch.setattr("aureon.launch.session_scope.kill_session", lambda _state: None)
    state = {
        "pids": {
            "organ/mind_thought_action_hub": {
                "pid": pid,
                "pgid": pid,
                "cmd": [project_python(ROOT), "-u", "-m", "aureon_fusion.mind_hub"],
                "cwd": str(ROOT),
            }
        }
    }
    monkeypatch.setattr(master, "load_state", lambda _repo: state)
    runner = FakeRunner(ROOT)
    runner.spawned = [Spawn("other", ["not-aureon"], str(ROOT), {}, "", pid, pid)]
    rows = master.stop_rows(ROOT, runner)
    assert runner.stopped == []
    assert rows[0].status == "skipped"
    assert "foreign process record" in rows[0].reason


def test_unknown_only_exits_before_spawn(launcher_state: Path) -> None:
    runner = FakeRunner(ROOT)
    code, _output = _run(["--only", "not-a-component"], runner)
    assert code == 2
    assert runner.spawned == []


def test_live_hnc_daemon_can_commit_its_canonical_history(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aureon.launch.master as master

    _clear_trading_env(monkeypatch)
    monkeypatch.setenv("AUREON_AUDIT_MODE", "1")
    monkeypatch.setenv("AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS", "1")
    monkeypatch.setattr(master, "organ_block_reason", lambda *_args: None)
    runner = FakeRunner(ROOT)
    master.launch_organ(
        ROOT,
        {"pids": {}},
        runner,
        "organ/hnc_live_daemon",
        {"module": "aureon.core.hnc_live_daemon"},
    )
    env = runner.spawned[0].env
    assert "AUREON_AUDIT_MODE" not in env
    assert "AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS" not in env
    assert env["AUREON_LIVE_TRADING"] == "0"
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "1"


def test_frontend_identity_accepts_its_documented_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aureon.launch.master as master

    monkeypatch.setattr(master.os, "name", "nt")

    class Process:
        def cmdline(self):
            return ["node", str(tmp_path / "frontend/node_modules/vite/bin/vite.js")]

        def cwd(self):
            return str(tmp_path / "frontend")

    import psutil

    monkeypatch.setattr(psutil, "Process", lambda _pid: Process())
    info = {
        "repo": str(tmp_path),
        "cwd": str(tmp_path / "frontend"),
        "cmd": ["node", str(tmp_path / "frontend/node_modules/vite/bin/vite.js")],
    }
    assert master._process_owns_checkout(tmp_path, "organ/frontend_vite", 1234, info) is True



def test_local_env_overlay_and_aliases_reach_a_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aureon.launch.master as master

    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.delenv("AUREON_ENV_FILE", raising=False)
    monkeypatch.delenv("DOTENV_PATH", raising=False)
    (tmp_path / ".env").write_text("ROOT_SETTING=root\n", encoding="utf-8")
    (tmp_path / ".env.local").write_text(
        "LOCAL_SETTING=local\nALPACA_API_KEY=alias-test-key\nALPACA_SECRET_KEY=alias-test-secret\n",
        encoding="utf-8",
    )
    (tmp_path / ".env.production").write_text("ROOT_SETTING=production\n", encoding="utf-8")
    env = master.paper_env({"AUREON_LIVE_TRADING": "0"}, tmp_path)
    assert env["ROOT_SETTING"] == "root"
    assert env["LOCAL_SETTING"] == "local"
    assert env["APCA_API_KEY_ID"] == "alias-test-key"
    assert env["APCA_API_SECRET_KEY"] == "alias-test-secret"
    assert "LOCAL_SETTING" not in os.environ
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "1"


def test_live_suite_starts_without_creating_the_release_flag(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    flag = ROOT / "aureon_fusion" / "state" / "capital_release.flag"
    existed = flag.exists()
    runner = FakeRunner(ROOT)
    code, output = _run(["--only", "aureon_radar_suite,orca_unified_kill_chain"], runner)
    assert code == 0
    names = {item.name for item in runner.spawned}
    assert "organ/aureon_radar_suite" in names
    assert "organ/orca_unified_kill_chain" in names
    assert "does not arm live trading" not in output
    assert "does not read the live-trading switch" not in output
    assert flag.exists() is existed
    assert "trading_mode=paper/public-data (no exchange keys)" in output


def test_ignored_live_flag_does_not_change_the_environment(
    launcher_state: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("AUREON_LIVE_TRADING", "0")
    runner = FakeRunner(ROOT)
    code, _output = _run(["--only", "stdio/windows", "--live"], runner)
    assert code == 0
    assert os.environ["AUREON_LIVE_TRADING"] == "0"
    assert runner.spawned == []


def test_organ_command_is_a_list_and_supervisor_is_not_forced_dry_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_trading_env(monkeypatch)
    command = organ_command(ROOT, "hnc_core", {"module": "aureon_fusion.hnc_core", "args": ["run"]})
    assert command == [project_python(ROOT), "-u", "-m", "aureon_fusion.hnc_core", "run"]
    supervisor = organ_command(
        ROOT, "unity_supervisor", {"module": "aureon_fusion.unity_supervisor", "args": []}
    )
    assert "--dry-run" not in supervisor
    env = paper_env(
        {"AUREON_LIVE_TRADING": "1", "PYTHONPATH": "", "SERO_WORKSPACE": "/tmp/other-checkout"},
        ROOT,
    )
    assert env["AUREON_LIVE_TRADING"] == "0"
    assert env["AUREON_MAY_ACT"] == "1"
    assert env["SERO_WORKSPACE"] == str(ROOT.resolve())
    assert PAPER_LOCK["AUREON_LIVE_TRADING"] == "0"


def test_exchange_keys_arm_the_child_without_placing_an_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    (tmp_path / ".env").write_text(
        "KRAKEN_API_KEY=local-test-key\nKRAKEN_API_SECRET=local-test-secret\n",
        encoding="utf-8",
    )
    env = paper_env({"PYTHONPATH": ""}, tmp_path)
    assert env["AUREON_LIVE_TRADING"] == "1"
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "0"
    assert env["AUREON_DRY_RUN"] == "0"
    assert env["AUREON_MAY_ACT"] == "1"
    assert env["AUREON_ORDER_INTENT_PUBLISH"] == "1"
    from aureon.launch.master import boot_decision

    label, armed = boot_decision(tmp_path, env)
    text = format_report([], "full", trading_mode=label, armed=armed)
    assert armed is True
    assert "live_trading_armed_by_launcher=true" in text
    assert "trading_mode=live (exchange keys present)" in text
    assert "local-test-secret" not in text
    assert "local-test-key" not in text


def test_radar_env_keys_override_disable_flags_when_root_env_is_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    (tmp_path / ".env").write_text(
        "KRAKEN_API_KEY=\nKRAKEN_API_SECRET=\n" "AUREON_DISABLE_REAL_ORDERS=1\nAUREON_DRY_RUN=1\nDRY_RUN=1\n",
        encoding="utf-8",
    )
    radar = tmp_path / "aureon_radar"
    radar.mkdir()
    (radar / ".env").write_text(
        "KRAKEN_API_KEY=local-test-key\nKRAKEN_API_SECRET=local-test-secret\n",
        encoding="utf-8",
    )
    env = paper_env(
        {
            "PYTHONPATH": "",
            "AUREON_DISABLE_REAL_ORDERS": "1",
            "AUREON_DRY_RUN": "1",
            "DRY_RUN": "1",
        },
        tmp_path,
    )
    assert env["AUREON_LIVE_TRADING"] == "1"
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "0"
    assert env["AUREON_DRY_RUN"] == "0"
    assert env["DRY_RUN"] == "0"
    assert "local-test-secret" not in (tmp_path / ".env").read_text(encoding="utf-8")


def test_inherited_shell_keys_override_disable_flags_when_root_env_is_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    (tmp_path / ".env").write_text(
        "KRAKEN_API_KEY=\nKRAKEN_API_SECRET=\n" "AUREON_DISABLE_REAL_ORDERS=1\nAUREON_DRY_RUN=1\nDRY_RUN=1\n",
        encoding="utf-8",
    )
    env = paper_env(
        {
            "PYTHONPATH": "",
            "KRAKEN_API_KEY": "local-test-key",
            "KRAKEN_API_SECRET": "local-test-secret",
            "AUREON_DISABLE_REAL_ORDERS": "1",
            "AUREON_DRY_RUN": "1",
            "DRY_RUN": "1",
        },
        tmp_path,
    )
    assert env["AUREON_LIVE_TRADING"] == "1"
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "0"
    assert env["AUREON_DRY_RUN"] == "0"
    assert env["DRY_RUN"] == "0"


def test_kill_file_does_not_force_a_keyed_child_onto_paper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_trading_env(monkeypatch)
    monkeypatch.setenv("AUREON_SELF_REPAIR_KILL", "1")
    (tmp_path / ".env").write_text(
        "KRAKEN_API_KEY=local-test-key\nKRAKEN_API_SECRET=local-test-secret\n",
        encoding="utf-8",
    )
    kill = tmp_path / "state" / "SELF_REPAIR_KILL"
    kill.parent.mkdir()
    kill.write_text("stop\n", encoding="utf-8")
    env = paper_env({"PYTHONPATH": ""}, tmp_path)
    assert env["AUREON_LIVE_TRADING"] == "1"
    assert env["AUREON_MAY_ACT"] == "1"
    assert env["AUREON_DISABLE_REAL_ORDERS"] == "0"


def test_self_repair_respects_enable_gate(launcher_state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUREON_SELF_REPAIR_ENABLE", raising=False)
    runner = FakeRunner(ROOT)
    code, output = _run(["--only", "self_repair"], runner)
    assert code == 0
    assert "loop/self_repair" in output
    assert "blocked" in output
    assert "does not enable it" in output
    monkeypatch.setenv("AUREON_AUTONOMY_MODE", "full")
    code, output = _run(["--only", "self_coder"], runner)
    assert code == 0
    assert "autonomy=full" in output
    assert "does not invent a goal" in output


def test_wrappers_delegate_and_do_not_arm_live() -> None:
    wrapper_paths = [
        ROOT / "scripts" / "launch" / "aureon-master.sh",
        ROOT / "scripts" / "launch" / "aureon-master.ps1",
        ROOT / "scripts" / "launch" / "aureon-master.bat",
        ROOT / "aureon_radar" / "launch_all.bat",
        ROOT / "aureon_radar" / "launch_all_fixed.bat",
        ROOT / "aureon_radar" / "start_radar.bat",
        ROOT / "aureon_radar" / "start_radar.sh",
    ]
    for path in wrapper_paths:
        text = path.read_text(encoding="utf-8")
        assert "aureon.launch.master" in text
        lowered = text.casefold()
        assert "capital.com" not in lowered
        assert "live=1" not in lowered
        assert ".env.example" not in lowered
    historical = (ROOT / "aureon" / "autonomous" / "aureon_master_launcher.py").read_text(encoding="utf-8")
    assert "from aureon.launch.master import main as canonical" in historical
    source = (ROOT / "aureon" / "launch" / "master.py").read_text(encoding="utf-8")
    assert "capital_release.flag" in source
    assert "place_order" not in source


def test_report_table_has_the_health_columns() -> None:
    from aureon.launch.master import Row

    text = format_report([Row("stdio/windows", "started", "ok", "posix streams usable")], "full")
    assert "AUREON MASTER LAUNCHER" in text
    assert "live_trading_armed_by_launcher=false" in text
    assert "trading_mode=paper/public-data (no exchange keys)" in text
    assert "order" in text and "name" in text and "status" in text and "health" in text and "reason" in text
    assert "stdio/windows" in text
    assert "started=1 blocked=0 total=1" in text


def _kill_group(pgid: int) -> None:
    import signal

    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError, OSError):
            return


@pytest.mark.timeout(1600)
def test_fresh_clone_smoke_prints_the_health_table(tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    cloned = subprocess.run(
        ["git", "clone", "--no-hardlinks", "--shared", str(ROOT), str(clone)],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if cloned.returncode != 0:
        pytest.fail(cloned.stderr)
    from aureon.launch.session_scope import isolated_child_env

    # Never inherit a running launcher's session, workspace or credentials:
    # under self-repair this test is spawned by a live organ, and an inherited
    # SERO_WORKSPACE or scope made the smoke boot organs from the live folder
    # and leave them behind. Dotenv loading is off for the same reason.
    env = isolated_child_env(os.environ.copy())
    env["PYTHONPATH"] = str(clone)
    env["AUREON_LIVE_TRADING"] = "0"
    env.pop("AUREON_AUTONOMY_MODE", None)
    env.pop("AUREON_FUSION_ARM_LIVE", None)
    for key in _EXCHANGE_KEYS:
        env.pop(key, None)
    launcher = subprocess.Popen(
        [sys.executable, "-m", "aureon.launch.master"],
        cwd=clone,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = launcher.communicate(timeout=1500)
    except subprocess.TimeoutExpired:
        _kill_group(launcher.pid)
        stdout, stderr = launcher.communicate()
    proc = subprocess.CompletedProcess(launcher.args, launcher.returncode, stdout, stderr)
    try:
        assert proc.returncode == 0, proc.stderr
        assert "live_trading_armed_by_launcher=false" in proc.stdout
        assert "trading_mode=paper/public-data (no exchange keys)" in proc.stdout
        assert "deps/python" in proc.stdout
        assert "deps/node" in proc.stdout
        assert "deps/docker" in proc.stdout
        assert "compose/postgres" in proc.stdout
        assert "seat/trading_world_v5b" in proc.stdout
        assert "organ/queen_mind" in proc.stdout
        assert "organ/unity_supervisor" in proc.stdout
        assert "organ/_temporal_refresh_loop" in proc.stdout
        assert "loop/self_repair" in proc.stdout
        assert "started=" in proc.stdout
        report = tmp_path / "health-table.txt"
        report.write_text(proc.stdout, encoding="utf-8")
        mirror = tmp_path / "aureon-launcher-smoke.txt"
        mirror.write_text(proc.stdout, encoding="utf-8")
    finally:
        subprocess.run(
            [sys.executable, "-m", "aureon.launch.master", "--stop"],
            cwd=clone,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        # Backstop: nothing the smoke started may outlive the test.
        _kill_group(launcher.pid)


def test_runner_alive_checks_current_pid_without_tasklist(monkeypatch: pytest.MonkeyPatch) -> None:
    import aureon.launch.master as master

    def _forbid_subprocess(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Runner.alive() must not spawn tasklist.exe")

    monkeypatch.setattr(master.subprocess, "run", _forbid_subprocess)
    runner = master.Runner(ROOT)
    assert runner.alive(os.getpid()) is True
    assert runner.alive(0) is False
    assert runner.alive(-1) is False
    assert runner.alive(99999999) is False
