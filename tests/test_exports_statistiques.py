"""Tests des exports, des statistiques pandas et des graphiques."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import pytest

from scolarite import exports, statistiques
from scolarite.exceptions import DonneeInvalideError, ExportationError
from scolarite.registre import Registre


@pytest.fixture
def registre_rempli(registre: Registre) -> Registre:
    a = registre.inscrire("ET26001", "INFO", "2026-2027", date_debut=date(2026, 9, 15))
    b = registre.inscrire("ET26002", "DROIT", "2026-2027", date_debut=date(2026, 9, 15))
    assert a.id is not None and b.id is not None
    registre.enregistrer_versement(a.id, 150_000, date(2026, 9, 20))
    registre.enregistrer_versement(a.id, 150_000, date(2026, 10, 25))
    registre.enregistrer_versement(b.id, 100_000, date(2026, 10, 3))
    return registre


def test_bilan_par_filiere(registre_rempli: Registre) -> None:
    bilan = statistiques.bilan_par_filiere(
        statistiques.inscriptions_dataframe(registre_rempli)
    ).set_index("code_filiere")
    assert bilan.loc["INFO", "du"] == 450_000
    assert bilan.loc["INFO", "percu"] == 300_000
    assert bilan.loc["INFO", "restant"] == 150_000
    assert bilan.loc["INFO", "taux_recouvrement"] == 66.7
    assert bilan.loc["DROIT", "taux_recouvrement"] == 33.3


def test_taux_global(registre_rempli: Registre) -> None:
    df = statistiques.inscriptions_dataframe(registre_rempli)
    assert statistiques.taux_recouvrement_global(df) == 53.3


def test_bilan_vide(registre: Registre) -> None:
    df = statistiques.inscriptions_dataframe(registre)
    assert statistiques.bilan_par_filiere(df).empty
    assert statistiques.taux_recouvrement_global(df) == 0.0


def test_versements_cumules_par_mois(registre_rempli: Registre) -> None:
    serie = statistiques.versements_cumules_par_mois(
        statistiques.versements_dataframe(registre_rempli)
    )
    assert list(serie.index) == ["2026-09", "2026-10"]
    assert list(serie.values) == [150_000, 400_000]


def test_graphiques_ecrits_dans_des_fichiers(
    registre_rempli: Registre, tmp_path: Path
) -> None:
    inscriptions = statistiques.inscriptions_dataframe(registre_rempli)
    cumul = statistiques.versements_cumules_par_mois(
        statistiques.versements_dataframe(registre_rempli)
    )
    png1 = statistiques.tracer_versements_cumules(cumul, tmp_path / "a" / "c.png")
    png2 = statistiques.tracer_recouvrement(
        statistiques.bilan_par_filiere(inscriptions), tmp_path / "r.png"
    )
    assert png1.stat().st_size > 0 and png2.stat().st_size > 0


def test_graphique_sans_donnees_refuse(registre: Registre, tmp_path: Path) -> None:
    cumul = statistiques.versements_cumules_par_mois(
        statistiques.versements_dataframe(registre)
    )
    with pytest.raises(DonneeInvalideError):
        statistiques.tracer_versements_cumules(cumul, tmp_path / "c.png")


def test_export_bilan_csv(registre_rempli: Registre, tmp_path: Path) -> None:
    bilan = statistiques.bilan_par_filiere(
        statistiques.inscriptions_dataframe(registre_rempli)
    )
    chemin = exports.exporter_bilan_csv(bilan, tmp_path / "bilan.csv")
    with open(chemin, encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 2


def test_export_recu_json(registre_rempli: Registre, tmp_path: Path) -> None:
    chemin = exports.exporter_recu_json(
        registre_rempli, "R2026-00001", tmp_path / "r.json"
    )
    contenu = json.loads(chemin.read_text(encoding="utf-8"))
    assert contenu["montant"] == 150_000
    assert contenu["etudiant"]["matricule"] == "ET26001"


def test_export_retards_csv(registre_rempli: Registre, tmp_path: Path) -> None:
    chemin = exports.exporter_retards_csv(
        registre_rempli.retards(), tmp_path / "ret.csv"
    )
    with open(chemin, encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    assert {ligne["matricule"] for ligne in lignes} == {"ET26001", "ET26002"}


def test_export_vers_un_dossier_impossible(registre: Registre, tmp_path: Path) -> None:
    fichier = tmp_path / "occupe"
    fichier.write_text("x", encoding="utf-8")
    with pytest.raises(ExportationError):
        exports.exporter_retards_csv([], fichier / "sous" / "r.csv")
