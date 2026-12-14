from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runner  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "LAB_DIR", tmp_path)
    monkeypatch.setattr(runner, "AUTH_LOG", tmp_path / "auth.log")
    monkeypatch.setattr(runner, "SSH_CONFIG", tmp_path / "sshd_config")
    monkeypatch.setattr(runner, "HOST_KEY", tmp_path / "ssh_host_ed25519_key")
    monkeypatch.setattr(runner, "_ensure_host_key", lambda: None)
    with TestClient(runner.app) as test_client:
        yield test_client


def test_runner_exposes_only_documented_commands(client):
    response = client.get("/commands")
    assert response.status_code == 200
    commands = {item["command"] for item in response.json()}
    assert "whoami" in commands
    assert "harden-ssh" in commands
    assert "reset-lab" in commands


def test_unknown_shell_command_is_rejected(client):
    response = client.post("/command", json={"command": "id; cat /etc/shadow"})
    assert response.status_code == 422


def test_extra_command_fields_are_rejected(client):
    response = client.post("/command", json={"command": "whoami", "shell": True})
    assert response.status_code == 422


def test_approved_command_uses_subprocess_without_shell(client, monkeypatch):
    calls = []

    def fake_execute(argv):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "labrunner\n", "")

    monkeypatch.setattr(runner, "_execute", fake_execute)
    response = client.post("/command", json={"command": "whoami"})
    assert response.status_code == 200
    assert response.json()["stdout"] == "labrunner\n"
    assert response.json()["exit_code"] == 0
    assert calls == [["/usr/bin/whoami"]]


def test_harden_ssh_changes_only_lab_config_and_validates(client, monkeypatch):
    calls = []

    def fake_execute(argv):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(runner, "_execute", fake_execute)
    response = client.post("/command", json={"command": "harden-ssh"})
    assert response.status_code == 200
    assert response.json()["exit_code"] == 0
    config = runner.SSH_CONFIG.read_text(encoding="utf-8")
    assert "PermitRootLogin no" in config
    assert "PasswordAuthentication no" in config
    assert calls


def test_failed_hardening_validation_rolls_back_config(client, monkeypatch):
    def fake_execute(argv):
        return subprocess.CompletedProcess(argv, 1, "", "invalid configuration")

    monkeypatch.setattr(runner, "_execute", fake_execute)
    response = client.post("/command", json={"command": "harden-ssh"})
    assert response.status_code == 200
    assert response.json()["exit_code"] == 1
    config = runner.SSH_CONFIG.read_text(encoding="utf-8")
    assert "PermitRootLogin yes" in config
    assert "PasswordAuthentication yes" in config


def test_reset_restores_initial_lab_files(client):
    runner.AUTH_LOG.write_text("modified evidence", encoding="utf-8")
    runner.SSH_CONFIG.write_text("PermitRootLogin no\n", encoding="utf-8")
    response = client.post("/command", json={"command": "reset-lab"})
    assert response.status_code == 200
    assert "Failed password" in runner.AUTH_LOG.read_text(encoding="utf-8")
    assert "PermitRootLogin yes" in runner.SSH_CONFIG.read_text(encoding="utf-8")
