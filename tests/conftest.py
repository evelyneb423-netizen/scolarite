"""Fixtures communes : base en mémoire, horloge figée, jeu de données minimal."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

import pytest

from scolarite.registre import Registre
from scolarite.stockage import SqliteStockage

AUJOURDHUI = date(2026, 12, 2)


@pytest.fixture
def stockage() -> Iterator[SqliteStockage]:
    """Base SQLite en mémoire, fermée à la fin du test."""
    base = SqliteStockage(":memory:")
    yield base
    base.fermer()


@pytest.fixture
def registre(stockage: SqliteStockage) -> Registre:
    """Registre avec deux filières et deux étudiants ; horloge figée."""
    reg = Registre(stockage, lambda: AUJOURDHUI)
    reg.creer_filiere("INFO", "Informatique", 450_000)
    reg.creer_filiere("DROIT", "Droit", 300_000)
    reg.creer_etudiant("ET26001", "Alpha", "Aminata")
    reg.creer_etudiant("ET26002", "Bako", "Moussa")
    return reg
