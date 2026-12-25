"""Génération de données d'essai entièrement fictives (CSV + base de démonstration)."""

from __future__ import annotations

import argparse
import csv
import random
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

from scolarite.exceptions import DoublonError, ScolariteError
from scolarite.importation import importer_inscriptions
from scolarite.registre import Registre
from scolarite.fabrique import creer_stockage

FILIERES = (
    ("INFO", "Informatique", 450_000),
    ("TELECOM", "Télécommunications", 450_000),
    ("GESTION", "Gestion", 300_000),
    ("DROIT", "Droit", 280_000),
)
_PRENOMS = (
    "Aminata",
    "Issoufou",
    "Fatima",
    "Moussa",
    "Hadiza",
    "Abdou",
    "Ramatou",
    "Salif",
    "Mariama",
    "Oumarou",
    "Zeinabou",
    "Idrissa",
    "Habiba",
    "Souleymane",
)
_NOMS = (
    "Alpha",
    "Bako",
    "Cissé",
    "Dan Dano",
    "Elhadji",
    "Foulani",
    "Garba",
    "Hamidou",
    "Illo",
    "Jibo",
    "Kane",
    "Laouali",
    "Mounkaila",
    "Nouhou",
)
_MOTIFS = ("bourse d'excellence", "fratrie", "cas social")


def generer_csv(chemin: str | Path, nombre: int = 36, graine: int = 42) -> Path:
    """Écrit ``nombre`` inscriptions fictives (noms et matricules inventés)."""
    hasard = random.Random(graine)
    cible = Path(chemin)
    cible.parent.mkdir(parents=True, exist_ok=True)
    with open(cible, "w", newline="", encoding="utf-8") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(
            [
                "matricule",
                "nom",
                "prenom",
                "code_filiere",
                "annee",
                "tranches",
                "reduction",
                "motif",
                "date_inscription",
            ]
        )
        for rang in range(1, nombre + 1):
            reduction = hasard.choice((0, 0, 0, 0, 10, 25, 50))
            ecrivain.writerow(
                [
                    f"ET26{rang:03d}",
                    hasard.choice(_NOMS),
                    hasard.choice(_PRENOMS),
                    hasard.choice(FILIERES)[0],
                    "2026-2027",
                    hasard.choice((2, 3, 3, 4)),
                    reduction,
                    hasard.choice(_MOTIFS) if reduction else "",
                    (
                        date(2026, 9, 14) + timedelta(days=hasard.randint(0, 60))
                    ).isoformat(),
                ]
            )
    return cible


def simuler_versements(registre: Registre, graine: int = 7) -> int:
    """Simule des paiements réalistes ; certains étudiants restent en retard."""
    hasard = random.Random(graine)
    aujourdhui = registre.aujourdhui()
    total = 0
    for situation in registre.situations():
        tirage = hasard.random()
        if tirage < 0.25:
            nb_payees = 0
        elif tirage < 0.55:
            nb_payees = 1
        elif tirage < 0.8:
            nb_payees = 2
        else:
            nb_payees = len(situation.inscription.echeances)
        for echeance in situation.inscription.echeances[:nb_payees]:
            if echeance.date_limite > aujourdhui:
                break
            jour = min(
                echeance.date_limite + timedelta(days=hasard.randint(0, 10)), aujourdhui
            )
            assert situation.inscription.id is not None
            registre.enregistrer_versement(
                situation.inscription.id, echeance.montant, jour
            )
            total += 1
    return total


def main(argv: Sequence[str] | None = None) -> int:
    """Commande ``scolarite-donnees`` : fabrique le CSV et peuple une base."""
    parseur = argparse.ArgumentParser(prog="scolarite-donnees")
    parseur.add_argument("--db", default="demo.db", help="base SQLite à peupler")
    parseur.add_argument("--stockage", choices=["sqlite", "postgres"], default=None)
    parseur.add_argument("--csv", default="data/inscriptions_exemple.csv")
    parseur.add_argument("--nombre", type=int, default=36)
    options = parseur.parse_args(argv)
    try:
        stockage = creer_stockage(options.stockage, options.db)
    except ScolariteError as erreur:
        print(f"Erreur : {erreur}")
        return 1
    try:
        registre = Registre(stockage)
        for code, nom, frais in FILIERES:
            try:
                registre.creer_filiere(code, nom, frais)
            except DoublonError:
                pass
        chemin = generer_csv(options.csv, options.nombre)
        rapport = importer_inscriptions(registre, chemin)
        versements = simuler_versements(registre)
        print(
            f"{rapport.importees} inscriptions, {versements} versements, "
            f"{len(rapport.erreurs)} erreur(s). Base : {options.db}"
        )
        return 0
    except ScolariteError as erreur:
        print(f"Erreur : {erreur}")
        return 1
    finally:
        stockage.fermer()
