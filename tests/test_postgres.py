"""Tests du stockage PostgreSQL : ignorés si aucun serveur de test n'est configuré.

Pour les lancer : exporter SCOLARITE_TEST_PG_DSN vers une base JETABLE, par exemple
postgresql://postgres:postgres@localhost:5432/scolarite_test
"""

from __future__ import annotations

import os
from datetime import date

import pytest

from scolarite.domaine import Etudiant, Filiere, Reduction, Inscription, calculer_echeancier
from scolarite.exceptions import DoublonError, IntrouvableError
from scolarite.stockage import Stockage

DSN = os.environ.get("SCOLARITE_TEST_PG_DSN", "")


@pytest.fixture
def pg() -> Stockage:
    """Stockage PostgreSQL vide (tables supprimées puis recréées)."""
    if not DSN:
        pytest.skip("SCOLARITE_TEST_PG_DSN non défini")
    import psycopg

    from scolarite.stockage_postgres import PostgresStockage

    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute(
            "DROP TABLE IF EXISTS versement, echeance, inscription, etudiant, filiere CASCADE"
        )
    stockage = PostgresStockage(DSN)
    stockage.ajouter_filiere(Filiere("INFO", "Informatique", 300_000))
    stockage.ajouter_etudiant(Etudiant("ET26001", "Alpha", "Aminata"))
    return stockage


def _inscription() -> Inscription:
    echeances = calculer_echeancier(300_000, 3, date(2026, 9, 15))
    return Inscription("ET26001", "INFO", "2026-2027", 300_000, Reduction(), echeances)


def test_pg_aller_retour_inscription(pg: Stockage) -> None:
    enregistree = pg.ajouter_inscription(_inscription())
    assert enregistree.id is not None
    assert pg.obtenir_inscription(enregistree.id).echeances == enregistree.echeances


def test_pg_inscription_en_double_refusee(pg: Stockage) -> None:
    pg.ajouter_inscription(_inscription())
    with pytest.raises(DoublonError):
        pg.ajouter_inscription(_inscription())


def test_pg_etudiant_inconnu(pg: Stockage) -> None:
    with pytest.raises(IntrouvableError):
        pg.obtenir_etudiant("ZZZZ99")
