"""Tests du choix de stockage (SQLite par défaut, PostgreSQL en option)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scolarite.exceptions import DonneeInvalideError
from scolarite.fabrique import creer_stockage
from scolarite.stockage import SqliteStockage


def test_sqlite_par_defaut(tmp_path: Path) -> None:
    stockage = creer_stockage(None, str(tmp_path / "f.db"))
    assert isinstance(stockage, SqliteStockage)
    stockage.fermer()


def test_type_inconnu_refuse() -> None:
    with pytest.raises(DonneeInvalideError):
        creer_stockage("mysql")


def test_postgres_sans_dsn_refuse(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SCOLARITE_PG_DSN", raising=False)
    with pytest.raises(DonneeInvalideError):
        creer_stockage("postgres")
