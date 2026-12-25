"""Tests de l'importation CSV : lignes fautives signalées, import non interrompu."""

from __future__ import annotations

from pathlib import Path

import pytest

from scolarite.exceptions import ImportationError, IntrouvableError
from scolarite.importation import importer_inscriptions
from scolarite.registre import Registre

ENTETE = (
    "matricule,nom,prenom,code_filiere,annee,"
    "tranches,reduction,motif,date_inscription\n"
)


def _ecrire(chemin: Path, lignes: list[str]) -> Path:
    chemin.write_text(ENTETE + "\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


def test_import_nominal(registre: Registre, tmp_path: Path) -> None:
    fichier = _ecrire(
        tmp_path / "i.csv",
        ["ET26010,Cissé,Fatima,INFO,2026-2027,3,0,,2026-09-20"],
    )
    rapport = importer_inscriptions(registre, fichier)
    assert rapport.importees == 1
    assert rapport.erreurs == []
    assert registre.obtenir_etudiant("ET26010").nom == "CISSÉ"


def test_lignes_fautives_ecartees_avec_leur_numero(
    registre: Registre, tmp_path: Path
) -> None:
    fichier = _ecrire(
        tmp_path / "i.csv",
        [
            "ET26010,Cissé,Fatima,INFO,2026-2027,3,0,,",
            "ET26011,Dan,Moussa,XXXX,2026-2027,3,0,,",
            "ET26012,Kane,Salif,INFO,2026-2027,abc,0,,",
            "ET26013,Garba,Habiba,INFO,2026-2027,3,10,,",
            "ET26014,Illo,Issa,DROIT,2026-2027,3,0,,",
        ],
    )
    rapport = importer_inscriptions(registre, fichier)
    assert rapport.importees == 2
    assert [numero for numero, _ in rapport.erreurs] == [3, 4, 5]


def test_import_ne_cree_pas_l_etudiant_si_une_valeur_est_invalide(
    registre: Registre, tmp_path: Path
) -> None:
    fichier = _ecrire(tmp_path / "i.csv", ["ET26012,Kane,Salif,INFO,2026-2027,abc,0,,"])
    importer_inscriptions(registre, fichier)
    with pytest.raises(IntrouvableError):
        registre.obtenir_etudiant("ET26012")


def test_doublon_dans_le_fichier_signale(registre: Registre, tmp_path: Path) -> None:
    fichier = _ecrire(
        tmp_path / "i.csv",
        [
            "ET26010,Cissé,Fatima,INFO,2026-2027,3,0,,",
            "ET26010,Cissé,Fatima,INFO,2026-2027,3,0,,",
        ],
    )
    rapport = importer_inscriptions(registre, fichier)
    assert rapport.importees == 1
    assert len(rapport.erreurs) == 1


def test_colonne_manquante(registre: Registre, tmp_path: Path) -> None:
    fichier = tmp_path / "i.csv"
    fichier.write_text("matricule,nom\nET26010,Cissé\n", encoding="utf-8")
    with pytest.raises(ImportationError):
        importer_inscriptions(registre, fichier)


def test_fichier_introuvable(registre: Registre, tmp_path: Path) -> None:
    with pytest.raises(ImportationError):
        importer_inscriptions(registre, tmp_path / "absent.csv")
