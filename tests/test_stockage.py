"""Tests du stockage SQLite : contraintes, aller-retour, persistance."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from scolarite.domaine import (
    Etudiant,
    Filiere,
    Inscription,
    Reduction,
    Versement,
    calculer_echeancier,
)
from scolarite.exceptions import DoublonError, IntrouvableError
from scolarite.stockage import SqliteStockage


def _inscription(matricule: str = "ET26001") -> Inscription:
    echeances = calculer_echeancier(300_000, 3, date(2026, 9, 15))
    return Inscription(matricule, "INFO", "2026-2027", 300_000, Reduction(), echeances)


@pytest.fixture
def base() -> Iterator[SqliteStockage]:
    """Base en mémoire avec une filière et un étudiant, fermée après le test."""
    stockage = SqliteStockage()
    stockage.ajouter_filiere(Filiere("INFO", "Informatique", 300_000))
    stockage.ajouter_etudiant(Etudiant("ET26001", "Alpha", "Aminata"))
    yield stockage
    stockage.fermer()


def test_filiere_en_double_refusee(base: SqliteStockage) -> None:
    stockage = base
    with pytest.raises(DoublonError):
        stockage.ajouter_filiere(Filiere("INFO", "Autre", 1000))


def test_inscription_etudiant_inconnu_refusee(base: SqliteStockage) -> None:
    stockage = base
    with pytest.raises(IntrouvableError):
        stockage.ajouter_inscription(_inscription("ET99999"))


def test_une_inscription_par_annee_et_par_etudiant(base: SqliteStockage) -> None:
    stockage = base
    stockage.ajouter_inscription(_inscription())
    with pytest.raises(DoublonError):
        stockage.ajouter_inscription(_inscription())


def test_aller_retour_inscription_avec_echeancier(base: SqliteStockage) -> None:
    stockage = base
    enregistree = stockage.ajouter_inscription(_inscription())
    assert enregistree.id is not None
    relue = stockage.obtenir_inscription(enregistree.id)
    assert relue.echeances == enregistree.echeances
    assert relue.frais_dus == 300_000


def test_total_verse_et_numerotation(base: SqliteStockage) -> None:
    stockage = base
    inscription = stockage.ajouter_inscription(_inscription())
    assert inscription.id is not None
    assert stockage.total_verse(inscription.id) == 0
    assert stockage.prochain_numero_versement() == 1
    jour = date(2026, 10, 1)
    stockage.ajouter_versement(
        Versement(inscription.id, 100_000, jour, "R2026-00001", jour)
    )
    assert stockage.total_verse(inscription.id) == 100_000
    assert stockage.prochain_numero_versement() == 2


def test_numero_de_recu_unique(base: SqliteStockage) -> None:
    stockage = base
    inscription = stockage.ajouter_inscription(_inscription())
    assert inscription.id is not None
    jour = date(2026, 10, 1)
    stockage.ajouter_versement(
        Versement(inscription.id, 1000, jour, "R2026-00001", jour)
    )
    with pytest.raises(DoublonError):
        stockage.ajouter_versement(
            Versement(inscription.id, 1000, jour, "R2026-00001", jour)
        )


def test_les_donnees_persistent_dans_un_fichier(tmp_path: Path) -> None:
    chemin = tmp_path / "test.db"
    premier = SqliteStockage(chemin)
    premier.ajouter_filiere(Filiere("INFO", "Informatique", 300_000))
    premier.fermer()
    second = SqliteStockage(chemin)
    assert second.obtenir_filiere("INFO").nom == "Informatique"
    second.fermer()


def test_recherche_etudiants_par_fragment(base: SqliteStockage) -> None:
    stockage = base
    assert [e.matricule for e in stockage.rechercher_etudiants("alp")] == ["ET26001"]
    assert stockage.rechercher_etudiants("zzz") == []


def test_requete_parametree_resiste_a_l_injection(base: SqliteStockage) -> None:
    stockage = base
    assert stockage.rechercher_etudiants("'; DROP TABLE etudiant; --") == []
    assert len(stockage.rechercher_etudiants("alpha")) == 1
