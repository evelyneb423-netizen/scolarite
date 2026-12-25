"""Tests de la tâche automatique et du menu."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path

from scolarite.menu import Menu
from scolarite.registre import Registre
from scolarite.stockage import SqliteStockage
from scolarite.taches import CODE_ERREUR, CODE_OPTIONS, CODE_SUCCES, main


def _base_avec_retard(chemin: Path) -> None:
    stockage = SqliteStockage(chemin)
    registre = Registre(stockage, lambda: date(2026, 12, 2))
    registre.creer_filiere("INFO", "Informatique", 450_000)
    registre.creer_etudiant("ET26001", "Alpha", "Aminata")
    registre.inscrire("ET26001", "INFO", "2026-2027", date_debut=date(2026, 9, 15))
    stockage.fermer()


def test_tache_produit_le_csv_et_le_journal(tmp_path: Path) -> None:
    _base_avec_retard(tmp_path / "t.db")
    code = main(
        [
            "--db",
            str(tmp_path / "t.db"),
            "--sortie",
            str(tmp_path / "retards.csv"),
            "--journal",
            str(tmp_path / "t.log"),
            "--date",
            "2026-12-02",
        ]
    )
    assert code == CODE_SUCCES
    assert "ET26001" in (tmp_path / "retards.csv").read_text(encoding="utf-8")
    assert "exporté" in (tmp_path / "t.log").read_text(encoding="utf-8")


def test_tache_options_invalides(tmp_path: Path) -> None:
    assert main(["--date", "pas-une-date"]) == CODE_OPTIONS


def test_tache_erreur_applicative(tmp_path: Path) -> None:
    _base_avec_retard(tmp_path / "t.db")
    occupe = tmp_path / "occupe"
    occupe.write_text("x", encoding="utf-8")
    code = main(
        [
            "--db",
            str(tmp_path / "t.db"),
            "--sortie",
            str(occupe / "sous" / "r.csv"),
            "--journal",
            str(tmp_path / "t.log"),
        ]
    )
    assert code == CODE_ERREUR


def _menu(
    registre: Registre, tmp_path: Path, saisies: list[str]
) -> tuple[Menu, list[str]]:
    flux: Iterator[str] = iter(saisies)
    sortie: list[str] = []
    menu = Menu(
        registre, tmp_path, lire=lambda _invite: next(flux), ecrire=sortie.append
    )
    return menu, sortie


def test_menu_quitte_proprement(registre: Registre, tmp_path: Path) -> None:
    menu, sortie = _menu(registre, tmp_path, ["0"])
    menu.executer()
    assert sortie[-1] == "Au revoir."


def test_menu_survit_aux_saisies_incorrectes(
    registre: Registre, tmp_path: Path
) -> None:
    # choix invalides, nombre invalide, puis inscription inexistante, puis quitter
    saisies = ["abc", "99", "10", "pas-un-nombre", "10", "1", "5000", "", "0"]
    menu, sortie = _menu(registre, tmp_path, saisies)
    menu.executer()
    texte = "\n".join(sortie)
    assert "Choix inconnu" in texte
    assert "Erreur" in texte
    assert sortie[-1] == "Au revoir."


def test_menu_parcours_complet(registre: Registre, tmp_path: Path) -> None:
    saisies = [
        "7",
        "ET26001",
        "INFO",
        "2026-2027",
        "3",
        "0",  # inscrire
        "10",
        "1",
        "150000",
        "",  # versement
        "11",
        "1",  # situation
        "0",
    ]
    menu, sortie = _menu(registre, tmp_path, saisies)
    menu.executer()
    texte = "\n".join(sortie)
    assert "Reçu R2026-00001" in texte
    assert "validée" in texte
