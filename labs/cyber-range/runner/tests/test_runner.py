from __future__ import annotations

import subprocess
from pathlib import Path
import sys

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runner  # noqa: E402


@pytest.fixture
def isolated_lab(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "LAB_DIR", tmp_path)
    monkeypatch.setattr(runner, "AUTH_LOG", tmp_path / "auth.log")
    monkeypatch.setattr(runner, "SSH_CONFIG", tmp_path / "sshd_config")
    monkeypatch.setattr(runner, "HOST_KEY", tmp_path / "ssh_host_ed25519_key")
    monkeypatch.setattr(runner, "_ensure_host_key", lambda: None)
    runner.initialize_lab()
    return tmp_path


def test_runner_exposes_only_documented_commands(isolated_lab):
    commands = {item["command"] for item in runner.list_commands()}
    assert "whoami" in commands
    assert "harden-ssh" in commands
    assert "reset-lab" in commands


def test_unknown_shell_command_is_rejected(isolated_lab):
    with pytest.raises(HTTPException) as error:
        runner.run_command(runner.CommandRequest(command="id; cat /etc/shadow"))
    assert error.value.status_code == 422


def test_extra_command_fields_are_rejected():
    with pytest.raises(ValidationError):
        runner.CommandRequest.model_validate({"command": "whoami", "shell": True})


def test_approved_command_uses_subprocess_without_shell(monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, "labrunner\n", "")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    result = runner._execute(["/usr/bin/whoami"])
    assert result.stdout == "labrunner\n"
    assert calls[0][1]["shell"] is False
    assert calls[0][1]["timeout"] == 4
    assert calls[0][1]["close_fds"] is True


def test_harden_ssh_changes_only_lab_config_and_validates(isolated_lab, monkeypatch):
    calls = []

    def fake_execute(argv):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(runner, "_execute", fake_execute)
    result = runner.run_command(runner.CommandRequest(command="harden-ssh"))
    assert result["exit_code"] == 0
    config = runner.SSH_CONFIG.read_text(encoding="utf-8")
    assert "PermitRootLogin no" in config
    assert "PasswordAuthentication no" in config
    assert calls


def test_failed_hardening_validation_rolls_back_config(isolated_lab, monkeypatch):
    def fake_execute(argv):
        return subprocess.CompletedProcess(argv, 1, "", "invalid configuration")

    monkeypatch.setattr(runner, "_execute", fake_execute)
    result = runner.run_command(runner.CommandRequest(command="harden-ssh"))
    assert result["exit_code"] == 1
    config = runner.SSH_CONFIG.read_text(encoding="utf-8")
    assert "PermitRootLogin yes" in config
    assert "PasswordAuthentication yes" in config


def test_reset_restores_initial_lab_files(isolated_lab):
    runner.AUTH_LOG.write_text("modified evidence", encoding="utf-8")
    runner.SSH_CONFIG.write_text("PermitRootLogin no\n", encoding="utf-8")
    result = runner.run_command(runner.CommandRequest(command="reset-lab"))
    assert result["exit_code"] == 0
    assert "Failed password" in runner.AUTH_LOG.read_text(encoding="utf-8")
    assert "PermitRootLogin yes" in runner.SSH_CONFIG.read_text(encoding="utf-8")


def test_state_endpoint_reports_hardening_only_after_validated_change(isolated_lab, monkeypatch):
    monkeypatch.setattr(
        runner,
        "_execute",
        lambda argv: subprocess.CompletedProcess(argv, 0, "", ""),
    )
    baseline = runner.lab_state()
    assert baseline["config_valid"] is True
    assert baseline["hardened"] is False

    runner.run_command(runner.CommandRequest(command="harden-ssh"))
    hardened = runner.lab_state()
    assert hardened["config_valid"] is True
    assert hardened["hardened"] is True
    assert hardened["permit_root_login"] == "no"
    assert hardened["password_authentication"] == "no"
