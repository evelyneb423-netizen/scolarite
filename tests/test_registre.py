"""Tests des règles de gestion du registre."""

from __future__ import annotations

from datetime import date

import pytest

from scolarite.domaine import StatutInscription
from scolarite.exceptions import (
    DonneeInvalideError,
    DoublonError,
    InscriptionExistanteError,
    IntrouvableError,
    SurpaiementError,
)
from scolarite.registre import Registre, annee_universitaire

ANNEE = "2026-2027"


def test_annee_universitaire_commence_en_septembre() -> None:
    assert annee_universitaire(date(2026, 9, 1)) == "2026-2027"
    assert annee_universitaire(date(2027, 3, 1)) == "2026-2027"


def test_inscription_unique_par_annee(registre: Registre) -> None:
    registre.inscrire("ET26001", "INFO", ANNEE)
    with pytest.raises(InscriptionExistanteError):
        registre.inscrire("ET26001", "DROIT", ANNEE)


def test_meme_etudiant_peut_s_inscrire_une_autre_annee(registre: Registre) -> None:
    registre.inscrire("ET26001", "INFO", ANNEE)
    assert registre.inscrire("ET26001", "INFO", "2027-2028").id == 2


def test_inscription_etudiant_inconnu(registre: Registre) -> None:
    with pytest.raises(IntrouvableError):
        registre.inscrire("ET99999", "INFO", ANNEE)


def test_inscription_filiere_inconnue(registre: Registre) -> None:
    with pytest.raises(IntrouvableError):
        registre.inscrire("ET26001", "XXXX", ANNEE)


def test_inscription_genere_l_echeancier(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE, nb_tranches=4)
    assert len(inscription.echeances) == 4
    assert sum(e.montant for e in inscription.echeances) == 450_000


def test_statut_validee_apres_premiere_tranche(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    assert registre.situation(inscription.id).statut is StatutInscription.EN_ATTENTE
    registre.enregistrer_versement(inscription.id, 150_000)
    assert registre.situation(inscription.id).statut is StatutInscription.VALIDEE


def test_statut_soldee_quand_tout_est_paye(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    registre.enregistrer_versement(inscription.id, 450_000)
    situation = registre.situation(inscription.id)
    assert situation.statut is StatutInscription.SOLDEE
    assert situation.reste == 0


def test_versement_ne_peut_pas_depasser_les_frais(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    registre.enregistrer_versement(inscription.id, 400_000)
    with pytest.raises(SurpaiementError):
        registre.enregistrer_versement(inscription.id, 50_001)
    assert registre.situation(inscription.id).total_verse == 400_000


def test_versement_strictement_positif(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    with pytest.raises(DonneeInvalideError):
        registre.enregistrer_versement(inscription.id, 0)


def test_versement_dans_le_futur_refuse(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    with pytest.raises(DonneeInvalideError):
        registre.enregistrer_versement(inscription.id, 1000, date(2026, 12, 3))


def test_recus_numerotes_en_sequence(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    premier = registre.enregistrer_versement(inscription.id, 1000)
    second = registre.enregistrer_versement(inscription.id, 1000)
    assert (premier.numero_recu, second.numero_recu) == ("R2026-00001", "R2026-00002")


def test_reduction_recalcule_les_frais_et_l_echeancier(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    modifiee = registre.appliquer_reduction(inscription.id, 20, "bourse")
    assert modifiee.frais_dus == 360_000
    assert sum(e.montant for e in modifiee.echeances) == 360_000
    assert registre.obtenir_inscription(inscription.id).frais_dus == 360_000


def test_reduction_refusee_si_deja_trop_verse(registre: Registre) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    assert inscription.id is not None
    registre.enregistrer_versement(inscription.id, 440_000)
    with pytest.raises(SurpaiementError):
        registre.appliquer_reduction(inscription.id, 50, "cas social")


def test_reduction_sans_motif_refusee(registre: Registre) -> None:
    with pytest.raises(DonneeInvalideError):
        registre.inscrire("ET26001", "INFO", ANNEE, pourcentage=10)


def test_modifier_filiere_ne_change_pas_les_inscriptions_existantes(
    registre: Registre,
) -> None:
    inscription = registre.inscrire("ET26001", "INFO", ANNEE)
    registre.modifier_filiere("INFO", frais=600_000)
    assert inscription.id is not None
    assert registre.obtenir_inscription(inscription.id).frais_dus == 450_000
    assert registre.inscrire("ET26002", "INFO", ANNEE).frais_dus == 600_000


def test_modifier_etudiant(registre: Registre) -> None:
    registre.modifier_etudiant("ET26001", prenom="amina")
    assert registre.obtenir_etudiant("ET26001").prenom == "Amina"


def test_doublon_de_filiere(registre: Registre) -> None:
    with pytest.raises(DoublonError):
        registre.creer_filiere("INFO", "Autre", 1000)


def test_recherche_vide_refusee(registre: Registre) -> None:
    with pytest.raises(DonneeInvalideError):
        registre.rechercher_etudiants("  ")


def test_retards_detectes_puis_resorbes(registre: Registre) -> None:
    debut = date(2026, 9, 15)
    inscription = registre.inscrire("ET26001", "INFO", ANNEE, date_debut=debut)
    assert inscription.id is not None
    retards = registre.retards()
    assert len(retards) == 1
    assert retards[0].montant_en_retard == 450_000  # trois tranches échues au 2 déc.
    registre.enregistrer_versement(inscription.id, 450_000)
    assert registre.retards() == []


def test_pas_de_retard_avant_la_date_limite(registre: Registre) -> None:
    registre.inscrire("ET26001", "INFO", ANNEE, date_debut=date(2026, 12, 2))
    assert registre.retards() == []


def test_retards_tries_du_plus_gros_au_plus_petit(registre: Registre) -> None:
    registre.inscrire("ET26001", "DROIT", ANNEE, date_debut=date(2026, 9, 15))
    registre.inscrire("ET26002", "INFO", ANNEE, date_debut=date(2026, 9, 15))
    montants = [r.montant_en_retard for r in registre.retards()]
    assert montants == sorted(montants, reverse=True)
