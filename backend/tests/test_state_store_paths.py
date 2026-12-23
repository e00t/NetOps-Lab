from pathlib import Path

from netops_lab.state_store import _database_path


def test_database_path_uses_temporary_directory_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("NETOPS_DB_PATH", raising=False)
    monkeypatch.delenv("NETOPS_DATA_DIR", raising=False)

    assert _database_path() == Path("/tmp/netops_lab.sqlite3")


def test_explicit_database_path_takes_precedence_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("NETOPS_DB_PATH", "/custom/netops.sqlite3")
    monkeypatch.setenv("NETOPS_DATA_DIR", "/custom-data")

    assert _database_path() == Path("/custom/netops.sqlite3")


def test_explicit_data_directory_takes_precedence_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("NETOPS_DB_PATH", raising=False)
    monkeypatch.setenv("NETOPS_DATA_DIR", "/custom-data")

    assert _database_path() == Path("/custom-data/netops_lab.sqlite3")


def test_local_default_database_path_is_unchanged(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("NETOPS_DB_PATH", raising=False)
    monkeypatch.delenv("NETOPS_DATA_DIR", raising=False)

    assert _database_path() == Path("data/netops_lab.sqlite3")
