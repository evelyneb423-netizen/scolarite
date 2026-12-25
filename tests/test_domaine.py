"""Tests du domaine : validation, échéancier, statuts, retards."""

from __future__ import annotations

from datetime import date

import pytest

from scolarite.domaine import (
    Echeance,
    Etudiant,
    Filiere,
    Inscription,
    Reduction,
    StatutInscription,
    Versement,
    calculer_echeancier,
    valider_annee,
)
from scolarite.exceptions import DonneeInvalideError

DEBUT = date(2026, 9, 15)


def _inscription(frais: int = 300_000, tranches: int = 3) -> Inscription:
    echeances = calculer_echeancier(frais, tranches, DEBUT)
    return Inscription("ET26001", "INFO", "2026-2027", frais, Reduction(), echeances)


def test_filiere_normalise_le_code() -> None:
    assert Filiere(" info ", "Informatique", 1000).code == "INFO"


@pytest.mark.parametrize("code", ["", "I", "INFO1", "TROPLONGUE"])
def test_filiere_refuse_code_invalide(code: str) -> None:
    with pytest.raises(DonneeInvalideError):
        Filiere(code, "X", 1000)


@pytest.mark.parametrize("frais", [0, -5])
def test_filiere_refuse_frais_non_positifs(frais: int) -> None:
    with pytest.raises(DonneeInvalideError):
        Filiere("INFO", "Informatique", frais)


def test_filiere_setter_refuse_nom_vide() -> None:
    filiere = Filiere("INFO", "Informatique", 1000)
    with pytest.raises(DonneeInvalideError):
        filiere.nom = "   "


def test_etudiant_met_en_forme_nom_et_prenom() -> None:
    etudiant = Etudiant("et26001", " alpha ", "aminata")
    assert (etudiant.matricule, etudiant.nom, etudiant.prenom) == (
        "ET26001",
        "ALPHA",
        "Aminata",
    )


def test_etudiant_refuse_matricule_invalide() -> None:
    with pytest.raises(DonneeInvalideError):
        Etudiant("AB", "Alpha", "Aminata")


@pytest.mark.parametrize("annee", ["2026", "2026-2028", "26-27", ""])
def test_annee_invalide(annee: str) -> None:
    with pytest.raises(DonneeInvalideError):
        valider_annee(annee)


def test_annee_valide() -> None:
    assert valider_annee(" 2026-2027 ") == "2026-2027"


def test_reduction_hors_bornes() -> None:
    with pytest.raises(DonneeInvalideError):
        Reduction(95, "trop")


def test_reduction_exige_un_motif() -> None:
    with pytest.raises(DonneeInvalideError):
        Reduction(10, "")


def test_reduction_applique_le_pourcentage() -> None:
    assert Reduction(25, "fratrie").appliquer(400_000) == 300_000


def test_echeancier_somme_et_reste_sur_premiere_tranche() -> None:
    tranches = calculer_echeancier(100_001, 3, DEBUT)
    assert sum(t.montant for t in tranches) == 100_001
    assert tranches[0].montant == 33_335
    assert [t.numero for t in tranches] == [1, 2, 3]


def test_echeancier_dates_espacees_de_30_jours() -> None:
    tranches = calculer_echeancier(90_000, 3, DEBUT)
    assert tranches[0].date_limite == DEBUT
    assert (tranches[1].date_limite - DEBUT).days == 30


@pytest.mark.parametrize("nb", [0, 7])
def test_echeancier_nombre_de_tranches_invalide(nb: int) -> None:
    with pytest.raises(DonneeInvalideError):
        calculer_echeancier(90_000, nb, DEBUT)


def test_echeance_refuse_montant_nul() -> None:
    with pytest.raises(DonneeInvalideError):
        Echeance(1, DEBUT, 0)


def test_inscription_refuse_somme_incoherente() -> None:
    echeances = (Echeance(1, DEBUT, 100),)
    with pytest.raises(DonneeInvalideError):
        Inscription("ET26001", "INFO", "2026-2027", 300_000, Reduction(), echeances)


def test_inscription_frais_dus_apres_reduction() -> None:
    reduction = Reduction(50, "bourse")
    echeances = calculer_echeancier(150_000, 3, DEBUT)
    inscription = Inscription(
        "ET26001", "INFO", "2026-2027", 300_000, reduction, echeances
    )
    assert inscription.frais_dus == 150_000


def test_statuts_selon_les_versements() -> None:
    inscription = _inscription()
    assert inscription.statut(0) is StatutInscription.EN_ATTENTE
    assert inscription.statut(99_999) is StatutInscription.EN_ATTENTE
    assert inscription.statut(100_000) is StatutInscription.VALIDEE
    assert inscription.statut(300_000) is StatutInscription.SOLDEE


def test_reste_ne_devient_jamais_negatif() -> None:
    assert _inscription().reste(400_000) == 0


def test_montant_en_retard() -> None:
    inscription = _inscription()
    jour = date(2026, 10, 20)  # tranches 1 et 2 échues
    assert inscription.montant_en_retard(0, jour) == 200_000
    assert inscription.montant_en_retard(200_000, jour) == 0


def test_echeances_en_retard_ignore_les_tranches_couvertes() -> None:
    inscription = _inscription()
    en_retard = inscription.echeances_en_retard(100_000, date(2026, 10, 20))
    assert [e.numero for e in en_retard] == [2]


def test_versement_refuse_montant_nul() -> None:
    with pytest.raises(DonneeInvalideError):
        Versement(1, 0, DEBUT, "R2026-00001", aujourdhui=DEBUT)


def test_versement_refuse_date_future() -> None:
    with pytest.raises(DonneeInvalideError):
        Versement(
            1, 1000, date(2026, 12, 3), "R2026-00001", aujourdhui=date(2026, 12, 2)
        )
