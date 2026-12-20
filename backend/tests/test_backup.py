import pytest

from netops_lab import state_store


def _profile(monkeypatch, tmp_path):
    monkeypatch.setenv("NETOPS_DB_PATH", str(tmp_path / "backup-test.sqlite3"))
    state_store.initialize_store()
    session_hash, _, _ = state_store.get_or_create_session(None)
    return session_hash


def test_backup_round_trip_is_profile_scoped_and_excludes_session_token(monkeypatch, tmp_path):
    profile = _profile(monkeypatch, tmp_path)
    state_store.set_profile_state(profile, "missions", {"xp": 120, "completed": ["one"]})
    state_store.set_profile_state(profile, "purple_team", {"completed": True})

    backup = state_store.export_profile_data(profile)
    assert backup == {
        "format": "netops-lab-profile",
        "version": 1,
        "state": {
            "missions": {"xp": 120, "completed": ["one"]},
            "purple_team": {"completed": True},
        },
    }
    assert "session" not in str(backup).lower()

    state_store.set_profile_state(profile, "missions", {"xp": 0})
    assert state_store.import_profile_data(profile, backup) == 2
    assert state_store.get_profile_state(profile, "missions") == {
        "xp": 120, "completed": ["one"]
    }
    assert state_store.get_profile_state(profile, "purple_team") == {"completed": True}


@pytest.mark.parametrize("backup", [
    None,
    {},
    {"format": "other", "version": 1, "state": {}},
    {"format": "netops-lab-profile", "version": 2, "state": {}},
    {"format": "netops-lab-profile", "version": 1, "state": {"bad namespace!": {}}},
    {"format": "netops-lab-profile", "version": 1, "state": {"missions": []}},
    {"format": "netops-lab-profile", "version": 1, "state": {"missions": {"bad": object()}}},
])
def test_backup_rejects_invalid_payload_without_changing_existing_data(
    monkeypatch, tmp_path, backup
):
    profile = _profile(monkeypatch, tmp_path)
    state_store.set_profile_state(profile, "missions", {"xp": 42})
    with pytest.raises((ValueError, TypeError)):
        state_store.import_profile_data(profile, backup)
    assert state_store.get_profile_state(profile, "missions") == {"xp": 42}


def test_backup_restore_replaces_only_current_profile(monkeypatch, tmp_path):
    profile = _profile(monkeypatch, tmp_path)
    other, _, _ = state_store.get_or_create_session(None)
    state_store.set_profile_state(profile, "missions", {"xp": 1})
    state_store.set_profile_state(other, "missions", {"xp": 999})
    state_store.import_profile_data(profile, {
        "format": "netops-lab-profile", "version": 1,
        "state": {"missions": {"xp": 7}},
    })
    assert state_store.get_profile_state(profile, "missions") == {"xp": 7}
    assert state_store.get_profile_state(other, "missions") == {"xp": 999}


def test_backup_size_limit_is_enforced(monkeypatch, tmp_path):
    profile = _profile(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="5 MiB"):
        state_store.import_profile_data(profile, {
            "format": "netops-lab-profile", "version": 1,
            "state": {"missions": {"blob": "x" * (5 * 1024 * 1024)}},
        })


def test_backup_api_exports_and_restores_current_browser_profile(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("NETOPS_DB_PATH", str(tmp_path / "api-backup.sqlite3"))
    state_store.initialize_store()
    from netops_lab.main import app

    with TestClient(app) as client:
        exported = client.get("/api/v1/backup")
        assert exported.status_code == 200
        assert exported.json()["format"] == "netops-lab-profile"
        assert "netops_session" in client.cookies

        payload = {
            "format": "netops-lab-profile",
            "version": 1,
            "state": {"missions": {"total_xp": 250}},
        }
        restored = client.post("/api/v1/backup/restore", json=payload)
        assert restored.status_code == 200
        assert restored.json() == {"status": "restored", "namespaces": 1}
        assert client.get("/api/v1/backup").json()["state"] == payload["state"]

        invalid = client.post("/api/v1/backup/restore", json={
            "format": "unknown", "version": 1, "state": {}
        })
        assert invalid.status_code == 422
        assert client.get("/api/v1/backup").json()["state"] == payload["state"]
