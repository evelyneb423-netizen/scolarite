"""Tests du générateur de données fictives."""

from __future__ import annotations

import csv
from pathlib import Path

from scolarite.donnees import generer_csv, main
from scolarite.registre import Registre
from scolarite.stockage import SqliteStockage


def test_generer_csv_ecrit_le_nombre_demande(tmp_path: Path) -> None:
    chemin = generer_csv(tmp_path / "d.csv", nombre=12)
    with open(chemin, encoding="utf-8") as fichier:
        assert len(list(csv.DictReader(fichier))) == 12


def test_les_donnees_generees_sont_reproductibles(tmp_path: Path) -> None:
    premier = generer_csv(tmp_path / "a.csv", nombre=5, graine=1)
    second = generer_csv(tmp_path / "b.csv", nombre=5, graine=1)
    assert premier.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")


def test_la_commande_peuple_la_base(tmp_path: Path) -> None:
    base = tmp_path / "demo.db"
    code = main(["--db", str(base), "--csv", str(tmp_path / "d.csv"), "--nombre", "10"])
    assert code == 0
    stockage = SqliteStockage(base)
    try:
        assert len(Registre(stockage).situations()) == 10
    finally:
        stockage.fermer()
